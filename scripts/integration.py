"""Seal a filtered Git candidate, integrate by compare-and-swap, then fast-forward on consent."""
from pathlib import Path
import hashlib
import re
import secrets
import tempfile

if __package__:
    from . import edits, isolation, results
    from .isolation import git, run, oid, Unsafe
else:
    import edits
    import isolation
    import results
    from isolation import git, run, oid, Unsafe


# Conservative preview limits. Do not offer partial diffs for approval.
MAX_DIFF = 200_000
SENSITIVE = re.compile(rb'''(?ix)-----BEGIN\s+[\w ]*PRIVATE\s+KEY-----|
    \b(?:[\w-]{0,48}?(?:api[_-]?key|token|secret|password)|passwd|private[_-]?key|authorization)
    ["']?\s*[:=]\s*["']?[^\s"']+|\bBearer\s+[a-z0-9._~+/-]{10,}|
    \b(?:sk-|gh[pousr]_|github_pat_|xox[baprs]-)[\w-]{12,}|://[^\s/@]+:[^\s/@]+@''')
DIFF = ('diff', '--no-renames', '--no-ext-diff', '--no-textconv', '--no-color')


def _names(root, *args, **kwargs):
    return set(filter(None, git(root, *args, '-z', **kwargs).split('\0')))


def _input(names):
    return ''.join(name + '\0' for name in sorted(names)).encode('utf-8')


def _allowed(path, name, scope):
    key = edits.relative(path, name)
    if (not key or key.as_posix() != name or not edits.permitted(key)
            or scope is not None and not any(key == p or p in key.parents for p in scope)):
        return False
    file = path / key
    try:
        raw = edits.read_text(file, file.lstat())
        return raw is not None and not SENSITIVE.search(raw)
    except FileNotFoundError:
        return True  # Deletion. Old content is checked before showing a diff.
    except (OSError, UnicodeError):
        return False


def _changes(root, before, after):
    kinds = {'A': 'add', 'D': 'delete', 'M': 'update'}
    raw = git(root, *DIFF, '--name-status', '-z', oid(before), oid(after), '--')
    parts = iter(raw.rstrip('\0').split('\0'))
    files = {}
    for status, name in zip(parts, parts):
        if status not in kinds or not edits.permitted(Path(name)):
            raise Unsafe('Không thể duyệt kiểu tệp hoặc đường dẫn này.')
        files[name] = kinds[status]
    patch = run(root, *DIFF, '--src-prefix=a/', '--dst-prefix=b/', before, after, '--').stdout
    if len(patch) > MAX_DIFF or SENSITIVE.search(patch) or b'Binary files ' in patch:
        raise Unsafe('Bản thay đổi quá lớn, có thể nhạy cảm hoặc không thể hiển thị đầy đủ.')
    return dict(files=files, diff=patch.decode('utf-8'))


def _ref(state, kind, sha):
    prefix = f"refs/swarm/{isolation._name(state['run'])}/"
    if kind.startswith('prepared/'):
        if not re.fullmatch(r'prepared/[0-9a-f]{64}', kind):
            raise Unsafe('Mốc tích hợp không hợp lệ.')
        return prefix + kind
    return f"{prefix}{kind}/{oid(sha)}"


def _bind(state, kind, sha):
    # A conflict or crash must not leave a reviewed or prepared commit dangling.
    git(state['root'], 'update-ref', '--no-deref', _ref(state, kind, sha), sha)
    return sha


