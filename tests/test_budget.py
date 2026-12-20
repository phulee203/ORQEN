"""Budget and app-server checks. No network, real agents or model turns."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import board, budget, codex_client as client, session
from fixtures.review import response as review_response


MODELS = {'writer': ['low', 'medium'], 'checker': ['high']}


class BudgetTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='Ngân sách ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.cfg = {'turns': [], 'usage': {}}

    def job(self, task='T1', mode='work'):
        return client.Turn(task, mode, 'agent-' + task[1:], self.root, 'prompt', [])

    def test_parallel_workers_compete_for_one_slot(self):
        budget.configure(self.cfg, {'budget': {'maxTurns': 1}}, MODELS)
        board.save(self.root, {'id': self.root.name, 'console': self.cfg})
        ready = threading.Barrier(2)

        def compete(task):
            ready.wait(timeout=3)
            with board.writer(self.root):
                data = board.read(self.root)
                try:
                    budget.reserve(data['console'], self.job(task), MODELS)
                except budget.Exhausted:
                    return False
                board.save(self.root, data)
                return True

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(compete, ('T1', 'T2')), [False, True])
        state = budget.summary(board.read(self.root)['console'])
        self.assertEqual((state['reserved'], state['usedTurns'], state['remainingTurns']), (1, 0, 0))

    def test_reservations_survive_crash_and_recovery_is_idempotent(self):
        budget.configure(self.cfg, {'budget': {'maxTurns': 2}}, MODELS)
        job = self.job('T1', 'plan')
        budget.reserve(self.cfg, job, MODELS)
        job.usage = dict(input=110, output=12, cached=20)
        budget.finish(self.cfg, job, {})
        budget.reserve(self.cfg, self.job('T2'), MODELS)
        board.save(self.root, {'id': self.root.name, 'console': self.cfg})
        reopened = board.read(self.root)['console']
        budget.recover(reopened)
        budget.recover(reopened)
        budget.configure(reopened, {'write': False}, MODELS)
        state = budget.summary(reopened)
        self.assertEqual((state['reserved'], state['usedTurns'], state['unknown']), (0, 2, 1))
        self.assertEqual(state['tokens'], 122)
        self.assertTrue(reopened['turns'][-1]['interrupted'])
        self.assertEqual(reopened['turns'][-1]['task'], 'T2')
        self.assertFalse(reopened['turns'][-1]['usageKnown'])
        with self.assertRaises(budget.Exhausted):
            budget.reserve(reopened, self.job('T3'), MODELS)

    def test_live_token_threshold_counts_cached_once_and_allows_inflight_overrun(self):
        budget.configure(self.cfg, {'budget': {'tokenLimit': 100}}, MODELS)
        first, second = self.job(), self.job('T2')
        budget.reserve(self.cfg, first, MODELS)
        first.usage = dict(input=80, output=10, cached=30)
        budget.reserve(self.cfg, second, MODELS, [first])
        second.usage = dict(input=9, output=1)
        for mode in ('work', 'chat', 'review', 'replan', 'plan'):
            with self.subTest(mode=mode), self.assertRaises(budget.Exhausted):
                budget.reserve(self.cfg, self.job('T3', mode), MODELS, [first, second])
        second.usage['output'] += 16
        for job in (first, second):
            budget.finish(self.cfg, job, {})
        self.assertEqual(self.cfg['usage'], dict(input=89, output=27, cached=30))
        self.assertEqual(budget.summary(self.cfg)['tokens'], 116)
        with self.assertRaises(budget.Exhausted):
            budget.reserve(self.cfg, self.job(), MODELS)

    def test_interruption_without_usage_is_unknown_even_after_restore(self):
        job = self.job()
        budget.configure(self.cfg, {'budget': {'tokenLimit': 100}}, MODELS)
        budget.reserve(self.cfg, job, MODELS)
        job.stop.set()
        budget.finish(self.cfg, job, {'interrupted': True})
        cfg = json.loads(json.dumps(self.cfg))
        self.assertEqual(budget.summary(cfg)['unknown'], 1)
        self.assertEqual(budget.summary(cfg)['remainingTurns'], 0)
        self.assertFalse(cfg['turns'][0]['usageKnown'])
        with self.assertRaises(budget.Exhausted):
            budget.reserve(cfg, self.job(), MODELS)
        budget.configure(cfg, {'budget': {'tokenLimit': 0}}, MODELS)
        job = self.job('T2')
        budget.reserve(cfg, job, MODELS)
        job.usage = dict(input=0, output=0)
        budget.finish(cfg, job, {})
        self.assertTrue(cfg['turns'][-1]['usageKnown'])
        self.assertEqual(budget.summary(cfg)['unknown'], 1)
        self.assertIsNone(budget.summary(cfg)['remainingTurns'])

    def test_legacy_receipts_keep_counts_and_ambiguous_zeros_are_unknown(self):
        cfg = dict(usage=dict(input=12, output=3), turns=[
            {'usage': {'input': 12, 'output': 3}}, {'usage': {'input': 0, 'output': 0}}])
        budget.recover(cfg)
        budget.configure(cfg, {'budget': {'maxTurns': 3}}, MODELS)
        state = budget.summary(cfg)
        self.assertEqual((state['usedTurns'], state['remainingTurns'], state['unknown']), (2, 1, 1))
        self.assertEqual(state['tokens'], 15)

    def test_invalid_choices_do_not_reset_or_mutate_limits(self):
        budget.configure(self.cfg, {'budget': {'maxTurns': 1}}, MODELS)
        budget.reserve(self.cfg, self.job(), MODELS)
        initial = json.dumps(self.cfg)
        for invalid in [None, {'maxTurns': -1}, {'maxTurns': True}, {'tokenLimit': '50'},
                        {'tokenLimit': 0.5}, {'roles': []}, {'roles': {'extra': {}}},
                        {'roles': {'work': {'effort': 'medium'}}},
                        {'roles': {'plan': {'model': 'unsupported'}}},
                        {'roles': {'review': {'model': 'checker', 'effort': 'low'}}}]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                budget.configure(self.cfg, {'budget': invalid}, MODELS)
            self.assertEqual(json.dumps(self.cfg), initial)
        budget.configure(self.cfg, {'budget': {'reservations': {}, 'usedTurns': 0}}, MODELS)
        self.assertEqual(budget.summary(self.cfg)['reserved'], 1)

    def test_request_choices_are_separate_from_observed_model_and_effort(self):
        roles = dict(work=dict(model='writer', effort='medium'),
                     review=dict(model='checker', effort='high'), plan=dict(model='writer', effort='low'))
        budget.configure(self.cfg, {'budget': {'roles': roles}}, MODELS)
        budget.configure(self.cfg, {'budget': {'maxTurns': 5}}, MODELS)
        self.assertEqual(budget.summary(self.cfg)['roles'], roles)
        for mode, role in [('plan', 'plan'), ('work', 'work'), ('review', 'review'),
                           ('chat', 'work'), ('replan', 'plan')]:
            job = self.job(mode=mode)
            budget.reserve(self.cfg, job, MODELS)
            model, effort = roles[role]['model'], roles[role]['effort']
            self.assertEqual((job.requested_model, job.requested_effort), (model, effort))
            self.assertEqual(job.public()['requestedModel'], model)
            self.assertEqual(job.public()['requestedEffort'], effort)
            self.assertEqual((job.model, job.effort), ('', ''))
            job.model, job.effort = 'actual', 'actual-effort'
            budget.finish(self.cfg, job, {})
            row = self.cfg['turns'][-1]
            self.assertEqual((row['requestedModel'], row['requestedEffort']), (model, effort))
            self.assertEqual((row['model'], row['effort']), ('actual', 'actual-effort'))
        self.assertEqual(budget.summary(self.cfg)['remainingTurns'], 0)

    def test_reopened_unsupported_role_fails_before_reserving(self):
        settings = {'roles': {'work': {'model': 'writer', 'effort': 'low'}}}
        budget.configure(self.cfg, {'budget': settings}, MODELS)
        with self.assertRaises(budget.Exhausted):
            budget.reserve(self.cfg, self.job(), {})
        self.assertEqual(budget.summary(self.cfg)['reserved'], 0)
        budget.configure(self.cfg, {'budget': {'roles': {'work': {}}}}, {})
        budget.reserve(self.cfg, self.job(), {})


class ClientTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='Dự án riêng ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.log = self.root / 'requests.jsonl'
        self.job = client.Turn('T1', 'work', 'agent-1', self.root, 'prompt', [], write=True)
        self.thread = dict(cwd=str(self.root), thread=dict(id='a', cwd=str(self.root)),
                           approvalPolicy='never', sandbox=dict(type='workspaceWrite', networkAccess=False),
                           runtimeWorkspaceRoots=[str(self.root)], model='writer', reasoningEffort='low')

    def server(self, *responses):
        """Reply to JSON-RPC requests in order and retain the actual request stream."""
        replies = self.root / 'replies.json'
        replies.write_text(json.dumps([[dict(id=1, result={})], *responses]), encoding='ascii')
        script = """
