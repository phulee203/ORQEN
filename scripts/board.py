"""Coordinate local Swarm tasks, reviews and messages. Python 3.9+."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sys
import tempfile
import time

if __package__:
    from . import swarm_tasks
else:
    import swarm_tasks


HOME = Path(os.getenv('CODEX_HOME') or Path.home() / '.codex')
ROOT = Path(os.getenv('CODEX_SWARM_HOME') or HOME / 'swarm').expanduser().resolve()
TEMPLATE = Path(__file__).resolve().parents[1] / 'assets' / 'board.html'
LEAD = 'coordinator'
GROUPS = {'workers': 'worker', 'verifiers': 'verifier', 'all': None}
STATES = ('queued', 'working', 'waiting', 'review', 'changes', 'done', 'blocked', 'stopped')
PREFIX, SUFFIX = 'window.swarmUpdate(', ');'


def latest_path(workspace=None):
    scope = os.path.normcase(str((workspace or Path.cwd()).resolve())) + '\0' + os.getenv('CODEX_THREAD_ID', '')
    return ROOT / ('latest-' + hashlib.sha256(scope.encode()).hexdigest() + '.txt')


def ensure_available(path):
    if (path / '.delete-pending').exists():
        raise ValueError('This session record is being deleted.')


def directory(run_id):
    if not run_id:
        try:
            run_id = latest_path().read_text(encoding='ascii').strip()
        except FileNotFoundError:
            raise ValueError('No Swarm board in this directory and thread. Supply a run ID.') from None
    if not re.fullmatch('[0-9a-f]{12}', run_id):
        raise ValueError('Invalid Swarm ID')
    path = ROOT / run_id
    if not path.is_dir() or path.resolve().parent != ROOT.resolve():
        raise ValueError('Unknown Swarm ID')
    ensure_available(path)
    return path


@contextmanager
def writer(path, name='write.lock', timeout=10):
    # The OS releases this lock when the file closes, even on process failure.
    with (path / name).open('a+b') as f:
        deadline = time.monotonic() + timeout
        if os.name == 'nt':
            import msvcrt
            f.seek(0)
        else:
            import fcntl
        while True:
            try:
                if os.name == 'nt':
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except (BlockingIOError, PermissionError):
                if time.monotonic() >= deadline:
                    raise TimeoutError(f'Busy lock {name}') from None
                time.sleep(0.025)
        yield


def atomic_write(path, value):
    # Readers and the file:// dashboard always see a complete snapshot.
    with tempfile.NamedTemporaryFile('w', encoding='ascii', dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(value)
    try:
        for attempt in range(10):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                if attempt == 9:
                    raise
                time.sleep(0.02 * (attempt + 1))
    finally:
        tmp.unlink(missing_ok=True)


def save(path, data):
    ensure_available(path)
    encoded = json.dumps(data, ensure_ascii=True, separators=(',', ':')).replace('<', r'\u003c')
    atomic_write(path / 'data.js', PREFIX + encoded + SUFFIX)


def read(path):
    ensure_available(path)
    value = (path / 'data.js').read_text(encoding='ascii').strip()
    if not value.startswith(PREFIX) or not value.endswith(SUFFIX):
        raise ValueError('Invalid board data')
    data = json.loads(value[len(PREFIX):-len(SUFFIX)])
    if data['id'] != path.name:
        raise ValueError('Mismatched board ID')
    # Upgrade pre-task boards in memory. A read alone never rewrites history.
    data.setdefault('tasks', [])
    data.setdefault('acks', {})
    return data


def nonempty(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Supply non-empty text')
    return value


def emit(data, author, to, text, kind, **fields):
    event = dict(seq=len(data['posts']) + 1, time=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                 author=author, to=to, text=nonempty(text), kind=kind, **fields)
    data['posts'].append(event)
    for m in data['members']:
        if m['name'] in (author, fields.get('subject')):
            m['last'] = event['seq']
    return event


def start(args):
    return create(args.title, args.worker, args.verifier)


def create(title, worker, verifier=(), *, workspace=None):
    """Create a local board from (name, brief) pairs and return a CLI-compatible receipt."""
    names = set(GROUPS) | {LEAD}
    members = [dict(name=LEAD, role=LEAD, brief='Điều phối, tích hợp và kiểm tra kết quả', state='working', last=0)]
    for role, entries in [('worker', worker), ('verifier', verifier)]:
        for name, brief in entries:
            if not isinstance(name, str) or name in names or not re.fullmatch('[a-z][a-z0-9]*(?:-[a-z0-9]+)*', name):
                raise ValueError(f'Invalid, reserved or duplicate member name: {name}')
            names.add(name)
            members.append(dict(name=name, role=role, brief=nonempty(brief), state='queued', last=0))
    if not any(m['role'] == 'worker' for m in members):
        raise ValueError('At least one worker is required')
    path = ROOT / secrets.token_hex(6)
    data = dict(id=path.name, html=str(path / 'board.html'), title=nonempty(title),
                status='active', members=members, posts=[], tasks=[], acks={})
    emit(data, LEAD, [], data['title'], 'start')
    for member in members[1:]:
        emit(data, LEAD, [member['name']], member['brief'], 'brief')
    path.mkdir(parents=True, mode=0o700)
    shutil.copyfile(TEMPLATE, data['html'])
    save(path, data)
    atomic_write(latest_path(workspace), data['id'])
    return {key: data[key] for key in ('id', 'html', 'status')}


def recipients(roster, author, targets):
    result = []
    for key in targets or [LEAD]:
        key = key.removeprefix('@')
        if key in roster:
            matches = [key]
        elif key in GROUPS:
            matches = [n for n, m in roster.items() if n != author and GROUPS[key] in (None, m['role'])]
        else:
            matches = [n for n in roster if n != author and re.fullmatch(re.escape(key) + '-[0-9]+', n)]
        if not matches:
            raise ValueError('Unknown or empty destination: ' + key)
        result.extend(matches)
    return list(dict.fromkeys(result))


def inbox(data, member, after=0, limit=None):
    """Return oldest unread deliveries first. Reading never acknowledges them."""
    if not any(m['name'] == member for m in data['members']):
        raise ValueError('Unknown member')
    if type(after) is not int or after < 0 or (limit is not None and (type(limit) is not int or limit < 1)):
        raise ValueError('Use a non-negative sequence and a positive limit')
    cursor = max(after, data.get('acks', {}).get(member, 0))
    return [p for p in data['posts'] if p['seq'] > cursor and member in p['to']][:limit]


def post(data, roster, *, author, text, to=None, state=None, subject=None):
    if subject is not None and not state:
        raise ValueError('--for requires --state')
    if subject is None:
        subject = author
    if not isinstance(author, str) or not isinstance(subject, str) or author not in roster or subject not in roster:
        raise ValueError('Unknown author or subject')
    if state is not None and state not in STATES:
        raise ValueError('Unknown member state')
    if subject != author and author != LEAD and not (
        roster[author]['role'] == 'verifier' and roster[subject]['role'] == 'worker' and state == 'changes'
    ):
        raise ValueError('Only the coordinator or a verifier requesting changes can update another member')
    if to is not None and (not isinstance(to, list) or not all(isinstance(n, str) for n in to)):
        raise ValueError('Pass destinations as a list of names or groups')
    targets = recipients(roster, author, to)
    nonempty(text)
    member = roster[subject]
    reopen = member['role'] == 'worker' and member['state'] == 'done' and state and state != 'done'
    if state == 'done' and any(t['state'] != 'done' and subject in (t['owner'], t['reviewer'])
                               for t in data['tasks']):
        raise ValueError('Complete or release pending tasks before marking this member done')
    if reopen and any(t['owner'] == subject for t in data['tasks']):
        raise ValueError('Use reopen with the task ID to invalidate previous reviews')
    fields = {}
    if state:
        member['state'] = state
        fields = dict(subject=subject, state=state)
    result = emit(data, author, targets, text, 'state' if fields else 'message', **fields)
    if reopen:
        # Brief-only workers on legacy boards have no explicit reviewer map.
        for name, other in roster.items():
            if other['role'] == 'verifier' and other['state'] == 'done':
                other['state'] = 'review'
                emit(data, LEAD, [name], f'Cần duyệt lại phần việc của @{subject}.',
                     'state', subject=name, state='review')
    return result


def apply(data, op, **kwargs):
    """Apply a mutation in memory. Hold writer(path) across read, apply and save."""
    if data['status'] != 'active':
        raise ValueError('Board is closed')
    data.setdefault('tasks', [])
    data.setdefault('acks', {})
    roster = {m['name']: m for m in data['members']}
    if op == 'post':
        return post(data, roster, **kwargs)
    if op == 'ack':
        name, through = kwargs.get('member'), kwargs.get('through')
        if not isinstance(name, str) or name not in roster:
            raise ValueError('Unknown member')
        if type(through) is not int or not 0 <= through <= len(data['posts']):
            raise ValueError('Acknowledge only an existing sequence number')
        previous = data['acks'].get(name, 0)
        data['acks'][name] = max(previous, through)
        return dict(member=name, through=data['acks'][name])
    if op == 'finish':
        outcome = kwargs.get('outcome')
        if outcome not in ('done', 'blocked', 'stopped'):
            raise ValueError('Unknown outcome')
        text = nonempty(kwargs.get('text'))
        pending = [n for n, m in roster.items() if n != LEAD and m['state'] != 'done']
        tasks = [t['id'] for t in data['tasks'] if not swarm_tasks.complete(t)]
        if outcome == 'done' and (pending or tasks):
            raise ValueError('Still pending: ' + ', '.join(tasks + pending))
        data['status'] = outcome
        for name in pending + [LEAD]:
            roster[name]['state'] = outcome
        return emit(data, LEAD, [n for n in roster if n != LEAD], text, 'finish', state=outcome)
    return swarm_tasks.apply(data, op, emit, **kwargs)


def update(args):
    path = directory(args.id)
    kwargs = {k: v for k, v in vars(args).items() if k not in ('action', 'id')}
    with writer(path):
        data = read(path)
        if 'console' in data and args.action != 'ack':
            raise ValueError('Use the active panel to manage this run.')
        result = apply(data, args.action, **kwargs)
        save(path, data)
        return result


def query(args):
    data = read(directory(args.id))
    if args.action == 'tasks':
        rows = swarm_tasks.listing(data, args.member, args.ready)
        if args.json:
            return dict(id=data['id'], status=data['status'], tasks=rows)
        for row in rows:
            waiting = ' waiting for ' + ', '.join(row['waiting_on']) if row['waiting_on'] else ''
            print(row['id'], row['state'] + waiting, row['owner'] or '-', '→', row['reviewer'] or '-',
                  f'v{row["revision"]}', '|', row['title'])
            for field in ('brief', 'evidence', 'review', 'reason'):
                if row[field] and not (field == 'reason' and row[field] == row['review']):
                    print('   ', field, '|', row[field])
        if not rows:
            print('No matching tasks.')
    else:
        posts = inbox(data, args.member, args.after, args.limit)
        if args.json:
            return dict(id=data['id'], member=args.member, through=data['acks'].get(args.member, 0), posts=posts)
        for event in posts:
            print('#' + str(event['seq']), event['author'], '|', event['text'])
        if not posts:
            print('No unread messages.')


def show(args):
    path = directory(args.id)
    after = args.after
    first = True
    while True:
        data = read(path)
        if args.member and not any(m['name'] == args.member for m in data['members']):
            raise ValueError('Unknown member')
        posts = [p for p in data['posts'] if p['seq'] > after and
                 (not args.member or args.member in [p['author'], p.get('subject'), *p['to']])]
        if first and args.limit:
            posts = posts[-args.limit:]
        if args.json:
            return dict(data, posts=posts)
        if first or posts:
            print(data['title'], '|', data['id'], '|', data['status'])
            print('   '.join(m['name'] + '=' + m['state'] for m in data['members']))
            if first:
                print(data['html'])
            for p in posts:
                print('#' + str(p['seq']), p['author'], '->', ', '.join(p['to']) or '*', '|', p['text'])
            sys.stdout.flush()
        if not args.follow or data['status'] != 'active':
            return
        first = False
        after = data['posts'][-1]['seq']
        time.sleep(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        'Use COMMAND --help for details. IDs such as T1 are scoped to one board. '
        'Writes return JSON. Read commands accept --json.'))
    commands = parser.add_subparsers(dest='action', required=True, metavar='COMMAND')

    def command(action, help_text, *, optional_id=False):
        cmd = commands.add_parser(action, help=help_text, description=help_text)
        if action != 'start':
            cmd.add_argument('id', metavar='ID', nargs='?' if optional_id else None, help='board ID')
        return cmd

    begin = command('start', 'Create a board and brief its team')
    begin.add_argument('title')
    for role in ('worker', 'verifier'):
        begin.add_argument('--' + role, action='append', nargs=2, metavar=('NAME', 'BRIEF'),
                           default=[], required=role == 'worker')
    board = command('board', 'Read a board (default is latest in this directory and thread)', optional_id=True)
    board.add_argument('--member', help='filter activity involving this member')
    mode = board.add_mutually_exclusive_group()
    mode.add_argument('--json', action='store_true')
    mode.add_argument('--follow', action='store_true')
    post_cmd = command('post', 'Send a message or report a member state')
    post_cmd.add_argument('author')
    post_cmd.add_argument('text')
    post_cmd.add_argument('--to', action='append', help='member or @group, repeatable (default coordinator)')
    post_cmd.add_argument('--state', choices=STATES)
    post_cmd.add_argument('--for', dest='subject', help='member whose state changes')
    mail = command('inbox', 'Read unread deliveries, oldest first, without acknowledging them')
    mail.add_argument('member')
    mail.add_argument('--json', action='store_true')
    for cmd in (board, mail):
        cmd.add_argument('--after', type=int, default=0, help='only sequences above this number')
        cmd.add_argument('--limit', type=int, help='maximum posts to return')
    ack = command('ack', 'Acknowledge deliveries through a sequence number for one member')
    ack.add_argument('member')
    ack.add_argument('through', type=int, help='last sequence seen')
    tasks = command('tasks', 'List assignments, prerequisites, evidence and review decisions')
    tasks.add_argument('--member', help='show own assignments and available pool for a worker')
    tasks.add_argument('--ready', action='store_true', help='only queued or returned tasks with prerequisites done')
    tasks.add_argument('--json', action='store_true')
    add = command('add', 'Add a queued task to the shared list')
    add.add_argument('title')
    add.add_argument('--brief', default='', help='scope and completion criteria')
    add.add_argument('--owner', help='reserve for this worker, otherwise any worker can claim')
    add.add_argument('--reviewer', help='require approval by a verifier (omit to finish on submit)')
    add.add_argument('--depends', dest='deps', action='append', metavar='TASK', help='prerequisite ID, repeatable')
    assign = command('assign', 'Reserve an unowned queued task for a worker')
    assign.add_argument('task')
    assign.add_argument('owner')
    depend = command('depend', 'Replace the prerequisites of a queued task. Omit prerequisites to clear them.')
    depend.add_argument('task')
    depend.add_argument('deps', nargs='*', metavar='PREREQUISITE')
    for op, description in (
        ('claim', 'Take a ready task or retry your blocked or returned work'),
        ('submit', 'Submit evidence to the verifier, or finish if none was assigned'),
        ('accept', 'Approve the specified submission as its verifier or coordinator'),
        ('changes', 'Return the specified submission to its worker for corrections'),
        ('block', 'Report why the claimed task cannot proceed'),
        ('release', 'Return a task to the shared pool as its owner or coordinator'),
        ('reopen', 'Reopen a completed task as coordinator and invalidate dependent results'),
    ):
        cmd = command(op, description)
        cmd.add_argument('task', help='task ID such as T1')
        cmd.add_argument('actor', help='member name')
        cmd.add_argument('text', nargs='?' if op == 'claim' else None,
                         help='completion evidence' if op == 'submit' else 'note or reason')
        if op in ('accept', 'changes'):
            cmd.add_argument('--revision', type=int, required=True, help='submission number you inspected')
    finish = command('finish', 'Close and freeze a board. Success requires all tasks and members done.')
    finish.add_argument('outcome', choices=['done', 'blocked', 'stopped'])
    finish.add_argument('text')
    args = parser.parse_args()
    try:
        handler = {'start': start, 'board': show, 'tasks': query, 'inbox': query}.get(args.action, update)
        result = handler(args)
        if result is not None:
            print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError, IndexError) as e:
        parser.exit(1, f'Swarm: {e}\n')
    except KeyboardInterrupt:
        parser.exit(130)


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    main()
