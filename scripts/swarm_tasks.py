"""Shared task transitions. The caller holds the board's write lock until save."""

LEAD = 'coordinator'


def required(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'Supply non-empty {label}')
    return value


def check_role(roster, name, role):
    if not isinstance(name, str) or name not in roster or roster[name]['role'] != role:
        raise ValueError(f'Expected a {role} on this board, got {name!r}')


def dependencies(index, task_id, deps):
    """Only the proposed edges can introduce a cycle. Walk their ancestors once."""
    if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
        raise ValueError('Dependencies must be a list of task IDs')
    seen = set()
    stack = list(deps)
    while stack:
        dep = stack.pop()
        if dep == task_id:
            raise ValueError(f'Dependency cycle involving {task_id}')
        if dep not in index:
            raise ValueError(f'Unknown dependency {dep}')
        if dep not in seen:
            seen.add(dep)
            stack.extend(index[dep]['deps'])
    return list(dict.fromkeys(deps))


def complete(task):
    """A positive review alone cannot release a dependency with an unmerged candidate."""
    return task['state'] == 'done' and task.get('integration', '') in ('', 'integrated')


def waiting_on(index, item):
    return [dep for dep in item['deps'] if not complete(index[dep])]


def listing(data, member=None, ready=False):
    """Expose unmet prerequisites separately from an explicitly reported block."""
    roster = {m['name']: m for m in data['members']}
    if member is not None and member not in roster:
        raise ValueError('Unknown member')
    index = {t['id']: t for t in data['tasks']}
    rows = []
    for item in index.values():
        if member and member != LEAD and member not in (item['owner'], item['reviewer']):
            if item['owner'] or roster[member]['role'] != 'worker':
                continue
        waiting = waiting_on(index, item)
        available = data['status'] == 'active' and item['state'] in ('queued', 'changes') and not waiting
        if ready and not (available and (not member or member == LEAD or roster[member]['role'] == 'worker')):
            continue
        rows.append(dict(item, ready=available, waiting_on=waiting))
    return rows


def member_state(index, member):
    """Summarize all of a member's tasks, including independent review work."""
    verifier = member['role'] == 'verifier'
    field = 'reviewer' if verifier else 'owner'
    items = [t for t in index.values() if t[field] == member['name']]
    states = {t['state'] for t in items}
    if not items:
        return 'queued'
    if all(complete(t) for t in items):
        return 'done'
    if verifier:
        return 'review' if 'review' in states else 'waiting'
    for state in ('working', 'changes', 'blocked'):
        if state in states:
            return state
    if any(t['state'] == 'queued' and not waiting_on(index, t) for t in items):
        return 'queued'
    return 'waiting'


def descendants(index, task_id):
    # A task can depend on later IDs. Do not rely on creation order.
    children = {}
    for item in index.values():
        for dep in item['deps']:
            children.setdefault(dep, []).append(item['id'])
    queue = [task_id]
    seen = {task_id}
    for parent in queue:
        for child in children.get(parent, []):
            if child not in seen:
                queue.append(child)
                seen.add(child)
    return [index[key] for key in queue[1:]]


