"""Run an actual child to exercise disk recovery across process termination."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import board, isolation, integration, session
from fixtures.project_factory import git, project, PRICING

ROW = dict(owner='agent-1', title='Giá', brief='Sửa pricing.py', scope=['pricing.py'])
START = dict(action='start', goal='Sửa phép tính', plan=[ROW], write=True, parallel=1)


def worker(job, relay):
    (job.workspace / 'pricing.py').write_bytes(b'# new\n' + PRICING.encode())
    return dict(status='done', report='Changed pricing', files=['pricing.py'])


def wait(ctrl):
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        state = ctrl.state()
        if state['phase'] in ('ready', 'paused', 'closed') or state['error']:
            return state
        tasks = state.get('run', {}).get('tasks', [])
        runnable = any(
            task['state'] == 'working'
            or task['state'] == 'queued' and task.get('ready')
            or task['state'] == 'review' and state.get('autoReview') and not task.get('manualReview')
            or task.get('retryPending')
            for task in tasks
        )
        if not state['jobs'] and not runnable:
            return state
        time.sleep(.02)
    raise TimeoutError('session did not reach a settled state')


def act(ctrl, action, **args):
    return ctrl.action(dict(action=action, runId=ctrl.path.name, **args))


def crash(stage, parent, path):
    board.ROOT, isolation.WORKTREES = parent / 'boards', parent / 'trees'
    def interrupted(job, relay):
        result = worker(job, relay)
        if stage == 'write':
            os._exit(73)
        return result
    ctrl = session.Session(path, runner=interrupted)
    ctrl.action(START)
    task = wait(ctrl)['run']['tasks'][0]
    original = integration.advance
    def fail(*args):
        if stage == 'after':
            original(*args)
        os._exit(73)
    if stage in ('before', 'after'):
        integration.advance = fail
    act(ctrl, 'accept', task='T1', revision=1, commit=task['commit'])
    if stage == 'apply':
        tip = ctrl.state()['integration']['tip']
        act(ctrl, 'verify', tip=tip, check='unittest')
        apply_once = integration.apply
        def fail_apply(*args, **kwargs):
            apply_once(*args, **kwargs)
            os._exit(73)
        integration.apply = fail_apply
        act(ctrl, 'apply', tip=tip, confirmed=True)


class Recovery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='sw-rc-')
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name)
        for module, key, name in ((board, 'ROOT', 'boards'), (isolation, 'WORKTREES', 'trees')):
            change = patch.object(module, key, self.parent / name)
            change.start()
            self.addCleanup(change.stop)
        self.root = project(self.parent)
        self.base = git(self.root, 'rev-parse', 'HEAD')

    def controller(self, runner=worker):
        ctrl = session.Session(self.root, runner=runner)
        self.addCleanup(ctrl.close)
        return ctrl

    def test_readonly_retry_clears_previous_candidate(self):
        def runner(job, relay):
            return worker(job, relay) if job.write else dict(status='done', report='Read only', files=[])
        ctrl = self.controller(runner)
        ctrl.action(START)
        task = wait(ctrl)['run']['tasks'][0]
        act(ctrl, 'settings', write=False)
        act(ctrl, 'changes', task='T1', revision=1, commit=task['commit'], text='Inspect only')
        task = wait(ctrl)['run']['tasks'][0]
        self.assertFalse(task.get('commit'))
        act(ctrl, 'accept', task='T1', revision=task['revision'])
        self.assertEqual(self.base, git(self.root, 'rev-parse', 'HEAD'))

    def restart(self, stage):
        # This lifecycle contains many Git operations, each bounded at 90s.
        # A 60s outer timeout could kill a healthy child during preview on Windows.
        process = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', __file__, stage,
                                    str(self.parent), str(self.root)],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   start_new_session=os.name != 'nt')
        try:
            stdout, stderr = process.communicate(timeout=180)
        except subprocess.TimeoutExpired:
            if os.name == 'nt':
                subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], capture_output=True)
            else:
                import signal
                os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            raise
        child = subprocess.CompletedProcess(process.args, process.returncode, stdout, stderr)
        self.assertEqual(child.returncode, 73, child.stderr.decode('utf8', 'replace'))
        run = next(p.name for p in board.ROOT.glob('????????????') if p.is_dir())
        ctrl = self.controller(lambda *_: self.fail('Unexpected model call'))
        state = ctrl.action(dict(action='open', id=run))
        self.assertFalse(state['jobs'])
        self.assertEqual(state['budget']['usedTurns'], 1)
        self.assertEqual(state['budget']['reserved'], 0)
        return ctrl, state

    def check_boundary(self, stage):
        ctrl, state = self.restart(stage)
        merged = state['integration']
        self.assertEqual(state['phase'], 'ready')
        self.assertEqual(state['run']['tasks'][0]['integration'], 'integrated')
        self.assertEqual(merged['tip'], git(self.root, 'rev-parse', merged['branch']))
        self.assertEqual(git(self.root, 'rev-list', '--count', self.base + '..' + merged['tip']), '1')
        self.assertEqual(merged['applied'], stage == 'apply')
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), merged['tip'] if merged['applied'] else self.base)
        if merged['applied']:
            with self.assertRaises(ValueError):
                act(ctrl, 'apply', tip=merged['tip'], confirmed=True)
        ctrl.close()
        restored = self.controller().action(dict(action='open', id=ctrl.path.name))
        self.assertEqual(restored['integration']['tip'], merged['tip'])
        self.assertEqual(len(restored['turns']), 1)

    def test_before_integration(self):
        self.check_boundary('before')

    def test_after_integration(self):
        self.check_boundary('after')

    def test_after_apply(self):
        self.check_boundary('apply')

    def test_unsaved_work_requires_explicit_recovery(self):
        ctrl, state = self.restart('write')
        self.assertEqual(state['phase'], 'paused')
        task = state['run']['tasks'][0]
        self.assertTrue(task['recoverable'])
        self.assertFalse(task['retryPending'])
        self.assertTrue((Path(task['recoveryPath']) / 'pricing.py').read_bytes().startswith(b'# new'))
        act(ctrl, 'resume')
        self.assertFalse(ctrl.jobs)
        state = act(ctrl, 'recover', task='T1', revision=0)
        self.assertEqual(state['run']['tasks'][0]['state'], 'review')
        self.assertEqual(len(state['turns']), 1)
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')

    def test_legacy_and_second_controller(self):
        ctrl = self.controller(lambda *_: dict(status='blocked', report='Wait', files=[]))
        ctrl.action(dict(START, write=False))
        wait(ctrl)
        key = ctrl.path.name
        other = self.controller()
        with self.assertRaises(session.PanelBusy):
            other.action(dict(action='open', id=key))
        ctrl.close()
        data = board.read(ctrl.path)
        cfg = data['console']
        for field in list(cfg):
            if field not in ('goal', 'workspace', 'parallel', 'paused', 'turns', 'usage', 'repairs',
                             'files', 'retry', 'manual', 'write', 'autoReview', 'autoRepair'):
                del cfg[field]
        cfg['write'] = True
        board.save(ctrl.path, data)
        state = other.action(dict(action='open', id=key))
        self.assertFalse(state['write'])
        self.assertEqual(state['mode'], 'readonly')
        self.assertEqual(state['phase'], 'paused')
        self.assertEqual(state['budget']['usedTurns'], 1)

    def test_consent_required_on_dirty_project(self):
        (self.root / 'local.txt').write_bytes(b'private')
        ctrl = self.controller()
        with self.assertRaises(ValueError):
            ctrl.action(START)
        self.assertFalse(ctrl.jobs)
        self.assertIsNone(ctrl.path)
        ctrl.action(dict(START, mode='direct'))
        self.assertEqual(wait(ctrl)['mode'], 'direct')
        self.assertEqual((self.root / 'local.txt').read_bytes(), b'private')


if __name__ == '__main__':
    crash(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