def candidate(state, work, revision, scope=None):
    """Use the final worktree contents and a private index, never the worker's staging area."""
    path = isolation.checked_path(state, work)
    base = oid(work['base'])
    if type(revision) is not int or revision < 1:
        raise Unsafe('Phiên bản không hợp lệ.')
    if scope is not None:
        if not isinstance(scope, (list, tuple)):
            raise Unsafe('Phạm vi tệp không hợp lệ.')
        scope = {p for name in scope if (p := edits.relative(path, name))}
    changed = (_names(path, *DIFF, '--name-only', base)
               | _names(path, 'ls-files', '--others', '--exclude-standard'))
    allowed = {name for name in changed if _allowed(path, name, scope)}
    # Forced staging and a worker's own .gitignore edit must not bypass exclusions.
    for root in (path, state['root']):
        if allowed:
            allowed -= _names(root, 'check-ignore', '--no-index', '--stdin', data=_input(allowed), codes=(0, 1))
    with tempfile.TemporaryDirectory(prefix='swarm-index-') as tmp:
        index = Path(tmp) / 'index'
        git(path, 'read-tree', base, index=index)
        if allowed:
            git(path, 'add', '-A', '--pathspec-from-file=-', '--pathspec-file-nul', index=index, data=_input(allowed))
        tree = oid(git(path, 'write-tree', index=index))
    changes = _changes(path, base, tree)
    if not set(changes['files']) <= allowed:
        raise Unsafe('Danh sách tệp đã thay đổi ngoài phạm vi duyệt.')
    title = f"Swarm {state['run']} {work['task']} attempt {work['attempt']} v{revision}"
    commit = oid(git(path, 'commit-tree', tree, '-p', base, '-m', title))
    _bind(state, f"candidates/{work['task']}/{revision}", commit)
    return dict(work, revision=revision, commit=commit, excluded=sorted(changed - allowed), **changes)


def _current(state):
    if not isolation.pinned(state, state['root']):
        raise Unsafe('Thư mục gốc hoặc nhánh dự án đã thay đổi.')
    return oid(git(state['root'], 'rev-parse', '--verify', state['branch']))


def _tip(state):
    if _current(state) != oid(state['tip']):
        raise Unsafe('Nhánh tích hợp đã thay đổi. Hãy kiểm tra lịch sử trước khi tiếp tục.')
    return state['tip']


def _bound(state, kind, commit):
    if git(state['root'], 'rev-parse', '--verify', _ref(state, kind, commit)) != commit:
        raise Unsafe('Commit không khớp với phiên bản đã duyệt.')


def rehydrate(state, work, candidate):
    """Seed a new correction attempt only when its baseline is still current."""
    task, revision = isolation._name(candidate['task']), candidate['revision']
    if task != work['task'] or type(revision) is not int or revision < 1:
        raise Unsafe('Bản cần sửa không thuộc công việc này.')
    base, commit = oid(candidate['base']), oid(candidate['commit'])
    if base != _tip(state) or base != work['base']:
        return False
    path = isolation.checked_path(state, work)
    _bound(state, f'candidates/{task}/{revision}', commit)
    if git(path, 'rev-parse', commit + '^') != base or isolation.dirty(path, ignored=True):
        raise Unsafe('Cần thư mục làm việc sạch trên đúng commit nền để sửa bản cũ.')
    files = _changes(path, base, commit)['files']
    if files:
        _guard_paths(path, files)
        git(path, 'restore', '--source=' + commit, '--worktree', '--pathspec-from-file=-',
            '--pathspec-file-nul', data=_input(files))
    return True


def _prepared(cp):
    # Bind the entire approval to the durable ref while keeping Windows paths short.
    record = '\0'.join(str(cp[key]) for key in ('branch', 'task', 'revision', 'commit', 'before'))
    return 'prepared/' + hashlib.sha256(record.encode('utf-8')).hexdigest()


def _merge(root, left, right, base, *, reverse=False):
    # merge-tree never checks out conflict markers in the original or worker checkout.
    options = ['--merge-base=' + oid(base)] if reverse else []
    result = run(root, 'merge-tree', '--write-tree', '--name-only', '--no-messages', '-z',
                 *options, left, right, codes=(0, 1))
    tree, *files = result.stdout.decode('utf-8').split('\0')
    conflicts = sorted(set(filter(None, files)))
    if bool(result.returncode) != bool(conflicts):
        raise Unsafe('Không xác định được tệp xung đột. Giữ cả hai commit để kiểm tra.')
    tree = oid(tree)
    if not conflicts:
        # Git can follow a rename and silently edit an unapproved path. Check both
        # deltas from immutable objects, including for a selective reverse merge.
        approved = _names(root, *DIFF, '--name-only', base, right)
        actual = _names(root, *DIFF, '--name-only', left, tree)
        conflicts = sorted(actual - approved)
    return tree, conflicts


