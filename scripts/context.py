"""Bounded, board-local decision history and prompt context."""
import re

if __package__:
    from . import board
else:
    import board


# Only user-facing text is eligible. Mask common sensitive fragments before
# shortening, since truncating a credential first can defeat recognition.
_PRIVATE = re.compile(
    r'(?ims)<(think|analysis|reasoning)\b[^>]*>.*?(?:</\1>|\Z)'
    r'|\x60{3}(?:log|logs|stderr|stdout|traceback|reasoning)\b.*?(?:\x60{3}|\Z)'
    r'|^[ \t]*(?:private reasoning|chain[- ]of[- ]thought|raw logs?|traceback \(most recent call last\))\s*:.*\Z'
    r'|^[ \t]*\[(?:DEBUG|TRACE|INFO|ERROR|WARN)\][^\r\n]*')
_SENSITIVE = re.compile(
    r'(?i)\b(?:authorization|(?:set-)?cookie)[\'"]?\s*[:=][^\r\n]+'
    r'|\b(?:[\w-]{0,48}?(?:api[_-]?key|token|password|secret)|passwd)[\'"]?\s*[:=]\s*'
    r'(?:"[^"\r\n]*"|\'[^\'\r\n]*\'|[^\s&,;]+)'
    r'|\bbearer\s+[^\s,;]+'
    r'|\b(?:sk-|gh[pousr]_|github_pat_|xox[baprs]-)[\w-]{12,}'
    r'|\beyJ[\w-]+\.[\w-]+\.[\w-]+'
    r'|://[^\s/@]+:[^\s/@]+@')


def redact(text):
    return _SENSITIVE.sub('[đã ẩn]', _PRIVATE.sub('[đã ẩn]', text))


def clip(text, limit):
    if limit <= 0 or not text:
        return ''
    safe = redact(text)
    return safe if len(safe) <= limit else safe[:limit - 1] + '…'


def _text(post):
    if post.get('op') in ('changes', 'reopen', 'accept'):
        snapshot = post.get('snapshot', {})
        return snapshot.get('reason') or snapshot.get('review') or post['text']
    return post['text']


def _direction(post):
    return (post['kind'] == 'message' and post['author'] == board.LEAD
            and not any(post.get(flag) for flag in ('system', 'question', 'peer')))


def _recent(entries, limit):
    """Reserve space for each current instruction before filling with recent history."""
    if len(entries) <= limit:
        return entries
    latest = {(d['scope'], d['source']): d['seq'] for d in entries}
    entries.sort(key=lambda d: (latest[d['scope'], d['source']] == d['seq'], d['seq']), reverse=True)
    return sorted(entries[:limit], key=lambda d: d['seq'])


def _memory(data):
    cfg = data['console']
    identity = dict(run=data['id'], workspace=cfg['workspace'], through=len(data['posts']))
    cached = cfg.get('memory', {})
    if all(cached.get(k) == v for k, v in identity.items()):
        return cached
    workers = {m['name'] for m in data['members'] if m['role'] == 'worker'}
    revisions, latest, entries = {}, {}, []
    for post in data['posts']:
        task = post.get('task')
        if task and 'revision' in post:
            revisions[task] = post['revision']
        if not _direction(post) and post.get('op') not in ('changes', 'reopen', 'accept'):
            continue
        if task:
            scopes = [task]
        else:
            targets = workers.intersection(post['to'])
            scopes = ['project'] if workers == targets else sorted(targets)
        for scope in scopes:
            channel = (scope, post['author'])
            entries.append(dict(seq=post['seq'], source=post['author'], scope=scope,
                                revision=revisions.get(task, 0), supersedes=latest.get(channel),
                                text=clip(_text(post), 1000)))
            latest[channel] = post['seq']
    return dict(identity, entries=_recent(entries, 64))


def sync(data):
    """Update under the board lock. Older boards remain readable without rewriting them."""
    data['console']['memory'] = _memory(data)


def decisions(data, key=None, owner=None):
    if not data:
        return []
    entries = _memory(data)['entries']
    if key is None:
        return entries
    return _recent([d for d in entries if d['scope'] in (key, owner, 'project')], 8)


def conversation(data, key, owner):
    recent, pinned = [], {}
    for post in reversed(data['posts']):
        if post.get('system'):
            continue
        own = post.get('task') == key
        recipient = owner in post['to'] and (not post.get('task') or (
            post.get('peer') and post.get('target_task') in (None, key)))
        correction = own and post.get('op') in ('changes', 'reopen')
        if not correction and not (post['kind'] == 'message' and (own or recipient)):
            continue
        if correction or _direction(post):
            pinned.setdefault('review' if correction else 'user', post)
        if len(recent) < 30:
            recent.append(post)
        elif len(pinned) == 2:
            break
    # A review can be much longer than a user message. Keep room for both.
    budget, included = 24000, {}
    for post in [*pinned.values(), *recent]:
        if not budget or len(included) == 30:
            break
        seq = post['seq']
        if seq in included:
            continue
        correction = post.get('op') in ('changes', 'reopen')
        kind = 'correction' if correction else 'question' if post.get('question') else 'message'
        text = clip(_text(post), min(8000, budget))
        included[seq] = {'seq': seq, 'from': post['author'], 'kind': kind, 'text': text}
        budget -= len(text)
    return sorted(included.values(), key=lambda m: m['seq'])