import json, sys
with open(sys.argv[1], encoding='ascii') as f:
    responses = iter(json.load(f))
with open(sys.argv[2], 'w', encoding='ascii') as log:
    for line in sys.stdin:
        log.write(line)
        if 'id' in json.loads(line):
            for message in next(responses):
                print(json.dumps(message), flush=True)
"""
        return [sys.executable, '-B', '-S', '-X', 'utf8', '-c', script, str(replies), str(self.log)]

    def requests(self):
        return [json.loads(line) for line in self.log.read_text(encoding='ascii').splitlines()]

    def test_capabilities_only_from_visible_models_without_a_turn(self):
        def model(name, hidden=False):
            return dict(id='internal-' + name, model=name, hidden=hidden,
                        supportedReasoningEfforts=[dict(reasoningEffort=v) for v in MODELS[name]])
        first = [model('writer'), model('checker', True), dict(model='hidden', hidden=True)]
        command = self.server([dict(id=2, result=dict(data=first, nextCursor='n'))],
                              [dict(id=3, result=dict(data=[model('checker')], nextCursor=None))])
        models = client.discover_models(self.root, command=command)
        self.assertEqual(models, MODELS)
        requests = self.requests()
        self.assertEqual([r['method'] for r in requests], ['initialize', 'initialized', 'model/list', 'model/list'])
        self.assertEqual(requests[-1]['params']['cursor'], 'n')

    def test_unavailable_catalog_never_guesses_choices(self):
        command = self.server([dict(id=2, error=dict(message='unsupported'))])
        self.assertEqual(client.discover_models(self.root, command=command), {})
        self.assertEqual([r['method'] for r in self.requests()], ['initialize', 'initialized', 'model/list'])

    def test_wrong_thread_or_runtime_root_stops_before_turn(self):
        other = str(self.root.parent)
        for changes in (dict(cwd=other), dict(thread=dict(id='a', cwd=other)),
                        dict(runtimeWorkspaceRoots=[str(self.root), other]),
                        dict(sandbox=dict(type='workspaceWrite', networkAccess=True)),
                        dict(sandbox=dict(type='workspaceWrite', writableRoots=[other]))):
            with self.subTest(changes=changes):
                command = self.server([dict(id=2, result=dict(self.thread, **changes))])
                with self.assertRaisesRegex(client.CodexError, 'quyền|thư mục'):
                    client.run_turn(self.job, None, timeout=4, command=command)
                self.assertNotIn('turn/start', [r['method'] for r in self.requests()])

    def test_rejected_or_replaced_model_never_starts_a_paid_turn(self):
        self.job.requested_model, self.job.requested_effort = 'writer', 'low'
        for case, message in ((dict(error=dict(message='Invalid model')), 'model'),
                              (dict(result=dict(self.thread, model='fallback')), 'model'),
                              (dict(result=dict(self.thread, reasoningEffort='high')), 'suy luận')):
            with self.subTest(case=case):
                command = self.server([dict(id=2, **case)])
                with self.assertRaisesRegex(client.CodexError, message):
                    client.run_turn(self.job, None, timeout=4, command=command)
                requests = self.requests()
                self.assertEqual(requests[-1]['method'], 'thread/start')
                self.assertEqual(requests[-1]['params']['model'], 'writer')
                self.assertFalse(requests[-1]['params']['allowProviderModelFallback'])

    def test_records_runtime_reroute_and_cumulative_usage(self):
        self.job.requested_model, self.job.requested_effort = 'writer', 'low'

        def event(name, **params):
            return dict(method=name, params=dict(threadId='a', turnId='b', **params))

        command = self.server([dict(id=2, result=self.thread)], [
            dict(id=3, result=dict(turn=dict(id='b'))),
            event('thread/tokenUsage/updated', tokenUsage=dict(total=dict(inputTokens=12, outputTokens=2))),
            event('model/rerouted', fromModel='writer', toModel='actual'),
            dict(method='model/rerouted', params=dict(threadId='a', turnId='other', toModel='unrelated')),
            event('thread/tokenUsage/updated', tokenUsage=dict(total=dict(inputTokens=16, outputTokens=6,
                                                                          cachedInputTokens=8))),
            event('item/completed', item=dict(type='agentMessage', text='{"status":"done"}')),
            event('turn/completed', turn=dict(id='b', status='completed'))])
        result = client.run_turn(self.job, None, timeout=4, command=command)
        self.assertEqual(result['status'], 'done')
        self.assertEqual((self.job.model, self.job.effort), ('actual', 'low'))
        self.assertEqual(self.job.usage, dict(input=16, output=6, cached=8))
        thread = self.requests()[-2]['params']
        self.assertEqual(thread['cwd'], str(self.root))
        self.assertEqual(thread['runtimeWorkspaceRoots'], [str(self.root)])
        self.assertEqual(thread['config']['model_reasoning_effort'], 'low')

    def test_missing_or_bad_usage_is_never_reported_as_zero(self):
        for totals in ({}, {'inputTokens': 4}, {'inputTokens': True, 'outputTokens': -2},
                       {'inputTokens': '9', 'outputTokens': 3}):
            with self.subTest(totals=totals):
                self.job.track('thread/tokenUsage/updated', dict(tokenUsage=dict(total=totals)))
                self.assertEqual(self.job.usage, {})


class SessionBudgetTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='Hạn mức phiên ')
        self.addCleanup(tmp.cleanup)
        self.workspace = Path(tmp.name).resolve() / 'work'
        self.workspace.mkdir()
        boards = patch.object(board, 'ROOT', self.workspace.parent / 'boards')
        boards.start()
        self.addCleanup(boards.stop)
        self.plan = [dict(title=f'Việc {n}', brief='Đọc dữ liệu', owner=f'agent-{n}', deps=[]) for n in (1, 2)]
        self.calls = []
        self.gate = threading.Event()
        self.gate.set()
        self.ctrl = self.new_session()
        self.addCleanup(self.gate.set)

    def new_session(self):
        ctrl = session.Session(self.workspace, runner=self.runner)
        ctrl.models = MODELS
        self.addCleanup(ctrl.close)
        return ctrl

    def runner(self, job, relay):
        self.calls.append((job.mode, job.requested_model))
        job.usage = dict(input=4, output=1)
        if job.mode == 'plan':
            return dict(plan=self.plan)
        if job.mode == 'review':
            return review_response(job, verdict='changes', report='Cần kiểm tra thêm.')
        if not self.gate.wait(timeout=5):
            raise RuntimeError('Worker failed to resume')
        return dict(status='done', report='Đã đọc.', files=[])

    def wait_for_idle(self):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            state = self.ctrl.state()
            if not state['jobs']:
                return state
            time.sleep(0.01)
        self.fail('Session did not become idle')

    def test_plan_leaves_one_worker_slot_across_start_and_resume(self):
        roles = dict(plan=dict(model='checker'), work=dict(model='writer'))
        self.ctrl.action(dict(action='plan', goal='Đọc', parallel=2, budget=dict(maxTurns=2, roles=roles)))
        draft = self.wait_for_idle()
        self.assertEqual(draft['budget']['usedTurns'], 1)
        self.gate.clear()
        state = self.ctrl.action(dict(action='start', goal='Đọc', parallel=2, plan=draft['plan']))
        self.assertEqual(len(state['jobs']), 1)
        self.assertEqual(state['budget']['reserved'], 1)
        self.gate.set()
        final = self.wait_for_idle()
        self.assertEqual(self.calls, [('plan', 'checker'), ('work', 'writer')])
        self.assertEqual(final['budget']['tokens'], 10)
        self.assertEqual(final['budget']['remainingTurns'], 0)
        run_id = final['run']['id']
        self.ctrl.close()
        self.ctrl = self.new_session()
        reopened = self.ctrl.action(dict(action='open', id=run_id))
        self.assertEqual(reopened['budget'], final['budget'])
        self.ctrl.action(dict(action='resume', runId=run_id))
        self.assertEqual(self.wait_for_idle()['budget'], final['budget'])
        self.assertEqual(len(self.calls), 2)

    def test_automatic_review_cannot_spend_an_unreserved_turn(self):
        self.ctrl.action(dict(action='start', goal='Đọc', parallel=1, plan=self.plan[:1],
                              autoReview=True, budget=dict(maxTurns=1)))
        state = self.wait_for_idle()
        self.assertEqual(self.calls, [('work', '')])
        self.assertEqual(state['run']['tasks'][0]['state'], 'review')
        self.assertTrue(state['budget']['reason'])

    def test_automatic_retry_stops_after_review_uses_last_slot(self):
        self.ctrl.action(dict(action='start', goal='Đọc', parallel=1, plan=self.plan[:1],
                              autoReview=True, autoRepair=True,
                              budget=dict(maxTurns=2, roles=dict(review=dict(model='checker')))))
        state = self.wait_for_idle()
        self.assertEqual(self.calls, [('work', ''), ('review', 'checker')])
        self.assertEqual(state['run']['tasks'][0]['state'], 'changes')
        self.assertEqual(state['budget']['remainingTurns'], 0)

    def test_follow_up_cannot_start_or_leave_a_phantom_question_at_limit(self):
        self.ctrl.action(dict(action='start', goal='Đọc', parallel=1, plan=self.plan[:1],
                              budget=dict(maxTurns=1)))
        state = self.wait_for_idle()
        row = state['run']['tasks'][0]
        with self.assertRaises(ValueError):
            self.ctrl.action(dict(action='message', runId=state['run']['id'], task=row['id'],
                                  revision=row['revision'], text='Giải thích thêm'))
        self.assertEqual(self.wait_for_idle()['run']['posts'], state['run']['posts'])
        self.assertEqual(self.calls, [('work', '')])

    def test_second_plan_cannot_reset_the_draft_budget(self):
        self.ctrl.action(dict(action='plan', goal='Đọc', parallel=2, budget=dict(maxTurns=1)))
        self.wait_for_idle()
        with self.assertRaises(ValueError):
            self.ctrl.action(dict(action='plan', goal='Đọc lại', parallel=2))
        self.assertEqual(self.wait_for_idle()['budget']['usedTurns'], 1)
        self.assertEqual(self.calls, [('plan', '')])


if __name__ == '__main__':
    unittest.main()