def prepare(state, cand, revision, commit):
    """Record this result on the board before advance(). Does not update the session branch."""
    if (type(revision) is not int or revision < 1 or cand['revision'] != revision
            or cand['commit'] != oid(commit)):
        raise Unsafe('Kết quả đã thay đổi. Hãy duyệt lại đúng phiên bản và commit.')
    root, before = state['root'], _tip(state)
    task = isolation._name(cand['task'])
    _bound(state, f'candidates/{task}/{revision}', commit)
    base = oid(cand['base'])
    if git(root, 'rev-parse', commit + '^') != base or git(root, 'merge-base', base, before) != base:
        raise Unsafe('Commit nền không thuộc lịch sử tích hợp.')
    cp = dict(before=before, after=commit, commit=commit, revision=revision, task=task,
              branch=state['branch'], conflicts=[])
    if base != before:
        tree, conflicts = _merge(root, before, commit, base)
        if conflicts:
            return dict(cp, after='', conflicts=conflicts)
        # Stable retry: no wall-clock date in the merge identity.
        date = git(root, 'show', '-s', '--format=%ct', commit)
        cp['after'] = oid(git(root, 'commit-tree', tree, '-p', before, '-p', commit,
                              '-m', f'Swarm integrate {task} v{revision}', timestamp=date))
    _bind(state, _prepared(cp), cp['after'])
    return cp


def advance(state, checkpoint):
    """CAS the exact reviewed change once. A crash after update-ref is replayable."""
    cp = checkpoint
    if cp['conflicts'] or cp['branch'] != state['branch']:
        raise Unsafe('Không thể tích hợp vì có xung đột hoặc sai nhánh.')
    before, after = oid(cp['before']), oid(cp['after'])
    _bound(state, _prepared(cp), after)
    current = _current(state)
    if state['tip'] not in (before, after) or current not in (before, after):
        raise Unsafe('Lịch sử tích hợp không khớp mốc đã lưu. Hãy kiểm tra lại.')
    if current == before:
        root = state['root']
        refs = git(root, 'worktree', 'list', '--porcelain', '-z').split('\0')
        if state['tip'] != before or 'branch ' + state['branch'] in refs:
            raise Unsafe('Nhánh tích hợp đã được mở hoặc thay đổi ngoài phiên.')
        git(root, 'update-ref', '--no-deref', state['branch'], after, before)
    state['tip'] = after
    return after


def preview(state):
    root, tip = Path(state['root']), _tip(state)
    changes = _changes(root, state['base'], tip)
    if git(root, 'rev-parse', 'HEAD') != tip:
        _guard_paths(root, changes['files'])
    return changes


def verify(state, check):
    """Run the caller's check against an isolated checkout of the entire proposed tip."""
    tip = _tip(state)
    if tip == state['base'] or not callable(check):
        raise Unsafe('Cần bản tích hợp và bước kiểm tra trước khi áp dụng.')
    work = isolation.worker(state, 'verify', 1, tip)
    try:
        project_id, check_id = results.identifiers(state['root'], dict(kind='integration', tip=tip))
        checked = check(Path(work['path']))
        verification = results.normalize(checked, kind='integration', project_id=project_id,
                                         check_id=check_id, false_status='failed')
        ok = verification['status'] == 'passed'
        path = isolation.checked_path(state, work)
        if (run(path, *DIFF, '--quiet', tip, '--', codes=(0, 1)).returncode
                or _tip(state) != tip):
            ok = False
            verification = dict(verification, status='failed',
                                reason='The isolated checkout changed during verification or the integrated tip moved.')
        if ok:
            _bind(state, 'verified/' + oid(state['base']), tip)
        return dict(tip=tip, branch=state['branch'], base=state['base'], ok=ok, verification=verification)
    finally:
        isolation.cleanup(state, work)


