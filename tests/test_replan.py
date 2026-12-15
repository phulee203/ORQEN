"""Bounded proposals use a real temporary board and no model turns."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import board, replan


class ReplanTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='swarm kế hoạch ')
        self.addCleanup(folder.cleanup)
        override = patch.object(board, 'ROOT', Path(folder.name))
        override.start()
        self.addCleanup(override.stop)
        receipt = board.create('Tạo bảng', [('agent-1', 'X'), ('agent-2', 'Y')], [('review', 'Duyệt')])
        self.path = board.directory(receipt['id'])
        self.data = board.read(self.path)
        self.data['console'] = dict(workspace=folder.name, parallel=2, write=False, autoReview=True)
        board.apply(self.data, 'add', title='Tạo bảng', owner='agent-1', reviewer='review')

    def block(self, reason='Thiếu đầu vào', task='T1', agent='agent-1'):
        board.apply(self.data, 'claim', task=task, actor=agent)
        board.apply(self.data, 'block', task=task, actor=agent, text=reason)

    def test_decline_once_across_restarts_even_without_budget(self):
        self.assertIsNone(replan.pending(None))
        self.block()
        self.assertIsNone(replan.offer(self.data))
        self.block('THIẾU  đầu vào')
        before = deepcopy(self.data['tasks'])
        proposal = replan.offer(self.data)
        self.assertIsNotNone(proposal)
        self.assertEqual(self.data['tasks'], before)
        self.assertEqual(replan.pending(self.data), proposal)
        self.assertEqual(proposal['task'], 'T1')
        self.assertEqual(proposal['revision'], 0)
        self.assertEqual((proposal['estimatedTurns'], proposal['additionalTurns']), (2, 2))
        self.assertIn('T2', proposal['diff'])
        self.assertIn('agent-2', proposal['diff'])
        self.assertIn('chỉ đọc', proposal['diff'])
        replan.decide(self.data, proposal['id'], False, remaining_turns=0)
        board.save(self.path, self.data)
        self.data = board.read(self.path)
        self.block()
        self.assertIsNone(replan.offer(self.data))
        self.assertIsNone(replan.pending(self.data))
        self.assertEqual(self.data['tasks'][0]['state'], 'blocked')
        self.assertEqual(len(self.data['tasks']), 1)
        self.assertTrue(any('từ chối' in p['text'] for p in self.data['posts']))

    def dependent(self):
        board.apply(self.data, 'add', title='Kiểm tra', owner='agent-1', reviewer='review', deps=['T1'])

    def review(self, revision):
        board.apply(self.data, 'claim', task='T1', actor='agent-1')
        board.apply(self.data, 'submit', task='T1', actor='agent-1', text='Xong')
        board.apply(self.data, 'changes', task='T1', actor='review', revision=revision,
                    text=f'Cần sửa lần {revision}')

    def test_diagnostic_is_read_only_and_cannot_spawn_other_diagnostics(self):
        self.data['console']['write'] = True
        self.data['console']['autoReview'] = False
        self.block()
        self.block()
        before = deepcopy(self.data['tasks'][0])
        item = replan.offer(self.data)
        self.assertEqual(item['estimatedTurns'], 1)
        self.assertEqual(item, replan.offer(self.data))
        replan.decide(self.data, item['id'], True, remaining_turns=1)
        self.assertIsNone(replan.pending(self.data))
        self.assertEqual(self.data['tasks'][0], before)
        extra = self.data['tasks'][1]
        self.assertTrue(extra['readOnly'])
        self.assertEqual(extra['diagnosticFor'], 'T1')
        self.assertEqual(extra['state'], 'queued')
        self.assertEqual(extra['owner'], 'agent-2')
        event = next(p for p in self.data['posts'] if p.get('task') == 'T2' and p.get('op') == 'add')
        self.assertEqual(event['snapshot'], extra)
        for _ in range(2):
            self.block(task='T2', agent='agent-2')
        self.assertIsNone(replan.offer(self.data))
        with self.assertRaises(ValueError):
            replan.decide(self.data, item['id'], True, remaining_turns=None)

    def test_only_adds_dependency_to_untouched_child_and_preserves_ids(self):
        self.dependent()
        self.block()
        self.block()
        before = deepcopy(self.data['tasks'])
        item = replan.offer(self.data)
        self.assertIn('T2', item['diff'])
        self.assertIn('T3', item['diff'])
        self.assertEqual(self.data['tasks'], before)
        replan.decide(self.data, item['id'], True, remaining_turns=None)
        first, child, new = self.data['tasks']
        self.assertEqual(first, before[0])
        self.assertEqual(child, dict(before[1], deps=['T1', 'T3']))
        self.assertEqual(new['deps'], [])
        self.assertFalse(self.data['console']['write'])

    def test_consecutive_review_requests_offer_a_handoff_on_unstarted_work_only(self):
        self.dependent()
        self.review(1)
        self.assertIsNone(replan.offer(self.data))
        self.review(2)
        before = deepcopy(self.data['tasks'][0])
        item = replan.offer(self.data)
        self.assertEqual(item['revision'], 2)
        self.assertIn('agent-1', item['diff'])
        self.assertIn('agent-2', item['diff'])
        self.assertEqual(item['additionalTurns'], 0)
        replan.decide(self.data, item['id'], True, remaining_turns=2)
        self.assertEqual(self.data['tasks'][0], before)
        self.assertEqual(self.data['tasks'][1]['owner'], 'agent-2')
        self.assertEqual(self.data['tasks'][1]['deps'], ['T1'])
        self.assertEqual(len(self.data['tasks']), 2)
        self.assertIsNone(replan.offer(self.data))

    def test_released_after_claim_does_not_count_as_untouched(self):
        board.apply(self.data, 'add', title='Đã chạy', owner='agent-1', reviewer='review')
        board.apply(self.data, 'claim', task='T2', actor='agent-1')
        board.apply(self.data, 'release', task='T2', text='Dừng')
        board.apply(self.data, 'assign', task='T2', owner='agent-1')
        board.apply(self.data, 'depend', task='T2', deps=['T1'])
        self.review(1)
        self.review(2)
        before = deepcopy(self.data['tasks'][1])
        item = replan.offer(self.data)
        self.assertNotIn('T2', item['diff'])
        replan.decide(self.data, item['id'], True, remaining_turns=None)
        self.assertEqual(self.data['tasks'][1], before)

    def test_bad_budget_id_permissions_or_tampered_proposal_cannot_change_the_board(self):
        self.block()
        self.block()
        item = replan.offer(self.data)
        attempts = [({}, item['id'], 1), ({}, 'stale', None), ({'write': True}, item['id'], 99),
                    ({'owner': 'review'}, item['id'], 99), ({'deps': ['T2']}, item['id'], 99),
                    ({'estimatedTurns': 0}, item['id'], 0)]
        for changes, proposal_id, remaining in attempts:
            with self.subTest(changes=changes, remaining=remaining):
                data = deepcopy(self.data)
                data['console']['proposal'].update(changes)
                before = deepcopy(data)
                with self.assertRaises(ValueError):
                    replan.decide(data, proposal_id, True, remaining_turns=remaining)
                self.assertEqual(data, before)
        with self.assertRaisesRegex(ValueError, 'lượt'):
            replan.decide(self.data, item['id'], True, remaining_turns=1)

    def test_stale_after_new_work_settings_or_cycle_is_rejected_atomically(self):
        self.dependent()
        self.block()
        self.block()
        item = replan.offer(self.data)
        for field, value in [('state', 'working'), ('revision', 1), ('deps', ['T2']), ('owner', 'review')]:
            with self.subTest(field=field):
                data = deepcopy(self.data)
                data['tasks'][1][field] = value
                before = deepcopy(data)
                with self.assertRaises(ValueError):
                    replan.decide(data, item['id'], True, remaining_turns=None)
                self.assertEqual(data, before)
        self.data['console']['write'] = True
        with self.assertRaises(ValueError):
            replan.decide(self.data, item['id'], True, remaining_turns=None)
        board.apply(self.data, 'claim', task='T1', actor='agent-1')
        self.assertIsNone(replan.offer(self.data))
        self.assertIsNone(replan.pending(self.data))

    def test_skip_new_errors_scheduled_retry_and_full_plan(self):
        self.block()
        self.block('Lỗi khác')
        self.assertIsNone(replan.offer(self.data))
        self.block('Lỗi khác')
        self.data['console']['retry'] = {'T1': True}
        self.assertIsNone(replan.offer(self.data))
        self.data['console']['retry'].clear()
        for i in range(15):
            board.apply(self.data, 'add', title=str(i), owner='agent-1', reviewer='review')
        self.assertIsNone(replan.offer(self.data))

    def test_check_entire_graph_and_reviewer_before_appending(self):
        board.apply(self.data, 'add', title='Độc lập', owner='agent-1', reviewer='review')
        self.block()
        self.block()
        item = replan.offer(self.data)
        for fault in ('cycle', 'invalid reviewer', 'missing task ID'):
            with self.subTest(fault=fault):
                draft = deepcopy(self.data)
                if fault == 'cycle':
                    draft['tasks'][1]['deps'] = ['T2']
                elif fault == 'invalid reviewer':
                    draft['members'][-1]['role'] = 'worker'
                else:
                    draft['console']['proposal'].pop('task')
                before = deepcopy(draft)
                with self.assertRaises(ValueError):
                    replan.decide(draft, item['id'], True, remaining_turns=5)
                self.assertEqual(draft, before)

    def test_preview_audit_and_diagnostic_do_not_copy_sensitive_details(self):
        self.block('Thiếu tệp. token=private-example')
        self.block('Thiếu tệp. token=private-example')
        count = len(self.data['posts'])
        item = replan.offer(self.data)
        self.assertNotIn('private-example', repr(item))
        replan.decide(self.data, item['id'], True, remaining_turns=None)
        self.assertNotIn('private-example', repr(self.data['posts'][count:]))
        self.assertNotIn('private-example', self.data['tasks'][-1]['brief'])
