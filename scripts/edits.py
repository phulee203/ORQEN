"""Best-effort text diffs for edits made outside Codex's patch tool."""
import difflib
import os
from pathlib import Path
import stat
import time

# Limit both work per turn and data kept in memory. Nothing is saved until a
# worker identifies an edited file inside this project.
MAX_FILE = 128 * 1024
MAX_BYTES = 12 * 1024 * 1024
MAX_ENTRIES = 4000
MAX_SECONDS = 2.0
MAX_LINES = 4000
IGNORE = frozenset('node_modules __pycache__ target dist build vendor coverage venv cache out'.split())
TEXT = frozenset('''py pyi md txt html htm css scss less js jsx mjs cjs ts tsx vue svelte json jsonc
xml yml yaml toml sql go java rs kt rb c h cc cpp hpp cs swift dart php sh bat cmd ps1 lua r jl ex exs
clj scala gradle cmake tex rst org csv tsv graphql gql proto dockerfile ini cfg'''.split())
PRIVATE = ('secret', 'password', 'credential', 'privatekey', 'private_key', 'token', 'id_rsa', 'auth.json')


def relative(workspace, name):
    """Normalize local, project-relative file references without accepting parent traversal."""
    if not isinstance(name, str) or not name.strip() or len(name) > 4096:
        return None
    if any(ord(c) < 32 for c in name) or name.replace('\\', '/').startswith('//'):
        return None
    try:
        source = Path(name)
        if '..' in source.parts or (source.anchor and not source.is_absolute()):
            return None
        path = (workspace / source).relative_to(workspace)
        if not path.parts or any(':' in p or p.endswith((' ', '.')) for p in path.parts):
            return None
        node = workspace
        for part in path.parts:
            node = node / part
            try:
                if linked(node.lstat()):
                    return None
            except FileNotFoundError:
                break
        if node.resolve().is_relative_to(workspace.resolve()):
            return path
    except (OSError, ValueError, RuntimeError):
        pass
    return None


def scope(names):
    """Optional exact files or folders. Reject ambiguous and out-of-tree names."""
    if not isinstance(names, list) or len(names) > 100:
        raise ValueError('Phạm vi cần tối đa 100 đường dẫn tương đối.')
    paths = []
    for name in names:
        if not isinstance(name, str) or len(name) > 4096 or any(ord(c) < 32 for c in name):
            raise ValueError('Phạm vi tệp không hợp lệ.')
        path = Path(name.replace('\\', '/'))
        if (path.anchor or not path.parts or any(p.startswith('.') or ':' in p or p.endswith((' ', '.'))
                                                 for p in path.parts)):
            raise ValueError('Phạm vi chỉ nhận đường dẫn tương đối trong dự án.')
        paths.append(path.as_posix())
    return list(dict.fromkeys(paths))


def reported(workspace, names):
    """Without an explicit directory grant, a file report cannot approve an entire folder."""
    out = []
    for name in names or []:
        key = relative(workspace, name)
        if key and not (workspace / key).is_dir() and permitted(key):
            out.append(key.as_posix())
    return list(dict.fromkeys(out))[:100]


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_file_attributes', 0) & 0x400)


def permitted(path):
    name = path.name.lower()
    return not any(p.startswith('.') or p.lower() in IGNORE for p in path.parts) and (
        path.suffix.lower()[1:] in TEXT or name in ('dockerfile', 'makefile', 'license', 'readme')
    ) and not any(k in path.as_posix().lower() for k in PRIVATE)


def read_text(path, info):
    if not stat.S_ISREG(info.st_mode) or linked(info) or info.st_size > MAX_FILE or info.st_nlink > 1:
        return None
    with path.open('rb') as f:
        raw = f.read(MAX_FILE + 1)
    if len(raw) > MAX_FILE or b'\0' in raw or raw.count(b'\n') > MAX_LINES:
        return None
    raw.decode('utf-8')
    return raw


class Baseline:
    """Track small source files and completed directory listings for a single writing turn."""
    def __init__(self, workspace, excluded, stop):
        self.workspace = workspace
        self.excluded = excluded
        self.before = {}
        self.seen = set()
        self.complete = set()
        left = MAX_BYTES
        deadline = time.monotonic() + MAX_SECONDS
        if workspace.is_relative_to(excluded):
            return
        folders = [Path()]
        for folder in folders:
            try:
                if folder.parts and relative(workspace, str(folder)) != folder:
                    continue
                with os.scandir(workspace / folder) as entries:
                    for entry in entries:
                        if stop.is_set() or len(self.seen) >= MAX_ENTRIES or time.monotonic() >= deadline:
                            return
                        key = folder / entry.name
                        self.seen.add(key)
                        if entry.name.startswith('.') or entry.name.lower() in IGNORE or workspace / key == excluded:
                            continue
                        try:
                            info = entry.stat(follow_symlinks=False)
                            if linked(info):
                                continue
                            if stat.S_ISDIR(info.st_mode):
                                folders.append(key)
                            elif info.st_size <= left and permitted(key) and not any(
                                    linked((workspace / p).lstat()) for p in key.parents if p.parts):
                                raw = read_text(workspace / key, info)
                                if raw is not None:
                                    self.before[key] = raw
                                    left -= len(raw)
                        except (OSError, UnicodeError):
                            pass
                self.complete.add(folder)
            except OSError:
                pass

    def compare(self, key):
        if (not permitted(key) or (self.workspace / key).is_relative_to(self.excluded)
                or relative(self.workspace, str(key)) != key):
            return None
        old = self.before.get(key)
        if old is None:
            # If the scan was incomplete or a file was skipped, never invent its old content.
            if not any(p.parent in self.complete and p not in self.seen for p in [key, *key.parents] if p.parts):
                return None
        path = self.workspace / key
        try:
            current = read_text(path, path.lstat())
            if current is None:
                return None
        except FileNotFoundError:
            current = None
        except (OSError, UnicodeError):
            return None
        if old == current:
            return None
        kind = 'add' if old is None else 'delete' if current is None else 'update'
        name = key.as_posix()
        lines = difflib.unified_diff((old or b'').decode('utf8').splitlines(True),
                                     (current or b'').decode('utf8').splitlines(True),
                                     '/dev/null' if old is None else 'a/' + name,
                                     '/dev/null' if current is None else 'b/' + name)
        diff = ''.join(s if s.endswith('\n') else s + '\n\\ No newline at end of file\n' for s in lines)
        return kind, diff or f'{kind} {name} (0 bytes)\n'

    def supplement(self, job, result, limit):
        names = result.get('files')
        if not isinstance(names, list):
            names = []
        known = {relative(self.workspace, p) for p in job.files} if job.diff else set()
        added = []
        size = 0
        for name in [*job.files, *names[:100]]:
            key = relative(self.workspace, name)
            if key is None or key in known:
                continue
            known.add(key)
            preview = self.compare(key)
            if preview:
                kind, diff = preview
                job.files[key.as_posix()] = kind
                added.append(diff)
                size += len(diff)
                if size >= limit:
                    break
        if added:
            job.diff += '\n[So sánh tệp trước và sau lượt chạy. Có thể bao gồm chỉnh sửa đồng thời.]\n' + '\n'.join(added)
