"""Deterministic Session tests using real temporary Git repositories, no CLI calls."""
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import isolation, session
from fixtures.review import response as review_response
from fixtures.project_factory import NOTE, NOTE_BYTES, PRICING, RECEIPT, git, project


FIRST = PRICING.replace('(units or 1)', 'units')
SECOND = PRICING.replace('(units or 1)', 'max(1, units)')
LABEL = RECEIPT.replace('VND', 'đ')


class Writers:
    """At the first read both jobs are active. T1 writes, then T2 reads and writes."""
    def __init__(self, dependent, collision, project_root):
        self.project_root = project_root
        self.dependent = dependent
        self.collision = collision
        self.ready = threading.Barrier(2, timeout=15)
        self.written = threading.Event()
        self.finished = threading.Event()
        self.workspaces = {}
        self.seen = {}
        self.reviewed = {}
        self.review_trees = {}
        self.heads = {}

    def __call__(self, job, relay):
        self.heads[job.task, job.mode] = git(job.workspace, 'rev-parse', 'HEAD')
        if job.task == 'T3':
            raise ValueError('Conflicted prerequisites should prevent T3 from running')
        filename = 'pricing.py' if job.task == 'T1' or self.collision else 'receipt.py'
        output = job.workspace / filename
        if job.mode == 'review':
            self.reviewed[job.task] = output.read_text(encoding='utf-8')
            self.review_trees[job.task] = {
                name: (job.workspace / name).read_text(encoding='utf-8')
                for name in ('pricing.py', 'receipt.py')
            }
            return review_response(job, report='Kiểm tra bản đã nộp.')
        self.workspaces[job.task] = job.workspace
        source = job.workspace / 'pricing.py'
        if not self.dependent:
            self.ready.wait()
        if job.task == 'T1':
            # Simulate a user creating an untracked note after the clean start.
            (self.project_root / NOTE).write_bytes(NOTE_BYTES)
            source.write_bytes(FIRST.encode())
            self.written.set()
            if not self.dependent and not self.finished.wait(15):
                raise ValueError('T2 did not write')
            self.seen['T1'] = source.read_text(encoding='utf-8')
        else:
            if not self.written.wait(15):
                raise ValueError('T1 did not write')
            self.seen['T2'] = source.read_text(encoding='utf-8')
            output.write_bytes((SECOND if self.collision else LABEL).encode())
            self.finished.set()
        return dict(status='done', report='Đã ghi ' + filename, files=[filename])