def apply(data, op, emit, *, actor=LEAD, task=None, title=None, brief='', owner=None,
          reviewer=None, deps=None, text=None, revision=None):
    """Apply one operation, returning its primary event. Only submit creates a revision."""
    roster = {m['name']: m for m in data['members']}
    index = {t['id']: t for t in data['tasks']}
    if not isinstance(actor, str) or actor not in roster:
        raise ValueError('Unknown actor')
    if op in ('add', 'assign', 'depend', 'reopen') and actor != LEAD:
        raise ValueError(f'Only the coordinator can {op} a task')
    if op != 'add' and (not isinstance(task, str) or task not in index):
        raise ValueError(f'Unknown task {task!r}')
    if op in ('submit', 'accept', 'changes', 'block', 'release', 'reopen'):
        required(text, 'evidence' if op == 'submit' else 'text')
    if op == 'add':
        task = f'T{len(index) + 1}'
        if task in index:
            raise ValueError('Duplicate task ID')
        if owner is not None:
            check_role(roster, owner, 'worker')
        if reviewer is not None:
            check_role(roster, reviewer, 'verifier')
        if not isinstance(brief, str):
            raise ValueError('Brief must be text')
        item = dict(id=task, title=required(title, 'title'), brief=brief, owner=owner,
                    reviewer=reviewer, deps=dependencies(index, task, [] if deps is None else deps),
                    state='queued', revision=0, evidence='', review='', reviewed_by=None, reason='')
        data['tasks'].append(item)
        index[task] = item
    else:
        item = index[task]

    previous = item['owner']
    state = item['state']
    changed = [(item, op)]
    if op == 'add':
        message = 'Tạo việc ' + title
    elif op == 'assign':
        check_role(roster, owner, 'worker')
        if state != 'queued' or previous:
            raise ValueError('Assign an unowned queued task. Release the current owner first.')
        item['owner'] = owner
        message = f'Giao việc cho @{owner}'
    elif op == 'depend':
        if state != 'queued':
            raise ValueError('Only queued tasks can change dependencies')
        item['deps'] = dependencies(index, task, deps)
        message = 'Cập nhật phụ thuộc ' + (', '.join(item['deps']) or '∅')
    elif op == 'claim':
        check_role(roster, actor, 'worker')
        if previous and previous != actor:
            raise ValueError(f'{task} is already assigned to {previous}')
        if state not in ('queued', 'changes', 'blocked'):
            raise ValueError(f'Cannot claim {task} in state {state}')
        waiting = waiting_on(index, item)
        if waiting:
            raise ValueError('Waiting for ' + ', '.join(waiting))
        message = required(text, 'text') if text else 'Đã nhận việc'
        # The previous review remains as feedback, while its decision no longer
        # applies to the in-progress revision.
        item.pop('review_result', None)
        item.update(owner=actor, state='working', reviewed_by=None, reason='')
    elif op in ('submit', 'block'):
        if actor != previous or state != 'working':
            raise ValueError('Only the worker who claimed this task can submit or block it')
        if op == 'block':
            item.update(state='blocked', reason=text)
        else:
            if waiting_on(index, item):
                raise ValueError('Unfinished dependencies')
            item.pop('review_result', None)
            item.update(state='review' if item['reviewer'] else 'done', evidence=text,
                        revision=item['revision'] + 1, review='', reviewed_by=None, reason='')
        message = text
    elif op in ('accept', 'changes'):
        if state != 'review' or not item['reviewer'] or actor not in (item['reviewer'], LEAD):
            raise ValueError('Only the assigned verifier or coordinator can review a pending submission')
        if type(revision) is not int or revision != item['revision']:
            raise ValueError(f'Review requires the current submission revision {item["revision"]}')
        item.update(state='done' if op == 'accept' else 'changes', reviewed_by=actor, review=text,
                    reason=text if op == 'changes' else '')
        message = text
    elif op == 'release':
        if not previous or actor not in (previous, LEAD) or state in ('review', 'done'):
            raise ValueError('Only the owner or coordinator can release assigned work outside review or done')
        item.update(state='queued', owner=None, reason=text, review='', reviewed_by=None, evidence='')
        message = text
    elif op == 'reopen':
        if state != 'done':
            raise ValueError('Only completed work can be reopened')
        item.pop('review_result', None)
        item.update(state='changes', reason=text, review='', reviewed_by=None, evidence='')
        message = text
        for child in descendants(index, task):
            if child['state'] != 'queued':
                child.pop('review_result', None)
                child.update(state='queued', evidence='', review='', reviewed_by=None,
                             reason=f'Cần kiểm tra lại sau khi mở lại {task}')
                changed.append((child, 'invalidate'))
    else:
        raise ValueError(f'Unknown operation {op!r}')

    # Capture member deltas and task snapshots for replay. Never mutate old snapshots.
    touched = {previous}
    for row, _ in changed:
        touched.update((row['owner'], row['reviewer']))
        for other in index.values():
            if row['id'] in other['deps']:
                touched.add(other['owner'])
    updates = {}
    for name in sorted(touched - {None}):
        member = roster[name]
        new_state = member_state(index, member)
        if member['state'] != new_state:
            updates[name] = member['state'] = new_state

    for row, action in changed:
        targets = [LEAD, row['owner'], row['reviewer']]
        if action == 'release':
            targets.append(previous)
        if not row['owner']:
            targets.extend(n for n, m in roster.items() if m['role'] == 'worker')
        if complete(row):
            targets.extend(t['owner'] for t in index.values()
                           if row['id'] in t['deps'] and not waiting_on(index, t))
        to = list(dict.fromkeys(n for n in targets if n and n != actor))
        detail = message if row is item else row['reason']
        event = emit(data, actor, to, f'{row["id"]} · {detail}', 'task', task=row['id'], op=action,
                     state=row['state'], revision=row['revision'], snapshot=dict(row),
                     member_states=updates if row is item else {})
        if row is item:
            result = event
            for name in updates:
                roster[name]['last'] = event['seq']
    return result
