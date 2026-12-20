"""Local routing decisions. No calls to a model or external service."""
import re
import ast
import unicodedata

if __package__:
    from . import context, isolation
else:
    import context, isolation


def normalize(text):
    raw = unicodedata.normalize('NFD', text.casefold().replace('đ', 'd'))
    return ' '.join(''.join(c for c in raw if not unicodedata.combining(c)).split())


def local_status(goal):
    return normalize(goal) in {'git status', 'trang thai git', 'xem trang thai git', 'show git status'}


def status(workspace):
    return isolation.git(workspace, 'status', '--short', '--branch')[:12000]


def verified_literal(cfg, task, candidate):
    spec = cfg['route'].get('literal')
    if not spec or task['id'] != 'T1' or task['revision'] != 1 or not candidate:
        return False
    before, after, name = spec
    if before == after or candidate['excluded'] or candidate['files'] != {name: 'update'}:
        return False
    root = cfg['git']['root']
    try:
        a, b = [isolation.run(root, 'show', candidate[key] + ':' + name).stdout
                for key in ('base', 'commit')]
        src = before.encode()
        return (a.count(src) == 1 and a.replace(src, after.encode()) == b
                and 'old mode ' not in candidate['diff'])
    except (ValueError, RuntimeError, OSError):
        return False


def review_level(cfg, task, candidate):
    """Select a proven local check, otherwise require independent AI review."""
    if verified_literal(cfg, task, candidate):
        return 'L0', 'Git xác nhận chính xác thay đổi văn bản được yêu cầu.'
    match = re.fullmatch(r'Normalize line endings in ([\w./-]+\.py) to LF[.]?', cfg.get('goal', ''), re.I)
    if (match and candidate and not cfg['route'].get('risk')
            and task['id'] == 'T1' and task['revision'] == 1
            and not candidate['excluded'] and candidate['files'] == {match[1]: 'update'}):
        try:
            root = cfg['git']['root']
            before, after = [isolation.run(root, 'show', candidate[k] + ':' + match[1]).stdout
                             for k in ('base', 'commit')]
            normalized = before.replace(b'\r\n', b'\n').replace(b'\r', b'\n')
            if (before != after and after == normalized and 'old mode ' not in candidate['diff']
                    and ast.dump(ast.parse(before.decode('utf8'))) == ast.dump(ast.parse(after.decode('utf8')))):
                return 'L1', 'Git và AST xác nhận chỉ chuẩn hóa xuống dòng LF, không đổi cấu trúc Python.'
        except (ValueError, RuntimeError, OSError, SyntaxError, UnicodeError):
            pass
    # L1 validators must be independent of worker output and cover every
    # criterion. A passing project suite alone cannot establish that coverage.
    return 'L2', 'Cần reviewer độc lập xác minh từng tiêu chí.'


def compact(info, task):
    """Keep explicit instructions and direct dependencies. Never replay unrelated work."""
    info.pop('team', None)
    if info['title'] == info['goal'][:150]:
        info.pop('title')
    if info['assignment'] == info['goal']:
        info.pop('assignment')
    for item in info['accepted_dependencies']:
        item['evidence'] = context.clip(item['evidence'], 800)
    return {key: value for key, value in info.items() if value not in (None, '', [], {})}

def recommend(samples, models):
    """Only compare sustained, equally reliable configurations. No exploratory calls."""
    groups = {}
    for model, effort, tokens, passed in samples:
        if effort in models.get(model, ()):
            groups.setdefault((model, effort), []).append((tokens, passed))
    candidates = []
    for choice, rows in groups.items():
        if len(rows) < 20 or not all(ok and tokens > 0 for tokens, ok in rows):
            continue
        candidates.append((sum(tokens for tokens, _ in rows) / len(rows), choice))
    if len(candidates) < 2:
        return None
    candidates.sort()
    return candidates[0][1] if candidates[0][0] < .9 * candidates[1][0] else None


def history(root, cfg, models, completed=None):
    """Store aggregates for closed single-task Auto sessions only. Fail open to CLI defaults."""
    import hashlib
    import sqlite3
    from contextlib import closing
    route = cfg['route']
    if route['risk'] or route.get('split') or not route.get('learn', True):
        return None
    category = 'literal' if route['literal'] else 'write' if cfg['write'] else 'read'
    size = len(cfg['goal']) // 200
    key = hashlib.sha256(repr((cfg['workspace'], category, size, sorted(models.items()))).encode()).hexdigest()
    try:
        with closing(sqlite3.connect(root / 'auto.sqlite3', timeout=.25)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS runs (run TEXT PRIMARY KEY, bucket TEXT, model TEXT, effort TEXT, tokens INTEGER, passed INTEGER)')
            if completed:
                turns = cfg['turns']
                workers = [t for t in turns if t['mode']=='work']
                if workers and len(completed['tasks']) == 1:
                    w = workers[0]
                    known = all(t.get('usageKnown') for t in turns)
                    passed = completed['status']=='done' and len(workers)==1 and not any(
                        t.get('error') or t.get('interrupted') for t in turns)
                    db.execute('INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?)',
                               (completed['id'], key, w['model'], w['effort'],
                                sum(cfg['usage'].get(k, 0) for k in ('input','output')) if known else 0, passed))
                return None
            rows = db.execute('SELECT model, effort, tokens, passed FROM runs WHERE bucket=? ORDER BY rowid DESC LIMIT 200', (key,))
            return recommend(rows, models)
    except sqlite3.Error:
        return None


def route(goal, payload):
    """Panel compatibility adapter for the shared decision engine."""
    if __package__:
        from . import engine
    else:
        import engine
    return engine.decide(goal, payload)


def planning_limit(opts, route, remaining):
    if __package__:
        from . import engine
    else:
        import engine
    return engine.planning_limit(opts, route, remaining)