def applied(state):
    """Reconcile an interrupted apply without touching local edits made after the merge."""
    try:
        return (state['base'] != state['tip'] and _tip(state) == git(state['root'], 'rev-parse', 'HEAD'))
    except (OSError, ValueError, RuntimeError):
        return False


def _require_clean(state, expected):
    info = isolation.probe(state['root'])
    if not info['eligible'] or info['head'] != expected or info['source'] != state['source']:
        raise Unsafe('HEAD, nhánh hoặc tệp trong dự án đã thay đổi. Giữ nguyên dự án để kiểm tra.')


def _guard_paths(root, files):
    # Git merge overwrites ignored files by default, including colliding parent paths.
    for name, kind in files.items():
        key = edits.relative(root, name)
        if not key or kind == 'add' and (root / key).exists():
            raise Unsafe('Đường dẫn thay đổi trùng với tệp riêng hoặc đường dẫn liên kết.')
        if any((root / p).exists() and not (root / p).is_dir() for p in key.parents):
            raise Unsafe('Một tệp riêng trùng với thư mục cần tạo.')
    if files and _names(root, 'check-ignore', '--no-index', '--stdin', data=_input(files), codes=(0, 1)):
        raise Unsafe('Quy tắc bỏ qua tệp đã thay đổi. Hãy kiểm tra lại phạm vi tích hợp.')


def apply(state, verified, confirmed=False):
    """Only user-confirmed, reviewed and tested fast-forwards may touch the source tree."""
    root = Path(state['root'])
    if (confirmed is not True or not isinstance(verified, dict) or verified.get('ok') is not True
            or any(verified.get(k) != state[k] for k in ('tip', 'branch', 'base'))):
        raise Unsafe('Cần xác nhận và kiểm tra thành công đúng bản tích hợp hiện tại.')
    with isolation.writer(root):
        tip = _tip(state)
        _bound(state, 'verified/' + oid(state['base']), tip)
        if git(root, 'rev-parse', 'HEAD') == tip:
            return tip  # Recovery after successful merge but before the board was saved.
        _guard_paths(root, _changes(root, state['base'], tip)['files'])
        _require_clean(state, state['base'])
        git(root, 'merge', '--no-autostash', '--no-squash', '--ff-only', '--no-overwrite-ignore',
            '--no-edit', '--no-stat', '--', tip)
        if git(root, 'rev-parse', 'HEAD') != tip:
            raise Unsafe('HEAD không khớp sau khi áp dụng. Kiểm tra lịch sử trước khi tiếp tục.')
        return tip


def rollback(state, checkpoint=None):
    """Build a revert as a new reviewable proposal. The source remains on the applied tip."""
    root, tip = state['root'], _tip(state)
    if state['base'] == tip:
        raise Unsafe('Chưa có thay đổi để hoàn tác.')
    _require_clean(state, tip)
    before, after = oid(state['base']), tip
    if checkpoint is not None:
        before, after = oid(checkpoint['before']), oid(checkpoint['after'])
        _bound(state, _prepared(checkpoint), after)
        if checkpoint['branch'] != state['branch'] or git(root, 'merge-base', after, tip) != after:
            raise Unsafe('Mốc hoàn tác không thuộc lịch sử đã áp dụng.')
    if after == tip:
        tree = oid(git(root, 'rev-parse', before + '^{tree}'))
    else:
        # Reverse just that task's contribution relative to its first parent.
        tree, conflicts = _merge(root, tip, before, after, reverse=True)
        if conflicts:
            raise Unsafe('Hoàn tác xung đột tại ' + ', '.join(conflicts))
    _changes(root, tip, tree)
    revert = oid(git(root, 'commit-tree', tree, '-p', tip, '-m', f'Revert Swarm {state["run"]} {after}'))
    new = isolation.start(root, state['run'][:40] + '-revert-' + secrets.token_hex(6))
    if new['base'] != tip or new['source'] != state['source']:
        raise Unsafe('Nhánh dự án đã thay đổi trong lúc chuẩn bị hoàn tác.')
    git(root, 'update-ref', '--no-deref', new['branch'], revert, tip)
    new['tip'] = revert
    return new