class SessionProjects(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='sw-s-')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        local = patch.object(session.board, 'ROOT', self.root / 'boards')
        local.start()
        self.addCleanup(local.stop)
        trees = patch.object(isolation, 'WORKTREES', self.root / 'worktrees')
        trees.start()
        self.addCleanup(trees.stop)
        self.path = project(self.root)
        self.head = git(self.path, 'rev-parse', 'HEAD')

    def test_reproducible_project(self):
        other = project(self.root / 'other', untracked=True)
        self.assertEqual(self.head, git(other, 'rev-parse', 'HEAD'))
        self.assertEqual(git(other, 'ls-files', '--others', '--exclude-standard', '-z'), NOTE + '\0')
        self.assertEqual(git(self.path, 'status', '--porcelain'), '')

    def run_team(self, *, dependent=False, collision=False):
        runner = Writers(dependent, collision, self.path)
        ctrl = session.Session(self.path, runner=runner)
        self.addCleanup(ctrl.close)
        self.ctrl = ctrl
        plan = [dict(owner='agent-1', title='Giá', brief='Sửa pricing.py'),
                dict(owner='agent-2', title='Điều chỉnh', deps=[1] if dependent else [],
                     brief='Sửa pricing.py' if collision else 'Sửa receipt.py')]
        if collision:
            plan.append(dict(owner='agent-1', title='Kiểm tra', brief='Đọc hai bản đã ghép', deps=[1, 2]))
        state = ctrl.action(dict(action='start', goal='Kiểm tra đơn hàng', parallel=2,
                                 plan=plan, write=True, mode='isolated', autoReview=True))
        deadline = time.monotonic() + 45
        while state['jobs'] and time.monotonic() < deadline:
            time.sleep(.02)
            state = ctrl.state()
        self.assertFalse(state['jobs'])
        self.assertFalse(state['error'])
        self.assertEqual((self.path / NOTE).read_bytes(), NOTE_BYTES)
        self.assertEqual(git(self.path, 'rev-parse', 'HEAD'), self.head)
        self.assertEqual([row['id'] for row in state['history']], [state['run']['id']])
        expected_turns = [('T1', 'work'), ('T2', 'work')]
        expected_turns.extend((task, 'review') for task in runner.reviewed)
        self.assertCountEqual([(t['task'], t['mode']) for t in state['turns']], expected_turns)
        ops = [(post.get('task'), post.get('op')) for post in state['run']['posts']]
        first, second = state['run']['tasks'][:2]
        self.assertEqual(runner.heads['T1', 'work'], self.head)
        self.assertTrue(first.get('commit') and second.get('commit'), 'Missing candidate commits')
        self.assertEqual(runner.heads['T2', 'work'], first['commit'] if dependent else self.head)
        if dependent:
            self.assertLess(ops.index(('T1', 'accept')), ops.index(('T2', 'claim')))
        else:
            self.assertLess(ops.index(('T2', 'claim')), ops.index(('T1', 'submit')))
        self.assertFalse(any(t['error'] for t in state['turns']))
        self.assertEqual(len({self.path, *runner.workspaces.values()}), 3)
        self.assertEqual((self.path / 'pricing.py').read_text(encoding='utf-8'), PRICING)
        self.assertEqual((self.path / 'receipt.py').read_text(encoding='utf-8'), RECEIPT)
        self.assertEqual(runner.seen['T1'], FIRST)
        if not dependent:
            self.assertEqual(runner.seen['T2'], PRICING)
        if not collision:
            self.assertTrue(any(tree['pricing.py'] == FIRST and tree['receipt.py'] == LABEL
                                for tree in runner.review_trees.values()))
        return runner, state

    def test_same_line(self):
        runner, state = self.run_team(collision=True)
        self.assertEqual(len(runner.reviewed), 1)
        tasks = state['run']['tasks'][:2]
        waiting = state['run']['tasks'][2]
        self.assertEqual(waiting['state'], 'queued')
        self.assertEqual(waiting['waiting_on'], [t['id'] for t in tasks if t['integration'] == 'conflict'])
        self.assertCountEqual([t['integration'] for t in tasks], ['conflict', 'integrated'])
        accepted = next(t for t in tasks if t['integration'] == 'integrated')
        self.assertIn(accepted['id'], runner.reviewed)
        for task in tasks:
            if task['integration'] == 'conflict':
                self.assertIn('pricing.py', task['conflicts'])
            code = git(self.path, 'show', task['commit'] + ':pricing.py')
            expected = {'T1': FIRST, 'T2': SECOND}[task['id']]
            self.assertEqual(code, expected.rstrip())
        self.assertFalse(state['integration']['applied'])

    def test_reviewer_cannot_accept_without_checklist_evidence(self):
        def runner(job, relay):
            if job.mode == 'work':
                (job.workspace / 'pricing.py').write_text(FIRST, encoding='utf-8')
                return dict(status='done', report='Updated pricing.', files=['pricing.py'])
            return dict(verdict='accept', report='Looks good.', criteria=[
                dict(id='C1', status='pass', evidence='')])

        ctrl = session.Session(self.path, runner=runner)
        self.addCleanup(ctrl.close)
        state = ctrl.action(dict(action='start', goal='Update subtotal', parallel=1,
                                 plan=[dict(owner='agent-1', title='Pricing', brief='Update pricing.py',
                                            scope=['pricing.py'], criteria=['Preserve subtotal behavior'])],
                                 write=True, mode='isolated', autoReview=True))
        deadline = time.monotonic() + 15
        while state['jobs'] and time.monotonic() < deadline:
            time.sleep(.02)
            state = ctrl.state()
        self.assertFalse(state['jobs'])
        task = state['run']['tasks'][0]
        self.assertEqual(task['state'], 'changes')
        self.assertEqual(task['integration'], 'pending')
        self.assertIn('C1', task['review'])
        self.assertEqual(git(self.path, 'rev-parse', state['integration']['branch']), self.head)

    def check_combined(self, runner, state):
        self.assertEqual(state['phase'], 'ready')
        self.assertEqual([t['integration'] for t in state['run']['tasks']], ['integrated'] * 2)
        self.assertEqual(runner.reviewed, {'T1': FIRST, 'T2': LABEL})
        tip = state['integration']['tip']
        self.assertEqual(git(self.path, 'show', tip + ':pricing.py'), FIRST.rstrip())
        self.assertEqual(git(self.path, 'show', tip + ':receipt.py'), LABEL.rstrip())

    def test_distinct_files(self):
        runner, state = self.run_team()
        self.check_combined(runner, state)
        # Both reviews accepted the label change, but the integration test still requires VND.
        target = dict(runId=state['run']['id'], tip=state['integration']['tip'])
        checked = self.ctrl.action(dict(target, action='verify', check='unittest'))
        self.assertFalse(checked['integration']['verified'])
        self.assertTrue(checked['integration']['error'])
        with self.assertRaises(ValueError):
            self.ctrl.action(dict(target, action='apply', confirmed=True))
        self.assertEqual(git(self.path, 'rev-parse', 'HEAD'), self.head)
        self.assertEqual((self.path / NOTE).read_bytes(), NOTE_BYTES)

    def test_dependency(self):
        runner, state = self.run_team(dependent=True)
        self.assertEqual(runner.seen['T2'], FIRST)
        self.check_combined(runner, state)
