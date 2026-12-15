"""Exercise the shared list and mailboxes through independent CLI processes."""
from concurrent.futures import ThreadPoolExecutor
import json
import unittest

if __package__:
    from .test_board import BoardCLI
else:
    from test_board import BoardCLI


class TasksTest(BoardCLI):
    def run_json(self, *args):
        return json.loads(self.cli(*args))

    def rows(self, rid, *options):
        return self.run_json('tasks', rid, '--json', *options)['tasks']

    def test_cli_help_and_legacy_board(self):
        self.assertIn('claim', self.cli('--help'))
        self.assertIn('--revision', self.cli('accept', '--help'))
        rid = self.start()
        file = self.home / rid / 'data.js'
        original = self.board(rid)
        del original['tasks'], original['acks']
        raw = 'window.swarmUpdate(' + json.dumps(original) + ');'
        file.write_text(raw, encoding='ascii')
        self.assertEqual(self.rows(rid), [])
        self.assertEqual(file.read_text(encoding='ascii'), raw)
        event = self.run_json('add', rid, 'Cập nhật 🦊', '--brief', '</script>')
        self.assertNotIn('<', file.read_text(encoding='ascii'))
        current = self.board(rid)
        self.assertEqual(current['posts'], original['posts'] + [event])
        self.assertEqual(current['tasks'][0]['brief'], '</script>')
        self.assertEqual(current['acks'], {})

    def test_only_one_primitive_can_take_the_task(self):
        rid = self.start()
        self.cli('add', rid, 'Shared')
        attempts = [(action, rid, 'T1', worker) for action in ['claim', 'assign'] * 2
                    for worker in ('fix-1', 'fix-2')]
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(lambda a: self.process(*a), attempts))
        # An assignment may be followed by exactly one claim from that same owner.
        winners = [json.loads(p.stdout) for p in outcomes if p.returncode == 0]
        self.assertIn(len(winners), (1, 2))
        self.assertEqual(len({e['op'] for e in winners}), len(winners))
        owner = self.rows(rid)[0]['owner']
        self.assertEqual({e['snapshot']['owner'] for e in winners}, {owner})
        self.assertEqual(sum(e['op'] == 'claim' for e in winners), 1)
        for p in outcomes:
            self.assertNotIn('Traceback', p.stderr)

    def test_dependency_cycle_and_readiness(self):
        rid = self.start()
        self.cli('add', rid, 'Integration', '--owner', 'fix-1')
        self.cli('add', rid, 'Implementation')
        self.cli('add', rid, 'Test', '--depends', 'T2', '--depends', 'T2')
        self.cli('depend', rid, 'T1', 'T3')
        before = self.board(rid)
        for args in [('depend', rid, 'T2', 'T1'), ('depend', rid, 'T2', 'T2'),
                     ('add', rid, 'Missing', '--depends', 'T9'), ('claim', rid, 'T1', 'fix-1'),
                     ('add', rid, 'Bad owner', '--owner', 'review'),
                     ('add', rid, 'Bad reviewer', '--reviewer', 'fix-1')]:
            self.cli(*args, fail=True)
        self.assertEqual(self.board(rid), before)
        self.assertEqual(self.rows(rid)[2]['waiting_on'], ['T2'])
        self.assertEqual([t['id'] for t in self.rows(rid, '--ready')], ['T2'])
        self.cli('assign', rid, 'T2', 'fix-2')
        self.assertEqual(self.rows(rid, '--ready', '--member', 'fix-1'), [])
        self.cli('claim', rid, 'T2', 'fix-2')
        self.cli('depend', rid, 'T2', fail=True)
        self.cli('submit', rid, 'T2', 'fix-2', 'Build passed')
        self.assertEqual([t['id'] for t in self.rows(rid, '--ready')], ['T3'])
        self.cli('depend', rid, 'T1')
        self.assertEqual([t['id'] for t in self.rows(rid, '--ready')], ['T1', 'T3'])

    def test_current_review_only(self):
        rid = self.run_json('start', 'Review', '--worker', 'a', 'Make', '--verifier', 'v', 'Review',
                            '--verifier', 'other', 'Read')['id']
        self.cli('add', rid, 'Fix', '--reviewer', 'v')
        self.cli('claim', rid, 'T1', 'a')
        self.cli('submit', rid, 'T1', 'a', ' ', fail=True)
        self.cli('submit', rid, 'T1', 'a', 'Test log 1')
        self.cli('post', rid, 'a', 'Bypass', '--state', 'done', fail=True)
        self.cli('post', rid, 'v', 'Bypass', '--state', 'done', fail=True)
        for name in ('a', 'other'):
            self.cli('accept', rid, 'T1', name, 'OK', '--revision', '1', fail=True)
        self.cli('changes', rid, 'T1', 'v', 'Fix edge case', '--revision', '1')
        self.cli('claim', rid, 'T1', 'a')
        self.cli('submit', rid, 'T1', 'a', 'Test log 2')
        old = self.board(rid)
        self.cli('accept', rid, 'T1', 'v', 'Missing revision', fail=True)
        for action in ('accept', 'changes'):
            self.cli(action, rid, 'T1', 'v', 'Stale review', '--revision', '1', fail=True)
        self.assertEqual(self.board(rid), old)
        self.cli('accept', rid, 'T1', 'coordinator', 'Manual check passed', '--revision', '2')
        row = self.rows(rid)[0]
        self.assertEqual((row['reviewed_by'], row['evidence'], row['state']), ('coordinator', 'Test log 2', 'done'))
        self.cli('post', rid, 'other', 'No work remains', '--state', 'done')
        self.cli('finish', rid, 'done', 'All verified')

    def test_reopen_cascades_without_erasing_history(self):
        rid = self.start()
        for n, worker, deps in [(1, 'fix-1', []), (2, 'fix-2', ['T1']), (3, 'fix-1', ['T2']),
                                (4, 'fix-2', []), (5, 'fix-2', ['T1', 'T3'])]:
            task = f'T{n}'
            self.cli('add', rid, task, '--owner', worker, '--reviewer', 'review',
                     *(arg for dep in deps for arg in ('--depends', dep)))
            self.cli('claim', rid, task, worker)
            self.cli('submit', rid, task, worker, f'Test {task}')
            if n != 5:
                self.cli('accept', rid, task, 'review', 'OK', '--revision', '1')
        before = self.board(rid)
        self.cli('reopen', rid, 'T1', 'fix-1', 'New input', fail=True)
        self.cli('reopen', rid, 'T1', 'coordinator', 'New input')
        now = self.board(rid)
        self.assertEqual(now['posts'][:len(before['posts'])], before['posts'])
        self.assertEqual([t['state'] for t in now['tasks']], ['changes', 'queued', 'queued', 'done', 'queued'])
        self.assertEqual(now['tasks'][3], before['tasks'][3])
        for i in [0, 1, 2, 4]:
            task = now['tasks'][i]
            self.assertEqual((task['evidence'], task['reviewed_by'], task['revision']), ('', None, 1))
        self.cli('finish', rid, 'done', 'Premature', fail=True)
        self.cli('accept', rid, 'T5', 'review', 'Stale', '--revision', '1', fail=True)
        self.cli('claim', rid, 'T1', 'fix-1')
        self.cli('submit', rid, 'T1', 'fix-1', 'Revised')
        self.cli('accept', rid, 'T1', 'review', 'Stale', '--revision', '1', fail=True)
        self.cli('accept', rid, 'T1', 'review', 'OK', '--revision', '2')
        self.assertEqual([t['id'] for t in self.rows(rid, '--ready')], ['T2'])

    def test_release_block_and_freeze(self):
        rid = self.start()
        self.cli('add', rid, 'Build', '--owner', 'fix-1')
        self.cli('claim', rid, 'T1', 'fix-2', fail=True)
        self.cli('claim', rid, 'T1', 'fix-1')
        self.cli('block', rid, 'T1', 'fix-1', 'Waiting for input')
        self.assertEqual(self.rows(rid, '--ready'), [])
        self.assertIn('Waiting for input', self.cli('tasks', rid))
        self.cli('claim', rid, 'T1', 'fix-1', 'Retry')
        self.cli('release', rid, 'T1', 'fix-2', 'Take over', fail=True)
        self.cli('release', rid, 'T1', 'coordinator', 'Redistribute')
        self.assertIsNone(self.rows(rid)[0]['owner'])
        for name in ('fix-1', 'fix-2', 'review'):
            self.cli('post', rid, name, 'No remaining assignment', '--state', 'done')
        self.cli('finish', rid, 'done', 'Unassigned work', fail=True)
        self.cli('finish', rid, 'stopped', 'Cancelled')
        frozen = self.board(rid)
        for args in [('claim', rid, 'T1', 'fix-2'), ('add', rid, 'Too late'), ('ack', rid, 'fix-2', '1')]:
            self.cli(*args, fail=True)
        self.assertEqual(self.board(rid), frozen)
        self.assertFalse(self.rows(rid, '--ready'))

    def test_unread_is_scoped_non_destructive_and_monotone(self):
        rid = self.start()
        other = self.start()
        self.cli('post', rid, 'fix-2', 'For everyone', '--to', '@all')
        self.cli('post', rid, 'review', 'Reviewer to worker', '--to', 'fix-1')
        self.cli('post', rid, 'fix-1', 'Separate', '--to', 'fix-2')
        start = self.board(rid)
        args = ('inbox', rid, 'fix-1', '--json')
        unread = self.run_json(*args)['posts']
        self.assertEqual([p['seq'] for p in unread], [2, 5, 6])
        self.assertEqual(self.run_json(*args, '--limit', '2')['posts'], unread[:2])
        self.assertEqual(self.run_json(*args, '--after', '5')['posts'], unread[-1:])
        self.assertEqual(self.board(rid), start)
        self.cli('ack', rid, 'fix-1', '8', fail=True)
        self.cli('ack', rid, 'ghost', '1', fail=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda seq: self.cli('ack', rid, 'fix-1', seq), ['5', '2', '5', '0']))
        self.assertEqual(self.run_json(*args)['posts'], unread[-1:])
        self.assertEqual(self.board(rid), dict(start, acks={'fix-1': 5}))
        self.assertEqual(len(self.run_json('inbox', rid, 'review', '--json')['posts']), 2)
        self.assertEqual(len(self.run_json('inbox', other, 'fix-1', '--json')['posts']), 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
