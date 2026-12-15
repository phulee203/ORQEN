"""Black-box tests of the swarm board CLI. All run data lives in temporary folders."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / 'scripts' / 'board.py'
ROSTER = ('--worker', 'fix-1', 'Sửa giao diện', '--worker', 'fix-2', 'Check storage',
          '--verifier', 'review', 'Kiểm tra kết quả')


class BoardCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='test swarm ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / 'data'
        self.home.mkdir()
        self.cwd = self.root / 'project A'
        self.cwd.mkdir()
        self.assertTrue(CLI.is_file(), str(CLI))

    def process(self, *args, cwd=None, thread='mock'):
        env = dict(os.environ, CODEX_SWARM_HOME=str(self.home), CODEX_THREAD_ID=thread,
                   PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
        return subprocess.run([sys.executable, '-B', '-S', str(CLI), *args], cwd=cwd or self.cwd,
                              env=env, capture_output=True, encoding='utf-8', timeout=30,
                              creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))

    def cli(self, *args, cwd=None, thread='mock', fail=False):
        proc = self.process(*args, cwd=cwd, thread=thread)
        context = f'{args!r} returned {proc.returncode}\n{proc.stdout}\n{proc.stderr}'
        if fail:
            self.assertNotEqual(proc.returncode, 0, context)
            self.assertNotIn('Traceback (most recent call last)', proc.stderr, context)
        else:
            self.assertEqual(proc.returncode, 0, context)
        return proc.stdout

    def start(self, title='Phối hợp nhóm 🧪', **kw):
        result = json.loads(self.cli('start', title, *ROSTER, **kw))
        self.assertTrue(result['id'])
        html = kw.get('cwd', self.cwd) / result['html']
        self.assertTrue(html.is_file(), str(html))
        self.assertTrue(html.read_text(encoding='utf-8').strip())
        return result['id']

    def board(self, *ids, **kw):
        return json.loads(self.cli('board', *ids, '--json', **kw))


class BoardTest(BoardCLI):
    def test_roster_and_recipients(self):
        rid = self.start()
        snapshot = self.board(rid)
        self.assertEqual(snapshot['id'], rid)
        roster = {m['name']: m for m in snapshot['members']}
        for i in range(0, len(ROSTER), 3):
            flag, name, brief = ROSTER[i:i+3]
            self.assertEqual(roster[name]['role'], flag[2:])
            self.assertEqual(roster[name]['brief'], brief)
        cases = [
            ('fix-1', None, ['coordinator']),
            ('coordinator', '@all', ['fix-1', 'fix-2', 'review']),
            ('fix-2', '@all', ['coordinator', 'fix-1', 'review']),
            ('review', '@workers', ['fix-1', 'fix-2']),
            ('fix-1', '@workers', ['fix-2']),
            ('fix-2', '@verifiers', ['review']),
            ('review', '@fix', ['fix-1', 'fix-2']),
            ('fix-2', '@fix', ['fix-1']),
            ('review', 'fix-1', ['fix-1']),
        ]
        expected = {}
        for n, (author, recipient, names) in enumerate(cases):
            msg = f'Đã thử {n} “có dấu” 🧩\n日本語 & <test> "quote"'
            opts = ['--to', recipient] if recipient else []
            self.cli('post', rid, author, msg, *opts)
            expected[msg] = (author, names)
        posts = self.board(rid)['posts']
        for msg, (author, names) in expected.items():
            with self.subTest(msg=msg):
                found = [p for p in posts if p['text'] == msg]
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0]['author'], author)
                self.assertCountEqual(found[0]['to'], names)

    def test_invalid_names_leave_board_unchanged(self):
        rid = self.start()
        initial = self.board(rid)
        for author, dest in [('unknown', 'review'), ('fix-1', 'unknown'), ('fix-2', '@missing')]:
            with self.subTest(author=author, dest=dest):
                self.cli('post', rid, author, 'bad post', '--to', dest, '--state', 'done', fail=True)
        final = self.board(rid)
        for field in ('members', 'posts', 'status'):
            self.assertEqual(initial[field], final[field])

    def test_concurrent_processes(self):
        rid = self.start()
        initial = self.board(rid)['posts']
        batch = [(f'fix-{1 + n % 2}', f'Đồng thời {n} 🚀') for n in range(24)]
        def send(pair):
            self.cli('post', rid, *pair)
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(send, batch))
        posts = self.board(rid)['posts']
        self.assertEqual(initial, posts[:len(initial)])
        self.assertCountEqual([(p['author'], p['text']) for p in posts[len(initial):]], batch)
        seq = [p['seq'] for p in posts]
        self.assertEqual(seq, sorted(set(seq)))
        for post in posts[len(initial):]:
            self.assertEqual(post['to'], ['coordinator'])

    def test_latest_per_project_and_thread(self):
        other = self.root / 'project B'
        other.mkdir()
        a = self.start('A')
        b = self.start('B', cwd=other)
        c = self.start('C', thread='another')
        self.assertEqual(self.board()['id'], a)
        self.assertEqual(self.board(cwd=other)['id'], b)
        self.assertEqual(self.board(thread='another')['id'], c)
        self.cli('finish', a, 'blocked', 'Need input')
        d = self.start('D')
        self.assertEqual(len({a, b, c, d}), 4)
        self.assertEqual(self.board()['id'], d)
        self.assertEqual(self.board(a)['status'], 'blocked')
        self.assertEqual(self.board(cwd=other)['id'], b)
        self.assertEqual(self.board(thread='another')['id'], c)

    def assert_closed(self, rid, status, opposite):
        frozen = self.board(rid)
        self.assertEqual(frozen['status'], status)
        self.cli('post', rid, 'fix-2', 'Late edit', fail=True)
        self.cli('finish', rid, opposite, 'Change outcome', fail=True)
        final = self.board(rid)
        for key in ('status', 'members', 'posts'):
            self.assertEqual(final[key], frozen[key])

    def test_finish_requires_workers_and_verifier(self):
        rid = self.start()
        for name in ('fix-1', 'fix-2', 'review'):
            self.cli('finish', rid, 'done', 'Premature', fail=True)
            self.cli('post', rid, name, f'{name} đã xong', '--state', 'done')
            members = {m['name']: m for m in self.board(rid)['members']}
            self.assertEqual(members[name]['state'], 'done')
        self.cli('finish', rid, 'done', 'Hoàn thành')
        self.assert_closed(rid, 'done', 'blocked')

    def test_worker_required_even_when_verifier_done(self):
        rid = self.start()
        for name in ('fix-1', 'review'):
            self.cli('post', rid, name, 'Ready', '--state', 'done')
        self.cli('finish', rid, 'done', 'One worker pending', fail=True)

    def test_reopen_requires_fresh_review(self):
        rid = self.start()
        for name in ('fix-1', 'fix-2', 'review'):
            self.cli('post', rid, name, 'Ready', '--state', 'done')
        self.cli('post', rid, 'review', 'Retry', '--state', 'changes', '--for', 'fix-1', '--to', 'fix-1')
        self.cli('post', rid, 'fix-1', 'Revised', '--state', 'done')
        snapshot = self.board(rid)
        self.assertEqual({m['name']: m['state'] for m in snapshot['members']}['review'], 'review')
        self.cli('finish', rid, 'done', 'Stale acceptance', fail=True)
        self.cli('post', rid, 'review', 'Rechecked', '--state', 'done')
        self.cli('finish', rid, 'done', 'Accepted')
        self.assert_closed(rid, 'done', 'blocked')

    def test_duplicate_targets_and_filtered_posts(self):
        rid = self.start()
        event = json.loads(self.cli('post', rid, 'fix-1', 'Test', '--to', '@fix', '--to', 'fix-2'))
        self.assertEqual(event['to'], ['fix-2'])
        shown = self.board(rid, '--after', str(event['seq'] - 1), '--member', 'fix-2')
        self.assertEqual(shown['posts'], [event])
        self.assertFalse(self.board(rid, '--after', str(event['seq']))['posts'])

    def test_blocked_is_terminal(self):
        rid = self.start()
        self.cli('finish', rid, 'blocked', 'Thiếu dữ liệu')
        self.assert_closed(rid, 'blocked', 'done')


if __name__ == '__main__':
    unittest.main(verbosity=2)
