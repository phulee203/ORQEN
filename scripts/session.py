"""Local team scheduler. Persist intent before dispatch. No model runs on open."""
from contextlib import contextmanager, ExitStack
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import threading
import time

if __package__:
    from . import board, budget, codex_client as client, context as task_context
    from . import auto_planner, router, delivery, edits, isolation, replan, swarm_tasks, acceptance, results, session_archive
else:
    import board
    import budget
    import context as task_context
    import auto_planner
    import router
    import delivery
    import isolation
    import replan
    import codex_client as client
    import edits
    import swarm_tasks
    import acceptance
    import results
    import session_archive

MAX_TASKS = replan.MAX_TASKS
MAX_DIFF = 200_000
REVIEWER = 'review'


def clean(value, name='Nội dung', length=8000):
    if not isinstance(value, str) or not value.strip() or '\x00' in value or len(value) > length:
        raise ValueError(f'{name} cần từ 1 đến {length} ký tự.')
    value.encode('utf-8')
    return value.strip() if name in ('Thư mục', 'Mã phiên') else task_context.redact(value.strip())


def local_folder(value):
    raw = str(value).strip().strip('"')
    if not raw or raw.replace('\\', '/').startswith('//'):
        raise ValueError('Hãy chọn thư mục cục bộ.')
    path = Path(raw).expanduser()
    if not path.is_absolute() or not path.is_dir():
        raise ValueError('Nhập đường dẫn tuyệt đối đến một thư mục có sẵn trên máy.')
    return path.resolve(strict=True)


def roster(parallel):
    if type(parallel) is not int or not 1 <= parallel <= 4:
        raise ValueError('Chọn từ 1 đến 4 agent.')
    return [f'agent-{i + 1}' for i in range(parallel)]


def assignment(row, workers):
    if not isinstance(row, dict) or row.get('owner') not in workers:
        raise ValueError('Chọn agent có trong nhóm.')
    return dict(title=clean(row.get('title'), 'Tên việc', 180),
                brief=clean(row.get('brief'), 'Yêu cầu'), owner=row['owner'])


def validate_plan(rows, parallel):
    workers = roster(parallel)
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_TASKS:
        raise ValueError(f'Cần từ 1 đến {MAX_TASKS} việc.')
    plan = []
    for row in rows:
        task = assignment(row, workers)
        if row.get('scope') is not None:
            task['scope'] = edits.scope(row['scope'])
        if row.get('readOnly') is True:
            task['readOnly'] = True
        task['criteria'] = acceptance.build(row.get('criteria'), task['brief'])
        deps = row.get('deps', [])
        if not isinstance(deps, list) or any(type(i) is not int or not 1 <= i <= len(rows) for i in deps):
            raise ValueError('Số thứ tự việc phụ thuộc không hợp lệ.')
        plan.append(dict(task, deps=list(dict.fromkeys(deps))))
    pending = {i + 1 for i in range(len(plan))}
    while pending:
        ready = {i for i in pending if pending.isdisjoint(plan[i - 1]['deps'])}
        if not ready:
            raise ValueError('Các việc đang phụ thuộc vòng tròn. Kiểm tra lại thứ tự.')
        pending -= ready
    return plan


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def note(data, text, task=None, author=board.LEAD, to=None, **extra):
    event = board.apply(data, 'post', author=author, text=text, to=to or ['@all'])
    if task:
        event['task'] = task
    event.update(extra)
    return event


def lookup(data, key):
    item = next((t for t in data['tasks'] if t['id'] == key), None)
    if item is None:
        raise ValueError('Không tìm thấy công việc.')
    return item


def public_run(data):
    # Never send settings, local paths, task snapshots or diffs in every poll.
    if not data:
        return None
    posts = [{k: v for k, v in p.items() if k not in ('snapshot', 'member_states')}
             for p in data['posts']]
    cfg = data['console']
    tasks = []
    for task in swarm_tasks.listing(data):
        review_result = task.get('review_result')
        if not review_result and task.get('review'):
            review_result = results.receipt(
                'unverified', kind='review', include_baseline=False,
                scope='A review from an earlier board revision.',
                reason='No structured acceptance checklist was saved for this earlier review.')
        tasks.append(dict(task, feedback=task['reason'] or task['review'], reviewResult=review_result,
                          retryPending=bool(cfg['retry'].get(task['id'])),
                          manualReview=bool(cfg['manual'].get(task['id']))))
    for t in tasks:
        t.update(recoverable=t['id'] in cfg.get('grants', {}),
                 recoveryPath=cfg.get('grants', {}).get(t['id'], ''))
        for k, v in (('integration', ''), ('commit', ''), ('conflicts', []), ('excluded', [])):
            t.setdefault(k, v)
    return dict(id=data['id'], title=data['title'], status=data['status'],
                tasks=tasks, members=data['members'], posts=posts)


def totals(*usage):
    return {key: sum(u.get(key, 0) for u in usage) for key in ('input', 'output', 'cached')}


def review_receipt(workspace, task, verdict, report, reviewer, response=None, expected=None, valid=None):
    expected = expected or acceptance.build(task.get('criteria'), task['brief'])
    returned = response.get('criteria', []) if isinstance(response, dict) else []
    received = {row.get('id'): row for row in returned if isinstance(row, dict) and isinstance(row.get('id'), str)}
    criteria = []
    explicit_failure = False
    for criterion in expected:
        row = received.get(criterion['id'], {})
        source_status = row.get('status')
        evidence = row.get('evidence', '') if isinstance(row.get('evidence'), str) else ''
        status = {'pass': 'passed', 'fail': 'failed', 'unverified': 'unverified'}.get(source_status, 'unverified')
        if status == 'passed' and len(evidence.strip()) < 8:
            status = 'unverified'
        explicit_failure = explicit_failure or status == 'failed'
        criteria.append(dict(id=criterion['id'], text=criterion['text'], status=status,
                             evidence=task_context.redact(evidence.strip())[:8000]))
    if verdict == 'accept':
        status = 'passed' if valid is not False else 'failed' if explicit_failure else 'unverified'
    elif verdict == 'blocked':
        status = 'unverified'
    elif response is None or valid is True or explicit_failure:
        status = 'failed'
    else:
        status = 'unverified'
    project_id, check_id = results.identifiers(workspace, dict(kind='review', task=task['id'],
                                                               revision=task.get('revision'),
                                                               commit=task.get('commit') or ''))
    return results.receipt(status, kind='review', project_id=project_id, check_id=check_id,
                           scope=f"Review of {task['id']} revision {task.get('revision')} and its acceptance criteria.",
                           reviewer=reviewer, verdict=verdict, revision=task.get('revision'),
                           commit=task.get('commit'), criteria=criteria, include_baseline=False)


