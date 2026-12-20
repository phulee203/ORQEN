"""Create detached, per-attempt checkouts without switching the project branch."""
from contextlib import contextmanager, ExitStack
import hashlib
import os
from pathlib import Path
import re
import secrets
import subprocess

if __package__:
    from . import board
else:
    import board

WORKTREES = Path.home() / '.codex' / 'worktrees'


class Unsafe(RuntimeError, ValueError):
    """Precondition failed. Keep existing files and require a fresh review."""


def run(root, *args, data=None, index=None, codes=(0,), timestamp=None):
    # An inherited git hook environment must never redirect an operation elsewhere.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0', GIT_NO_REPLACE_OBJECTS='1')
    if index is not None:
        env['GIT_INDEX_FILE'] = str(index)
    if args[0] == 'commit-tree':
        for role in ('GIT_AUTHOR_', 'GIT_COMMITTER_'):
            env[role + 'NAME'] = 'Swarm'
            env[role + 'EMAIL'] = 'swarm@local.invalid'
            if timestamp:
                env[role + 'DATE'] = f'@{int(timestamp)} +0000'
    if args[0] != 'check-ignore':
        env['GIT_LITERAL_PATHSPECS'] = '1'
    cmd = ['git', '-c', 'core.hooksPath=/dev/null', '-c', 'core.fsmonitor=false',
           '-c', 'core.quotePath=false', '-c', 'gc.auto=0', *args]
    try:
        result = subprocess.run(cmd, cwd=root, env=env, input=data, capture_output=True, timeout=90,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Unsafe('Không chạy được Git hoặc Git đã quá thời gian.') from exc
    if result.returncode not in codes:
        # Do not copy git stderr (file contents, paths or hook output) to the board.
        if args[0] == 'update-ref' and len(args) >= 4:
            ref, proposed = args[2], args[3]
            expected = args[4] if len(args) >= 5 else '<absent>'
            safe_ref = ref if isinstance(ref, str) and re.fullmatch(r'refs/[A-Za-z0-9._/-]{1,180}', ref) else '<validated ref>'
            safe_new = proposed if isinstance(proposed, str) and re.fullmatch(r'[0-9a-f]{40}(?:[0-9a-f]{24})?', proposed) else '<validated commit>'
            safe_old = expected if isinstance(expected, str) and re.fullmatch(r'(?:[0-9a-f]{40}(?:[0-9a-f]{24})?|0{40}|0{64})', expected) else '<absent>'
            raise Unsafe(f'Git update-ref trả mã {result.returncode}; ref {safe_ref}; '
                         f'kỳ vọng old={safe_old} → new={safe_new}. Ref không được cập nhật; '
                         'candidate được giữ để phục hồi.')
        raise Unsafe(f'Git {args[0]} thất bại. Kiểm tra phiên bản Git và trạng thái kho.')
    return result


def git(root, *args, **kwargs):
    return run(root, *args, **kwargs).stdout.decode('utf-8').rstrip('\r\n')


def oid(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{40}(?:[0-9a-f]{24})?', value):
        raise Unsafe('Mã commit không hợp lệ.')
    return value


def _name(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}', value):
        raise Unsafe('Mã phiên hoặc công việc không hợp lệ.')
    return value


def _checkout(root):
    top, directory, common, head = git(root, 'rev-parse', '--path-format=absolute', '--show-toplevel',
                                        '--git-dir', '--git-common-dir', 'HEAD').splitlines()
    if Path(top).resolve() != root:
        raise Unsafe('Hãy chọn thư mục gốc của kho Git.')
    ref = git(root, 'symbolic-ref', '-q', 'HEAD', codes=(0, 1))
    return dict(root=str(root), gitdir=str(Path(directory).resolve()), common=str(Path(common).resolve()),
                head=oid(head), source=ref)


def dirty(root, ignored=False):
    # Status alone can hide edits to assume-unchanged and skip-worktree entries.
    if any(line and not line.startswith(b'H ') for line in run(root, 'ls-files', '-v', '-z').stdout.split(b'\0')):
        return True
    options = ['--ignored'] if ignored else []
    return bool(run(root, 'status', '--porcelain=v1', '-z', '--untracked-files=all',
                    '--ignore-submodules=none', *options).stdout)


def probe(root):
    """Read-only eligibility check. Any ambiguous state goes to the explicit fallback."""
    root = Path(root).resolve()
    try:
        info = _checkout(root)
        pending = ('MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-apply', 'rebase-merge',
                   'BISECT_LOG', 'sequencer', 'index.lock')
        if any((Path(info['gitdir']) / name).exists() for name in pending) or dirty(root):
            return dict(info, eligible=False, reason='Kho Git có thay đổi riêng hoặc thao tác chưa xong.')
        return dict(info, eligible=True, reason='')
    except (OSError, ValueError, RuntimeError):
        return dict(eligible=False, head='', reason='Cần Git và thư mục gốc có commit HEAD hợp lệ.')


def start(root, run_id):
    """Create a new ref only, never overwrite a branch from a previous session."""
    branch = 'refs/heads/swarm/' + _name(run_id)
    info = probe(root)
    if not info['eligible']:
        raise Unsafe(info['reason'])
    base = info['head']
    git(root, 'update-ref', '--no-deref', branch, base, '0' * len(base))
    return dict(root=info['root'], source=info['source'], gitdir=info['gitdir'], common=info['common'],
                run=run_id, branch=branch, base=base, tip=base)


def pinned(state, workspace):
    """Identity check independent of tip position so an interrupted CAS can be reconciled."""
    try:
        root = Path(workspace).resolve(strict=True)
        if root != Path(state['root']) or state['branch'] != 'refs/heads/swarm/' + _name(state['run']):
            return False
        actual = _checkout(root)
        return (all(state[k] == actual[k] for k in ('source', 'gitdir', 'common'))
                and state['source'] != state['branch'])
    except (ValueError, KeyError, OSError, RuntimeError, TypeError):
        return False


def worker(state, task, attempt, base=None):
    """A new name even after an interruption. Never reuse a directory with unsaved work."""
    _name(task)
    if type(attempt) is not int or attempt < 1:
        raise Unsafe('Lần thử không hợp lệ.')
    root = Path(state['root'])
    slot = secrets.token_hex(8)
    path = WORKTREES.resolve() / ('s' + slot) / 'w'
    if path.is_relative_to(root) or not pinned(state, root):
        raise Unsafe('Không thể tạo nơi làm việc an toàn cho dự án này.')
    commit = oid(state['tip'] if base is None else base)
    path.parent.parent.mkdir(parents=True, exist_ok=True)
    path.parent.mkdir(parents=True, exist_ok=False)
    git(root, 'worktree', 'add', '-q', '--detach', '--', str(path), commit)
    return dict(path=str(path), task=task, attempt=attempt, base=commit, slot=slot)


def checked_path(state, work):
    path = Path(work['path']).resolve(strict=True)
    if work.get('slot') is not None:
        valid_layout = (isinstance(work['slot'], str) and re.fullmatch(r'[0-9a-f]{16}', work['slot'])
                        and path.parent.parent == WORKTREES.resolve()
                        and path.parent.name == 's' + work['slot'] and path.name == 'w')
    else:  # Existing recovery records used the earlier, longer layout.
        prefix = f"swarm-{_name(state['run'])}-{_name(work['task'])}-{work['attempt']}-"
        valid_layout = (path.parent.parent == WORKTREES.resolve()
                        and path.name == Path(state['root']).name
                        and path.parent.name.startswith(prefix))
    if not valid_layout:
        raise Unsafe('Thư mục không thuộc lượt làm việc này.')
    info = _checkout(path)
    if info['source'] or info['common'] != state['common'] or info['head'] != work['base']:
        raise Unsafe('Worker đã thay đổi kho hoặc commit nền. Giữ nguyên tệp để kiểm tra.')
    return path


def cleanup(state, work):
    """Only remove a clean, detached checkout still at its assigned commit."""
    try:
        path = checked_path(state, work)
        if dirty(path, ignored=True):
            return False
        git(state['root'], 'worktree', 'remove', '--', str(path))
        try:
            path.parent.rmdir()
        except OSError:
            pass
        return True
    except (OSError, ValueError, RuntimeError, KeyError, TypeError):
        return False


@contextmanager
def writer(root):
    canonical = os.path.normcase(str(Path(root).resolve(strict=True)))
    name = hashlib.sha256(os.fsencode(canonical)).hexdigest() + '.lock'
    folder = WORKTREES.parent / 'swarm' / 'writers'
    folder.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        try:
            stack.enter_context(board.writer(folder, name, timeout=0))
        except TimeoutError:
            raise Unsafe('Dự án đang được ghi ở phiên khác.') from None
        yield
