"""Exercise decision history using the panel's actual board format."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import board, context


class ContextTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='swarm bộ nhớ ')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        override = patch.object(board, 'ROOT', self.root)
        override.start()
        self.addCleanup(override.stop)
        self.data = self.project('A')

    def project(self, name):
        workspace = self.root / name
        workspace.mkdir()
        receipt = board.create('Bản thử', [('agent-1', 'X'), ('agent-2', 'Y')],
                               [('review', 'Duyệt')], workspace=workspace)
        data = board.read(board.directory(receipt['id']))
        data['console'] = dict(workspace=str(workspace))
        for owner in ('agent-1', 'agent-2'):
            board.apply(data, 'add', title='Cùng tên', owner=owner, reviewer='review')
        return data

    def message(self, text, task='T1', author=board.LEAD, to='agent-1', **fields):
        return board.emit(self.data, author, [to], text, 'message', task=task, **fields)

    def test_revision_source_and_superseded_instruction_survive_restart(self):
        data = self.data
        old = self.message('Xuất CSV')
        board.apply(data, 'claim', task='T1', actor='agent-1')
        board.apply(data, 'submit', task='T1', actor='agent-1', text='Bản nháp')
        review = board.apply(data, 'changes', task='T1', actor='review', revision=1,
                             text='Kiểm tra lại tiêu đề')
        new = self.message('Đổi sang JSON')
        data['console']['paused'] = True
        context.sync(data)
        path = board.directory(data['id'])
        board.save(path, data)
        resumed = board.read(path)
        records = context.decisions(resumed, 'T1', 'agent-1')
        self.assertEqual([r['seq'] for r in records], [old['seq'], review['seq'], new['seq']])
        self.assertEqual(records[1]['source'], 'review')
        self.assertEqual(records[1]['text'], 'Kiểm tra lại tiêu đề')
        self.assertEqual(records[2], dict(seq=new['seq'], source=board.LEAD, scope='T1',
                                         revision=1, supersedes=old['seq'], text='Đổi sang JSON'))
        context.sync(resumed)
        self.assertEqual(context.decisions(resumed), records)
        self.assertEqual(context.conversation(resumed, 'T1', 'agent-1')[-1]['text'], 'Đổi sang JSON')

    def test_scope_is_per_workspace_run_and_agent_even_when_titles_match(self):
        self.message('T1 riêng')
        self.message('Gửi một người', task=None, to='agent-2')
        board.emit(self.data, board.LEAD, ['agent-1', 'agent-2'], 'Cả nhóm', 'message')
        self.message('Nhắn đồng đội', 'T1', 'agent-1', 'agent-2', peer=True, target_task='T2')
        self.message('Nhắm việc khác', 'T1', 'agent-1', 'agent-2', peer=True, target_task='T3')
        context.sync(self.data)
        self.assertEqual([d['scope'] for d in context.decisions(self.data, 'T1', 'agent-1')],
                         ['T1', 'project'])
        self.assertEqual([d['scope'] for d in context.decisions(self.data, 'T2', 'agent-2')],
                         ['agent-2', 'project'])
        self.assertEqual([e['text'] for e in context.conversation(self.data, 'T2', 'agent-2')],
                         ['Gửi một người', 'Cả nhóm', 'Nhắn đồng đội'])
        other = self.project('B')
        self.assertEqual(context.decisions(other), [])
        other['console']['memory'] = self.data['console']['memory']
        self.assertEqual(context.decisions(other), [])
        self.assertEqual(context.conversation(other, 'T1', 'agent-1'), [])
        self.assertEqual(context.decisions(None), [])

    def test_old_board_recovers_steering_without_a_write(self):
        self.message('Chỉ dùng API công khai')
        self.assertEqual([d['text'] for d in context.decisions(self.data)], ['Chỉ dùng API công khai'])
        self.assertNotIn('memory', self.data['console'])

    def test_busy_thread_preserves_latest_user_direction_and_review_with_hard_caps(self):
        for i in range(90):
            self.message(f'Bản {i} ' + 'x' * 3000)
        latest = self.message('Cuối cùng 🦊' + 'y' * 7900)
        board.apply(self.data, 'claim', task='T1', actor='agent-1')
        board.apply(self.data, 'submit', task='T1', actor='agent-1', text='x')
        review = board.apply(self.data, 'changes', task='T1', actor='review', revision=1,
                             text='Sửa lỗi ' + 'z' * 47000)
        for i in range(90):
            self.message('Nhiễu ' + 'a' * 3000, author='agent-1')
            self.message(f'Việc độc lập {i}', 'T2', to='agent-2')
        context.sync(self.data)
        decisions = context.decisions(self.data, 'T1', 'agent-1')
        self.assertLessEqual(len(context.decisions(self.data)), 64)
        self.assertLessEqual(sum(len(d['text']) for d in decisions), 8000)
        self.assertEqual([d['seq'] for d in decisions[-2:]], [latest['seq'], review['seq']])
        thread = context.conversation(self.data, 'T1', 'agent-1')
        self.assertLessEqual(len(thread), 30)
        self.assertLessEqual(sum(len(m['text']) for m in thread), 24000)
        self.assertIn(latest['text'], [m['text'] for m in thread])
        self.assertIn(review['seq'], [m['seq'] for m in thread])
        self.assertEqual(thread, sorted(thread, key=lambda m: m['seq']))

    def test_decisions_exclude_logs_questions_system_events_and_worker_output(self):
        self.message('Bật kiểm thử')
        self.message('Đang thử gì?', question=True)
        self.message('Sự kiện', system=True)
        self.message('Câu trả lời', author='agent-1', to=board.LEAD)
        context.sync(self.data)
        self.assertEqual([d['text'] for d in context.decisions(self.data)], ['Bật kiểm thử'])
        self.assertEqual([d['kind'] for d in context.conversation(self.data, 'T1', 'agent-1')],
                         ['message', 'question', 'message'])

    def test_redact_before_clipping_and_do_not_copy_private_blocks(self):
        sensitive = ['Authorization: Bearer secret-sample', 'api_key="secret sample"',
                     '{"access_token":"secret-sample"}', 'OPENAI_API_KEY=secret-sample',
                     'https://user:secret-sample@example.invalid/', 'ghp_secret_sample1234567890',
                     'sk-proj-secret-sample1234567890', 'cookie: a=x; b=secret-sample',
                     '<think>secret\nsample</think>', '<analysis>secret',
                     'Private reasoning: secret\nmore secret', 'raw logs:\nsecret',
                     '\x60\x60\x60log\nsecret\n\x60\x60\x60', '[DEBUG] secret',
                     'Traceback (most recent call last):\nsecret']
        for value in sensitive:
            with self.subTest(value=value):
                self.message('Đổi định dạng\n' + value)
                context.sync(self.data)
                for result in (context.decisions(self.data)[-1]['text'],
                               context.conversation(self.data, 'T1', 'agent-1')[-1]['text']):
                    self.assertNotIn('secret', result)
                    self.assertIn('Đổi định dạng', result)
                    self.assertEqual(context.redact(result), result)
        self.assertNotIn('secret', repr(self.data['console']['memory']))
        self.assertNotIn('secret', context.clip('sk-proj-secret-sample1234567890', 15))
        self.assertEqual(context.clip('abcde', 3), 'ab…')
        self.assertEqual(context.clip('abcde', 0), '')
        self.assertEqual(context.redact('Dùng 1 token cho mỗi từ'), 'Dùng 1 token cho mỗi từ')

    def test_repeated_reviews_cannot_displace_latest_task_instruction(self):
        user = self.message('Không thay đổi cấu trúc bảng')
        for revision in range(1, 13):
            board.apply(self.data, 'claim', task='T1', actor='agent-1')
            board.apply(self.data, 'submit', task='T1', actor='agent-1', text='Bản thử')
            board.apply(self.data, 'changes', task='T1', actor='review', revision=revision,
                        text='Cần thêm kiểm tra')
        history = context.decisions(self.data, 'T1', 'agent-1')
        self.assertLessEqual(len(history), 8)
        self.assertEqual(history[0]['text'], user['text'])
        self.assertEqual(history[-1]['revision'], 12)