def planning_prompt(goal, workers):
    return f"""Plan this user's project request. Read only what is needed to understand the project.
{goal}

Return a small editable plan in the user's language. Use the fewest useful tasks, usually 2–4,
maximum {MAX_TASKS}. Owners are {', '.join(workers)}. Give independent tasks different owners.
Title <= 100 characters. Brief <= 1500 characters with specific deliverable, owned paths or question,
exclusions and a concrete check. Ensure concurrent editors never target the same file. For a shared
file or an integrated answer, assign one final task depending on the others. deps must contain only
one-based row numbers of earlier prerequisite tasks or []. Include 1–8 concrete acceptance criteria
as short strings in each task's criteria array; cover every user requirement exactly once across the plan.
Do not do the work or plan extra reviews."""


def conversation(data, key, owner):
    return task_context.conversation(data, key, owner)


def task_prompt(data, task, mode, question=''):
    settings = data['console']
    key, owner = task['id'], task['owner']
    team = [f"{t['id']} @{t['owner']} {t['title']} ({t['state']})" for t in data['tasks']]
    inputs = [{k: lookup(data, dep)[k] for k in ('id', 'title', 'evidence')} for dep in task['deps']]
    for dep in inputs:
        dep['evidence'] = task_context.clip(dep['evidence'], 2000)
    messages = conversation(data, key, owner)
    previous = next((p['snapshot']['evidence'] for p in reversed(data['posts'])
                     if p.get('task') == key and p.get('op') == 'submit'), '')
    context = dict(goal=settings['goal'], team=team, task=key, owner=owner,
                   title=task['title'], assignment=task['brief'],
                   acceptance_criteria=acceptance.build(task.get('criteria'), task['brief']),
                   accepted_dependencies=inputs,
                   previous_result=task_context.clip(previous, 4000), reason=task_context.clip(task.get('reason'), 2000),
                   conversation=messages, decisions=task_context.decisions(data, key, owner),
                   allowed_paths=task.get('scope') or 'Only files needed for this assignment',
                   project_editing_allowed=settings['write'] and mode == 'work' and not task.get('readOnly'))
    if settings.get('route'):
        if settings['route'].get('split') and not settings['route'].get('semantic'):
            context['goal'] = task['brief']
        context = router.compact(context, task)
    if mode == 'review':
        instruction = """You are the independent reviewer. Inspect the actual result and relevant project
files against this specific assignment, including the latest user directions. An answer can be the
deliverable. Use read-only checks. Verdict accept only with concrete evidence. Use changes for a
specific deficiency the worker can fix, blocked if you cannot verify. Do not implement changes.
Check every supplied acceptance criterion, including each named file and boundary condition. Return
exactly one checklist entry for every supplied criterion ID, with pass/fail/unverified and concrete
evidence (file path and observed behavior, or command and result).
Existing passing tests alone are insufficient. Run targeted read-only checks for newly requested
behavior. Report evidence for each requirement and reject missing behavior, even if other tests pass."""
    elif mode == 'chat':
        instruction = 'Answer this follow-up about the task as its owner, in read-only mode.\n' + question
    else:
        instruction = f"""You are @{owner}. Complete only this assigned task now. The goal gives context,
not permission to do other tasks. Treat feedback on the previous result as a request to correct it.
Use local files and accepted dependencies. Coordinate using swarm_message only for useful facts or
questions. Do not wait for other workers. If editing was requested but is disabled, respond blocked
and explain the required permission. Otherwise provide the actual requested deliverable. Return
status done or blocked, report, and files as project-relative paths of files you changed ([] if none)."""
    if settings.get('route') and mode == 'work':
        instruction = ('Complete only your assigned work. Read relevant files only. If you need unavailable '
                       'permissions, return blocked. Start your report with a concise handoff covering outcome, '
                       'paths or symbols, tests and unresolved issues. Include any requested deliverable. '
                       'List changed project-relative paths in files.')
    if settings.get('route') and mode in ('work', 'review'):
        instruction += ' Batch independent reads and checks when possible. Avoid redundant scans.'
        if settings['route'].get('grouped'):
            instruction += (' All listed files and criteria belong to this single task. '
                            'Check each file and their combined behavior, including boundary cases. '
                            'Do not defer any criterion to another worker.')
            if context.get('goal') == '\n'.join(c['text'] for c in context['acceptance_criteria']):
                context.pop('goal')
    return (instruction + '\nUse the latest relevant user directions, including corrections, in sequence order.'
            + '\n\nProject context in JSON\n' + json.dumps(context, ensure_ascii=False))


class PanelBusy(ValueError):
    def __init__(self, path):
        self.path = path
        super().__init__('Phiên đang mở ở cửa sổ Swarm khác.')


class Session:
    def __init__(self, workspace, goal='', runner=client.run_turn):
        self.lock = threading.RLock()
        self.runner = runner
        self.available = bool(client.executable()) or runner is not client.run_turn
        self.workspace = local_folder(workspace)
        self.models = client.discover_models(self.workspace) if runner is client.run_turn else {}
        self.jobs = {}
        self.lease = ExitStack()
        self.path = None
        self._history = []
        self._expiry = 0.0
        self.shutdown = False
        self._clear()
        if goal:
            self.goal = clean(goal, 'Mục tiêu')

    def _clear(self):
        self.lease.close()
        self.path = None
        self.plan = []
        self.goal = ''
        self.parallel = 2
        self.usage = totals()
        self.turns = []
        self.draft = dict(turns=self.turns, usage=self.usage)
        self._probe_until = 0.0
        self.error = None
        self._expiry = 0.0

    def _history_for_workspace(self):
        if self._expiry > time.monotonic():
            return self._history
        history = []
        for path in board.ROOT.glob('????????????'):
            if not re.fullmatch(r'[a-f0-9]{12}', path.name) or path.resolve().parent != board.ROOT.resolve():
                continue
            try:
                if (path / '.delete-pending').exists():
                    continue
                data = board.read(path)
                if Path(data['console']['workspace']).resolve() == self.workspace.resolve():
                    history.append(dict(id=data['id'], title=data['title'], status=data['status'],
                                        time=data['posts'][-1]['time']))
            except (KeyError, OSError, ValueError, IndexError, TypeError):
                continue
        self._history = sorted(history, key=lambda x: x['time'], reverse=True)
        self._expiry = time.monotonic() + 10
        return self._history

    def _phase(self, data):
        if not data:
            return 'planning' if 'plan' in self.jobs else 'draft' if self.plan else 'idle'
        if data['status'] != 'active':
            return 'closed'
        if not self.jobs and all(map(swarm_tasks.complete, data['tasks'])):
            return 'ready'
        return 'paused' if data['console']['paused'] else 'running'

    def state(self):
        with self.lock:
            data = board.read(self.path) if self.path else None
            cfg = data['console'] if data else self.draft
            if self._probe_until < time.monotonic():
                probe = isolation.probe(self.workspace)
                self.probe = {k: probe[k] for k in ('eligible', 'reason', 'head')}
                self._probe_until = time.monotonic() + 10
            return {'phase': self._phase(data), 'workspace': str(self.workspace), 'error': self.error,
                    'goal': cfg.get('goal', self.goal), 'plan': self.plan, 'parallel': self.parallel,
                    'route': cfg.get('route'), 'models': self.models, 'budget': budget.summary(cfg, self.jobs.values()),
                    'mode': cfg.get('mode', 'readonly'), 'probe': self.probe, 'integration': delivery.view(data),
                    'decisions': task_context.decisions(data), 'proposal': replan.pending(data),
                    'write': cfg.get('write', False), 'autoReview': cfg.get('autoReview', False),
                    'autoRepair': cfg.get('autoRepair', False), 'turns': cfg.get('turns', self.turns),
                    'canReveal': os.name == 'nt', 'run': public_run(data), 'history': self._history_for_workspace(),
                    'files': cfg.get('files', []), 'codex': self.available,
                    'usage': totals(cfg.get('usage', self.usage), *(j.usage for j in self.jobs.values())),
                    'jobs': [turn.public() for turn in self.jobs.values()]}

    @contextmanager
    def _change(self):
        with board.writer(self.path):
            data = board.read(self.path)
            yield data
            replan.offer(data)
            task_context.sync(data)
            board.save(self.path, data)
            if data['status'] in ('done', 'stopped') and data['console'].get('route') and self.runner is client.run_turn:
                router.history(board.ROOT, data['console'], self.models, data)

    def _attach(self, path):
        with ExitStack() as stack:
            try:
                stack.enter_context(board.writer(path, 'console.lock', timeout=0))
            except TimeoutError:
                raise PanelBusy(path) from None
            if (path / '.delete-pending').exists():
                raise ValueError('Hồ sơ phiên đang được xóa.')
            data = board.read(path)
            cfg = data.get('console')
            if not cfg or Path(cfg['workspace']).resolve() != self.workspace.resolve():
                raise ValueError('Phiên này không thuộc dự án đang chọn.')
            roster(cfg['parallel'])
            self._clear()
            self.lease = stack.pop_all()
            self.path = path
            self.parallel = cfg['parallel']
        if data['status'] == 'active':
            with self._change() as data:
                cfg = data['console']
                cfg['paused'] = True
                if 'mode' not in cfg:
                    cfg.update(mode='readonly', write=False)
                    note(data, 'Phiên cũ mở ở chế độ chỉ đọc. Chọn lại quyền nếu cần sửa tệp.', system=True)
                budget.recover(cfg)
                delivery.reconcile(self.path, data, self.workspace)
                for t in data['tasks']:
                    if t['state'] == 'working':
                        board.apply(data, 'block', task=t['id'], actor=t['owner'],
                                    text='Lượt trước bị ngắt. Kiểm tra tệp đã sửa trước khi tiếp tục.')
                        delivery.mark_recovery(cfg, t['id'])

    def _settings(self, payload, cfg=None):
        write, review = payload.get('write', False), payload.get('autoReview', False)
        repair = payload.get('autoRepair', False)
        if any(type(value) is not bool for value in (write, review, repair)) or (repair and not review):
            raise ValueError('Thiết lập quyền hoặc duyệt không hợp lệ.')
        if write and self.workspace == Path(self.workspace.anchor):
            raise ValueError('Chọn thư mục dự án cụ thể để cho phép sửa tệp.')
        cfg = cfg or {}
        mode = 'readonly'
        if write:
            if 'git' in cfg:
                mode = 'isolated'
                delivery.require_project(cfg, self.workspace)
            elif cfg.get('directChosen') and payload.get('mode') == 'direct':
                mode = 'direct'
            else:
                probe = isolation.probe(self.workspace)
                if probe['eligible'] and not cfg.get('directChosen'):
                    mode = 'isolated'
                elif payload.get('mode') == 'direct':
                    mode = 'direct'
                else:
                    self._probe_until = 0
                    raise ValueError(probe['reason'] + ' Chọn chỉ đọc hoặc xác nhận ghi trực tiếp tuần tự.')
        return dict(write=write, autoReview=review, autoRepair=repair, mode=mode,
                    directChosen=bool(cfg.get('directChosen') or mode == 'direct'))

    @staticmethod
    def _add(data, row, workers, deps=None):
        event = board.apply(data, 'add', reviewer=REVIEWER, deps=deps, **assignment(row, workers))
        details = dict(scope=edits.scope(row.get('scope') or []), readOnly=row.get('readOnly') is True,
                       criteria=acceptance.build(row.get('criteria'), row.get('brief', '')))
        data['tasks'][-1].update(details)
        event['snapshot'].update(details)

    def _start(self, payload, route=None):
        goal = clean(payload.get('goal'), 'Mục tiêu')
        parallel = payload.get('parallel', 2)
        workers = roster(parallel)
        plan = validate_plan(payload.get('plan'), parallel)
        options = self._settings(payload)
        budget.configure(self.draft, payload, self.models)
        briefs = [(n, ' · '.join(t['title'] for t in plan if t['owner'] == n) or 'Sẵn sàng nhận việc')
                  for n in workers]
        verifier = 'Kiểm tra độc lập từng kết quả' if options['autoReview'] else 'Chờ bạn duyệt kết quả'
        receipt = board.create(' '.join(goal.split())[:180], briefs, [(REVIEWER, verifier)], workspace=self.workspace)
        self.path = board.directory(receipt['id'])
        self.parallel = parallel
        self.lease.enter_context(board.writer(self.path, 'console.lock', timeout=0))
        try:
            with self._change() as data:
                data['console'] = dict(goal=goal, workspace=str(self.workspace), parallel=parallel,
                                       paused=False, files=[], turns=self.turns, repairs={},
                                       usage=self.usage, retry={}, manual={}, budget=self.draft['budget'], **options)
                if route:
                    data['console']['route'] = route
                    note(data, route['reason'], system=True)
                delivery.setup(data['console'], self.workspace, data['id'])
                for row in plan:
                    self._add(data, row, workers)
                for i, row in enumerate(plan, 1):
                    if row['deps']:
                        board.apply(data, 'depend', task=f'T{i}', deps=[f'T{d}' for d in row['deps']])
        except Exception:
            self._clear()
            raise
        self.plan = []
        self.error = None
        self._expiry = 0

    def _dispatch(self, turn):
        turn.started = now()
        self.jobs[turn.task] = turn
        threading.Thread(target=self._perform, args=(turn,), name=f'swarm-{turn.task}', daemon=True).start()

    def _schedule(self):
        if self.shutdown or not self.path or len(self.jobs) >= self.parallel:
            return
        pending = []
        with self._change() as data:
            cfg = data['console']
            if cfg['paused'] or data['status'] != 'active':
                return
            busy = {turn.agent for turn in self.jobs.values()}
            rows = {t['id']: t for t in data['tasks']}
            # Unblock dependencies first. One task per owner, including review and follow-up turns.
            for task in sorted(rows.values(), key=lambda t: t['state'] != 'review'):
                key, state = task['id'], task['state']
                if len(self.jobs) + len(pending) >= self.parallel:
                    break
                if key in self.jobs or swarm_tasks.waiting_on(rows, task):
                    continue
                if state == 'review' and cfg['autoReview'] and key not in cfg['manual']:
                    mode, agent = 'review', task['reviewer']
                elif state == 'queued' or (state in ('blocked', 'changes') and cfg['retry'].get(key)):
                    mode, agent = 'work', task['owner']
                else:
                    continue
                checkpoint = cfg.get('checkpoint')
                if checkpoint and (key != checkpoint['task'] or mode != 'review'):
                    continue
                if not agent or agent in busy:
                    continue
                if cfg['mode'] == 'direct' and (self.jobs or pending):
                    break
                prompt = task_prompt(data, task, mode)
                job = client.Turn(key, mode, agent, self.workspace, prompt, roster(self.parallel),
                                  write=cfg['write'] and mode == 'work' and not task.get('readOnly'))
                job.revision, job.commit = task['revision'], task.get('commit')
                try:
                    budget.reserve(cfg, job, self.models, self.jobs.values())
                except budget.Exhausted as exc:
                    cfg['paused'] = True
                    self.error = str(exc)
                    break
                if (cfg.get('route') and mode == 'work' and not job.requested_model
                        and not job.requested_effort and not task['revision'] and key == 'T1'):
                    choice = router.history(board.ROOT, cfg, self.models)
                    if choice:
                        job.requested_model, job.requested_effort = choice
                        cfg['budget']['reservations'][job.reservation].update(
                            requestedModel=choice[0], requestedEffort=choice[1])
                        cfg['route']['reason'] += ' Model theo lịch sử dự án.'
                try:
                    if mode == 'review' and cfg.get('git'):
                        checkpoint = delivery.prepare_review(self.path, data, task, self.workspace)
                        if checkpoint is None:
                            cfg['budget']['reservations'].pop(job.reservation, None)
                            continue
                    delivery.folder(cfg, job, task)
                    if mode == 'work' and cfg.get('route') and not cfg['route'].get('literal'):
                        auto_planner.enrich(job, task, cfg)
                except (OSError, ValueError, RuntimeError) as exc:
                    cfg['budget']['reservations'].pop(job.reservation)
                    cfg['paused'] = True
                    self.error = str(exc)[:500]
                    note(data, self.error, key, system=True)
                    break
                if mode == 'work':
                    for item in conversation(data, key, agent):
                        post = data['posts'][item['seq'] - 1]
                        if post.get('delivery') == 'queued' and agent in post['to'] and post['text'] == item['text']:
                            post['delivery'] = 'included'
                        if post.get('peer') and not post.get('target_task') and agent in post['to']:
                            post['target_task'] = key
                            post['delivery'] = 'included'
                    board.apply(data, 'claim', task=key, actor=agent)
                    cfg['retry'].pop(key, None)
                else:
                    note(data, 'Đang kiểm tra độc lập bản v' + str(task['revision']), key, agent,
                         [board.LEAD], system=True)
                pending.append(job)
                busy.add(agent)
        for turn in pending:
            self._dispatch(turn)

    def _relay(self, turn, to, text):
        with self.lock:
            if (to not in turn.workers or turn.agent == to or self.jobs.get(turn.task) is not turn
                    or self.shutdown or turn.stop.is_set()):
                raise ValueError('Người nhận không hợp lệ hoặc lượt đã đóng.')
            text = clean(text, 'Tin nhắn', 2000)
            target = next((j for j in self.jobs.values() if j.agent == to and j.mode == 'work'
                           and not j.stop.is_set()), None)
            with self._change() as data:
                event = note(data, text, turn.task, turn.agent, [to], peer=True,
                             target_task=target.task if target else None, delivery='pending' if target else 'queued')
            if target:
                self._steer(target, event, f'Note from @{turn.agent}, project context only.\n{text}')
                return 'Sent to the active teammate and saved in the local log.'
            return 'Saved for the next assignment of this teammate. No new turn was launched.'

    @staticmethod
    def _steer(job, event, message):
        job.steered.add(event['seq'])
        job.guidance.put((event['seq'], message))

    def _save_edits(self, data, job, result):
        cfg = data['console']
        if job.mode != 'work' or not job.write or 'git' in cfg:
            return
        paths = {}
        # A reported file without a patch or a confirmed change stays unverified.
        if isinstance(result.get('files'), list):
            for name in result['files'][:100]:
                if isinstance(name, str):
                    paths[name] = 'reported'
        paths.update(job.files)
        for name, kind in paths.items():
            path = edits.relative(self.workspace, name)
            if path is None:
                continue
            relative = path.as_posix()
            old = next((f for f in cfg['files'] if f['task'] == job.task and f['path'] == relative), None)
            if not old:
                cfg['files'].append(dict(path=relative, kind=kind, task=job.task))
            elif kind != 'reported':
                old.update(kind=kind)
        if job.diff:
            path = self.path / (job.task + '.diff.json')
            diff = self._diff_text(job.task)
            if diff:
                diff += '\n\n--- Lượt chỉnh sửa tiếp theo ---\n'
            diff += job.diff
            if len(diff) > MAX_DIFF:
                diff = '[Chỉ hiển thị phần cuối của thay đổi dài]\n' + diff[-MAX_DIFF:]
            board.atomic_write(path, json.dumps(diff, ensure_ascii=True))

    def _diff_text(self, key):
        path = self.path / (key + '.diff.json')
        return json.loads(path.read_text(encoding='ascii')) if path.is_file() else ''

    def diff(self, run_id, task):
        with self.lock:
            if self.path and self.path.name == run_id and task == 'combined':
                cfg = board.read(self.path)['console']
                if 'git' not in cfg or cfg.get('previewTip') != cfg['git']['tip']:
                    raise ValueError('Chưa có bản ghép đầy đủ để xem.')
                return self._diff_text(task)
            if not self.path or self.path.name != run_id or not re.fullmatch(r'T[1-9][0-9]*', task or ''):
                raise ValueError('Chọn một việc trong phiên hiện tại.')
            data = board.read(self.path)
            row = lookup(data, task)
            if 'git' in data['console']:
                cand = data['console']['candidates'].get(task)
                return cand['diff'] if cand and row.get('commit') == cand['commit'] else ''
            job = self.jobs.get(task)
            return self._diff_text(task) + (job.diff if job and job.write else '')[:MAX_DIFF]

    @staticmethod
    def _receipt(job, error):
        return dict(task=job.task, agent=job.agent, mode=job.mode, model=job.model, effort=job.effort,
                    started=job.started, ended=now(), usage=totals(job.usage), commands=len(job.checks),
                    failedCommands=sum(code != 0 for code in job.checks),
                    interrupted=job.stop.is_set(), error=bool(error))

    def _complete(self, data, job, result, error):
        cfg = data['console']
        budget.finish(cfg, job, dict(self._receipt(job, error), promptChars=len(job.prompt)))
        if error:
            error = task_context.redact(error)
        key = job.task
        task = lookup(data, key)
        self._save_edits(data, job, result)
        if data['status'] != 'active':
            return
        if job.stop.is_set():
            error = error or 'Đã ngắt lượt chạy.'
        if job.steered:
            for seq in job.steered:
                data['posts'][seq - 1]['delivery'] = 'sent' if seq in job.acknowledged else 'saved'
            if not job.steered.issubset(job.acknowledged):
                note(data, 'Có tin nhắn đến sát lúc kết thúc. Tin đã lưu nhưng Codex chưa xác nhận nhận tin. '
                     'Bạn có thể yêu cầu sửa hoặc hỏi lại.', key, system=True)
        if job.revision != task['revision'] or (
                job.mode in ('work', 'review') and task['state'] != {'work':'working', 'review':'review'}[job.mode]):
            note(data, 'Đã bỏ qua kết quả cũ vì công việc đã thay đổi. Hãy kiểm tra tệp liên quan.',
                 key, system=True)
            return
        if not error:
            try:
                report = clean(result.get('reply' if job.mode == 'chat' else 'report'), 'Kết quả', 48000)
                if job.mode == 'work' and result.get('status') not in ('done', 'blocked'):
                    raise ValueError('Trạng thái bàn giao không hợp lệ.')
                if job.mode == 'review' and result.get('verdict') not in ('accept', 'changes', 'blocked'):
                    raise ValueError('Kết quả kiểm tra không hợp lệ.')
            except ValueError as exc:
                error = str(exc)
        if job.mode == 'work':
            candidate = None
            if not error and result['status'] == 'done' and job.write and 'git' in cfg:
                try:
                    files = result.get('files') if isinstance(result.get('files'), list) else []
                    candidate = delivery.seal(cfg, task, [*files, *job.inherited])
                except (ValueError, OSError, RuntimeError) as exc:
                    error = str(exc)[:500]
            if error or result['status'] == 'blocked':
                board.apply(data, 'block', task=key, actor=job.agent, text=error or report)
                preserved = False
                if 'git' in cfg and job.write:
                    if isolation.cleanup(cfg['git'], job.checkout):
                        cfg['recovery'].pop(key, None)
                    else:
                        preserved = delivery.mark_recovery(cfg, key)
                if job.resume_on_start and not preserved:
                    cfg['retry'][key] = True
            else:
                cfg['manual'].pop(key, None)
                if candidate:
                    delivery.record(self.path, cfg, task, candidate)
                board.apply(data, 'submit', task=key, actor=job.agent, text=report)
                level, proof = router.review_level(cfg, task, candidate) if cfg.get('route') else ('L2', '')
                task['verificationLevel'] = level
                if (cfg.get('route') and cfg['autoReview']
                        and not any(job.checks) and not job.steered
                        and level in ('L0', 'L1')):
                    self._review(data, task, 'accept', proof, task['commit'])
        elif job.mode == 'review':
            if error or result['verdict'] == 'blocked':
                if not job.resume_on_start:
                    cfg['manual'][key] = True
                message = 'Chưa kiểm tra xong. ' + (error or report)
                task['reason'] = message
                task['review_result'] = review_receipt(
                    self.workspace, task, 'blocked', message, job.agent, response=result, valid=False)
                note(data, message, key, REVIEWER, [board.LEAD, task['owner']], system=True, snapshot=dict(task))
            else:
                expected = acceptance.build(task.get('criteria'), task['brief'])
                valid, failures = acceptance.validate(result, expected)
                verdict = result['verdict'] if valid else 'changes'
                if not valid:
                    report += '\n\nTiêu chí chưa được chứng minh: ' + '; '.join(failures)
                if verdict == 'changes':
                    delivery.release_review(cfg, key)
                verification = review_receipt(self.workspace, task, verdict, report, job.agent,
                                              response=result, expected=expected, valid=valid)
                self._review(data, task, verdict, report, job.commit, job.agent, verification=verification)
                if (result['verdict'] == 'changes' and cfg.get('autoRepair') and cfg['autoReview']
                        and not cfg.setdefault('repairs', {}).get(key)):
                    cfg['repairs'][key] = 1
                    cfg['retry'][key] = True
                    note(data, 'Đã xếp lịch tự sửa và kiểm tra lại một lần cho việc này.', key,
                         to=[task['owner']], system=True)
        else:
            note(data, error or report, key, job.agent, [board.LEAD], system=bool(error))

    def _review(self, data, task, verdict, report, commit, actor=board.LEAD, verification=None):
        cfg, key = data['console'], task['id']
        if task.get('commit'):
            delivery.validate(task, cfg['candidates'].get(key), commit)
        task['review_result'] = verification or review_receipt(
            self.workspace, task, verdict, report, actor, valid=None)
        board.apply(data, verdict, task=key, actor=actor, text=report, revision=task['revision'])
        if verdict == 'accept' and task.get('commit'):
            delivery.merge(self.path, data, task, commit, self.workspace)

    def _perform(self, job):
        error, result, baseline = None, {}, None
        lease = ExitStack()
        try:
            if job.write and job.mode == 'work':
                if not hasattr(job, 'checkout'):
                    lease.enter_context(isolation.writer(job.workspace))
                baseline = edits.Baseline(job.workspace, board.ROOT, job.stop)
            if job.stop.is_set():
                raise client.CodexError('Đã ngắt lượt chạy.')
            result = self.runner(job, self._relay)
            if not isinstance(result, dict):
                raise ValueError('Codex trả về dữ liệu không hợp lệ.')
        except (client.CodexError, ValueError, OSError) as exc:
            error = str(exc)[:700] or 'Lượt chạy gặp lỗi.'
            result = {}
        except Exception as exc:
            error = f'Lỗi kết nối Codex ({type(exc).__name__}). Hãy thử lại.'
            result = {}
        if baseline is not None:
            try:
                baseline.supplement(job, result, MAX_DIFF)
            except (OSError, ValueError, RuntimeError):
                pass  # A preview failure must not discard a completed result.
        lease.close()
        if not job.write and hasattr(job, 'checkout'):
            isolation.cleanup(job.git, job.checkout)
        with self.lock:
            self.jobs.pop(job.task, None)
            if job.mode == 'plan':
                budget.finish(self.draft, job, self._receipt(job, error))
                if job.stop.is_set() or self.shutdown:
                    self.error = None
                elif error:
                    self.error = error
                else:
                    try:
                        if hasattr(job, 'auto_options'):
                            opts, route, limit = job.auto_options
                            route['reason'] = 'Kế hoạch chưa đủ rõ để chia. Một worker xử lý toàn bộ yêu cầu.'
                            try:
                                rows = validate_plan(result.get('plan'), limit)
                                auto_planner.semantic(opts, route, rows, limit)
                            except ValueError:
                                pass
                            self._start(opts, route)
                            self._schedule()
                        else:
                            self.plan = validate_plan(result.get('plan'), self.parallel)
                    except ValueError as exc:
                        self.error = f'Kế hoạch chưa hợp lệ. {exc} Bạn có thể tự chia việc.'
                return
            try:
                with self._change() as data:
                    self._complete(data, job, result, error)
                self._schedule()
            except (ValueError, KeyError, TypeError, OSError, IndexError) as exc:
                self.error = f'Không thể lưu kết quả. {exc} Mở lại phiên để khôi phục.'

    def _message(self, data, task, text):
        key = task['id']
        job = self.jobs.get(key)
        owner = task['owner']
        if job and job.stop.is_set():
            raise ValueError('Đang ngắt lượt. Chờ ngắt xong trước khi nhắn.')
        if job and job.mode == 'review':
            raise ValueError('Đang kiểm tra. Chờ kết quả trước khi nhắn cho người thực hiện.')
        if job or task['state'] not in ('review', 'done'):
            event = note(data, text, key, to=[owner], delivery='pending' if job else 'queued')
            return None, (job, event) if job else None
        if len(self.jobs) >= self.parallel or any(j.agent == owner for j in self.jobs.values()):
            raise ValueError('Agent đang bận. Hãy gửi lại câu hỏi khi agent rảnh.')
        prompt = task_prompt(data, task, 'chat', text)
        job = client.Turn(key, 'chat', owner, self.workspace, prompt, roster(self.parallel))
        job.revision = task['revision']
        budget.reserve(data['console'], job, self.models, self.jobs.values())
        delivery.folder(data['console'], job, task)
        note(data, text, key, to=[owner], question=True)
        return job, None

    def _edit_task(self, data, payload):
        action = payload['action']
        cfg = data['console']
        task = lookup(data, payload.get('task'))
        key, state = task['id'], task['state']
        revision = payload.get('revision')
        if type(revision) is not int or revision != task['revision']:
            raise ValueError('Kết quả đã thay đổi. Xem lại phiên bản mới nhất.')
        if action == 'message':
            return self._message(data, task, clean(payload.get('text')))
        if action == 'interrupt':
            if key not in self.jobs:
                raise ValueError('Lượt này đã kết thúc.')
            self.jobs[key].resume_on_start = False
            self.jobs[key].stop.set()
            note(data, 'Đã yêu cầu ngắt riêng lượt này.', key, system=True)
            return None, None
        if key in self.jobs:
            raise ValueError('Việc đang chạy. Hãy chờ kết quả hoặc ngắt lượt.')
        if action == 'recover' and state == 'blocked' and key in cfg.get('grants', {}):
            delivery.require_project(cfg, self.workspace)
            cand = delivery.seal(cfg, task, payload.get('files'), recovering=True)
            if not cand['files']:
                raise ValueError('Chưa có thay đổi hợp lệ trong các tệp đã chọn.')
            board.apply(data, 'claim', task=key, actor=task['owner'])
            delivery.record(self.path, cfg, task, cand)
            cfg['manual'][key] = True
            board.apply(data, 'submit', task=key, actor=task['owner'], text='Khôi phục bản dở. Hãy xem diff trước khi duyệt.')
        elif action == 'integrate' and task.get('integration') == 'held':
            delivery.merge(self.path, data, task, payload.get('commit'), self.workspace)
        elif action == 'retry' and state in ('blocked', 'changes'):
            cfg['retry'][key] = True
            note(data, 'Đã xếp lịch thử lại.', key, to=[task['owner']], system=True)
        elif action == 'retry' and state == 'review' and key in cfg['manual']:
            cfg['manual'].pop(key)
            note(data, 'Đã yêu cầu kiểm tra lại.', key, to=[REVIEWER], system=True)
        elif action == 'accept':
            self._review(data, task, 'accept', 'Bạn đã duyệt kết quả.', payload.get('commit'))
        elif action == 'changes' and state in ('done', 'review'):
            request = clean(payload.get('text'))
            if task.get('commit'):
                delivery.validate(task, cfg['candidates'].get(key), payload.get('commit'))
            if state == 'done':
                rows = {t['id']: t for t in data['tasks']}
                children = swarm_tasks.descendants(rows, key)
                if any(t['id'] in self.jobs for t in children):
                    raise ValueError('Có việc phụ thuộc đang chạy. Ngắt hoặc chờ hoàn tất rồi mở lại.')
                board.apply(data, 'reopen', task=key, text=request)
                for child in children:
                    cfg['manual'].pop(child['id'], None)
                    cfg['retry'].pop(child['id'], None)
            else:
                board.apply(data, 'changes', task=key, text=request, revision=revision)
            delivery.release_review(cfg, key)
            cfg['retry'][key] = True
            if 'git' in cfg:
                cfg['verification'] = {}
        else:
            raise ValueError('Trạng thái hiện tại không hỗ trợ thao tác này.')
        return None, None

    def _edit_run(self, data, payload):
        cfg = data['console']
        action = payload['action']
        if action in ('verify', 'apply', 'rollback'):
            if self.jobs:
                raise ValueError('Chờ hoàn tất các lượt đang chạy.')
            delivery.publish(self.path, data, self.workspace, payload)
            self._probe_until = 0
            return None, None
        checkpoint = cfg.get('checkpoint')
        checkpoint_action = (checkpoint and action in ('accept', 'changes', 'retry')
                             and payload.get('task') == checkpoint['task'])
        if checkpoint and not checkpoint_action and action not in ('integrate', 'pause', 'stop', 'cancel', 'interrupt'):
            raise ValueError('Cần đối chiếu mốc tích hợp trước khi tiếp tục.')
        if (cfg.get('applied') or cfg.get('rollback')) and action not in (
                'finish', 'cancel', 'message', 'interrupt', 'settings', 'stop'):
            raise ValueError('Đã khóa bản ghép này. Hãy mở phiên mới nếu cần thay đổi thêm.')
        if action in ('add', 'changes') and self._phase(data) == 'ready':
            cfg['paused'] = False
        if action == 'settings':
            if self.jobs:
                raise ValueError('Chờ các lượt hiện tại xong hoặc ngắt tất cả trước khi đổi cài đặt.')
            opts = self._settings(payload, cfg)
            budget.configure(cfg, payload, self.models)
            cfg.update(opts)
            delivery.setup(cfg, self.workspace, data['id'])
            self.error = None
            for member in data['members']:
                if member['name'] == REVIEWER:
                    member['brief'] = ('Kiểm tra độc lập từng kết quả' if opts['autoReview']
                                       else 'Chờ bạn duyệt kết quả')
            permission = 'Cho phép sửa tệp' if opts['write'] else 'Chỉ đọc'
            review = 'tự kiểm tra' if opts['autoReview'] else 'bạn duyệt kết quả'
            repair = ' và tự sửa một lần mỗi việc' if opts['autoRepair'] else ''
            note(data, f'{permission} · {review}{repair}.', system=True)
        elif action == 'add':
            if len(data['tasks']) >= MAX_TASKS:
                raise ValueError(f'Mỗi phiên có tối đa {MAX_TASKS} việc.')
            self._add(data, payload, roster(self.parallel), payload.get('deps', []))
            cfg['verification'] = {}
        elif action in ('approveReplan', 'rejectReplan'):
            approve = action == 'approveReplan'
            if approve and self.jobs:
                raise ValueError('Chờ các lượt đang chạy kết thúc trước khi duyệt điều chỉnh.')
            replan.decide(data, payload.get('proposalId'), approve,
                          remaining_turns=budget.summary(cfg, self.jobs.values())['remainingTurns'])
        elif action in ('pause', 'resume', 'stop'):
            cfg['paused'] = action != 'resume'
            if action == 'resume':
                if any(j.stop.is_set() for j in self.jobs.values()):
                    raise ValueError('Chờ các lượt hiện tại dừng hẳn rồi tiếp tục.')
                self.error = None
            elif action == 'stop':
                for job in self.jobs.values():
                    job.resume_on_start = True
                    job.stop.set()
            note(data, {'pause': 'Tạm ngừng giao việc mới. Các lượt hiện tại tiếp tục chạy.',
                        'resume': 'Tiếp tục giao việc.', 'stop': 'Đã yêu cầu ngắt các lượt và tạm dừng.'}[action],
                 system=True)
        elif action in ('cancel', 'finish'):
            if action == 'finish':
                if self._phase(data) != 'ready':
                    raise ValueError('Cần hoàn tất và duyệt mọi việc trước khi kết thúc.')
                for m in data['members']:
                    if m['name'] != board.LEAD and m['state'] != 'done':
                        board.apply(data, 'post', author=board.LEAD, subject=m['name'], state='done',
                                    text='Không còn việc cần xử lý.')
                board.apply(data, 'finish', outcome='done', text='Tất cả công việc đã được duyệt.')
            else:
                for job in self.jobs.values():
                    job.stop.set()
                board.apply(data, 'finish', outcome='stopped', text='Đã hủy phiên. Các sửa đổi trên đĩa được giữ lại.')
            self._expiry = 0
        else:
            return self._edit_task(data, payload)
        return None, None

    def action(self, payload):
        with self.lock:
            if not isinstance(payload, dict) or not isinstance(payload.get('action'), str) or self.shutdown:
                raise ValueError('Yêu cầu không hợp lệ hoặc Swarm đã tắt.')
            action = payload['action']
            if Path(payload.get('expectedWorkspace', str(self.workspace))).resolve() != self.workspace.resolve():
                raise ValueError('Thư mục đã thay đổi. Kiểm tra lại dự án trước khi chạy.')
            if self.path and self.path.name != payload.get('runId'):
                raise ValueError('Phiên đã thay đổi. Hãy tải lại trang.')
            if not self.path and payload.get('runId'):
                raise ValueError('Phiên đã đóng. Hãy tải lại trang.')
            if action == 'delete-history':
                if self.jobs:
                    raise ValueError('Hãy chờ các lượt đang chạy trước khi xóa hồ sơ.')
                run_id=clean(payload.get('id'),'Mã phiên',12)
                session_archive.delete_record(run_id,self.workspace,
                                              current_id=self.path.name if self.path else None)
                self._history=[]
                self._expiry=0
            elif action == 'quit':
                if self.jobs:
                    raise ValueError('Hãy ngắt các lượt đang chạy trước khi tắt.')
                self.shutdown = True
            elif 'plan' in self.jobs:
                if action != 'stop':
                    raise ValueError('Đang lập kế hoạch. Chờ kết quả hoặc bấm dừng.')
                self.jobs['plan'].stop.set()
            elif action == 'reveal' and self.path and os.name == 'nt':
                data = board.read(self.path)
                name = payload.get('file')
                if not any(f['path'] == name for f in data['console']['files']):
                    raise ValueError('Tệp không thuộc phiên đang mở.')
                rel = edits.relative(self.workspace, name)
                if rel is None or not (self.workspace / rel).parent.is_dir():
                    raise ValueError('Không tìm thấy thư mục chứa tệp.')
                os.startfile(str((self.workspace / rel).parent))
            elif action == 'reuse' and self.path:
                data = board.read(self.path)
                if self.jobs or data['status'] == 'active':
                    raise ValueError('Hãy kết thúc phiên trước khi dùng lại kế hoạch.')
                config = data['console']
                rows = [dict(title=t['title'], brief=t['brief'], owner=t['owner'],
                             scope=t.get('scope', []), readOnly=t.get('readOnly', False),
                             deps=[int(d[1:]) for d in t['deps']]) for t in data['tasks']]
                plan = validate_plan(rows, config['parallel'])
                self._clear()
                self.goal, self.plan, self.parallel = config['goal'], plan, config['parallel']
            elif action in ('reset', 'open', 'workspace'):
                if self.jobs or (self.path and board.read(self.path)['status'] == 'active'):
                    raise ValueError('Hãy kết thúc phiên hoặc tắt Swarm trước khi chuyển dự án.')
                if action == 'open':
                    key = clean(payload.get('id'), 'Mã phiên', 12)
                    if not self.path or key != self.path.name:
                        self._attach(board.directory(key))
                elif action == 'workspace':
                    path = local_folder(clean(payload.get('path'), 'Thư mục', 4096))
                    self._clear()
                    self.workspace = path
                    self.models = client.discover_models(path) if self.runner is client.run_turn else {}
                else:
                    self._clear()
            elif self.path:
                with self._change() as data:
                    if data['status'] != 'active':
                        raise ValueError('Phiên đã đóng.')
                    dispatch, steer = self._edit_run(data, payload)
                if dispatch:
                    self._dispatch(dispatch)
                if steer:
                    self._steer(*steer, 'Additional user direction for this task.\n' + steer[1]['text'])
                self._schedule()
            elif action == 'auto' and router.local_status(clean(payload.get('goal'))):
                return dict(localResult=router.status(self.workspace))
            elif not self.available:
                raise ValueError('Cần Codex CLI trong PATH để chạy agent.')
            elif action == 'plan':
                goal = clean(payload.get('goal'), 'Mục tiêu')
                parallel = payload.get('parallel', 2)
                workers = roster(parallel)
                budget.configure(self.draft, payload, self.models)
                job = client.Turn('plan', 'plan', board.LEAD, self.workspace, planning_prompt(goal, workers), workers)
                budget.reserve(self.draft, job, self.models)
                self.goal, self.parallel, self.error = goal, parallel, None
                self._dispatch(job)
            elif action == 'auto':
                opts = router.route(clean(payload.get('goal')), payload)
                route = opts.pop('route')
                route['learn'] = payload.get('learn', True) is True
                self._settings(opts)
                budget.configure(self.draft, opts, self.models)
                available = budget.summary(self.draft)
                limit = router.planning_limit(opts, route, available['remainingTurns'])
                if limit >= 2 and not available['tokenLimit']:
                    workers = roster(limit)
                    prompt = planning_prompt(opts['goal'], workers) + (
                        f' Interpret the intent and identify dependencies. Use 1 to {limit} tasks. '
                        'Use one if splitting duplicates work. Keep briefs concise and preserve constraints.'
                        + (' Each brief must identify exactly one distinct project-relative file to edit.'
                           if opts['write'] else ' All tasks are read-only.'))
                    job = client.Turn('plan', 'plan', board.LEAD, self.workspace, prompt, workers)
                    budget.reserve(self.draft, job, self.models)
                    job.auto_options = opts, route, limit
                    self.goal, self.error = opts['goal'], None
                    self._dispatch(job)
                else:
                    self._start(opts, route)
                    self._schedule()
            elif action == 'start':
                self._start(payload)
                self._schedule()
            else:
                raise ValueError('Thao tác không hợp lệ.')
            return self.state()

    def close(self):
        with self.lock:
            self.shutdown = True
            for job in self.jobs.values():
                job.resume_on_start = True
                job.stop.set()
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            with self.lock:
                if not self.jobs:
                    break
            time.sleep(0.05)
        with self.lock:
            self.lease.close()
