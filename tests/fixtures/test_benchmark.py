"""Budget and scoring invariants, independent of CLI availability."""
from concurrent.futures import ThreadPoolExecutor
import contextlib
import hashlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import benchmark_swarm as bench
from fixtures.project_factory import git, project


class BenchmarkTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / 'measure.json'

    def ledger(self, simulate=True):
        return bench.Ledger(self.file, simulate, 'test-model', 'low')

    def test_cap_and_duplicate_guard_survive_reopen(self):
        ledger = self.ledger()
        with self.assertRaises(ValueError):
            ledger.begin('feature', 'single')
        ledger.begin('bug', 'single')
        ledger.reserve('T1', 'work')
        with self.assertRaises(ValueError):
            ledger.reserve('T1', 'work')
        with self.assertRaises(ValueError):
            ledger.reserve('T2', 'work')
        with self.assertRaises(ValueError):
            self.ledger().begin('bug', 'single')
        with self.assertRaises(ValueError):
            self.ledger(False)
        self.assertEqual(sum(bench.slots(c, v) for c in bench.CASES for v in bench.VARIANTS), 24)

    def test_token_accounting_and_redaction(self):
        ledger = self.ledger()
        ledger.begin('bug', 'v1')
        work = ledger.reserve('T1', 'work')
        ledger.record(work, 'test-model', 'low', {'input': 100, 'output': 8, 'cached': 80})
        review = ledger.reserve('T1', 'review')
        ledger.record(review, 'test-model', 'low', {'input': 40, 'output': 2, 'raw': 'sensitive'})
        self.assertEqual(ledger.total(), 150)
        self.assertNotIn('sensitive', self.file.read_text())

    def test_missing_usage_does_not_count_as_zero(self):
        ledger = self.ledger()
        ledger.begin('bug', 'single')
        work = ledger.reserve('T1', 'work')
        ledger.record(work, 'test-model', 'low', {'input': 0, 'output': 0})
        self.assertIsNone(ledger.total())

    def test_tampered_archive_fails_before_import(self):
        zip_path = self.root / 'old.zip'
        with ZipFile(zip_path, 'w') as z:
            for name in bench.V1_HASHES:
                z.writestr('swarm/' + name, b'')
        with self.assertRaises(ValueError):
            bench.load_v1(self.root, zip_path)

    def test_independent_tests_detect_original_bug_and_ignore_replaced_tests(self):
        path = project(self.root)
        (path / 'test_integration.py').write_bytes(b'')
        passed, count = bench.score(path, 'bug')
        self.assertGreater(count, passed)
        self.assertGreater(passed, 0)
        self.assertEqual(bench.changed(path, bench.HEAD), {'test_integration.py'})

    def test_no_implicit_live_mode(self):
        with contextlib.redirect_stderr(io.StringIO()):
            for args in ([], ['--live', 'pilot'], ['--simulate', '--live', 'pilot']):
                with self.assertRaises(SystemExit):
                    bench.main(args)

    def test_fixture_identity_independent_of_inherited_git_settings(self):
        with patch.dict(os.environ, GIT_DEFAULT_HASH='sha256'):
            self.assertEqual(git(project(self.root), 'rev-parse', 'HEAD'), bench.HEAD)

    def test_deleted_file_at_integration_tip_fails_scoring_without_crashing(self):
        path = project(self.root)
        git(path, 'rm', 'receipt.py')
        git(path, 'commit', '-m', 'deleted by worker')
        result = bench.score(path, 'feature', git(path, 'rev-parse', 'HEAD'))
        self.assertEqual(result, (0, 5))

    def test_changed_scope_is_identical_for_shared_and_isolated_worktrees(self):
        path = project(self.root)
        (path / 'notes.txt').write_bytes(b'tmp')
        (path / '.gitignore').write_bytes(b'notes.txt\n')
        self.assertEqual(bench.changed(path, bench.HEAD), {'notes.txt', '.gitignore'})

    def test_live_model_mismatch_retains_reservation_but_suppresses_raw_errors(self):
        ledger = self.ledger(False)
        ledger.begin('bug', 'single')
        runner = bench.Runner(bench.session, ledger)
        job = runner.client.Turn('T1', 'work', 'agent-1', self.root, 'prompt', [], write=True)

        def fake_server(turn, relay, **kw):
            turn.model, turn.effort = 'other', ledger.effort
            return dict(status='done', report='private report')

        with patch.object(runner.client, 'run_turn', side_effect=fake_server):
            with self.assertRaises(ValueError):
                runner(job, None)
        self.assertEqual(job.requested_model, ledger.model)
        self.assertEqual(job.requested_effort, ledger.effort)
        self.assertTrue(runner.failed)
        self.assertNotIn('private report', self.file.read_text())
        self.assertEqual(len(ledger.current['turns']), 1)

    def test_initial_and_replacement_requirements_are_scored_separately(self):
        from fixtures.project_factory import RECEIPT
        path = project(self.root)
        initial = RECEIPT.replace('    return', '    if not units or not price:\n        return "FREE"\n    return')
        (path / 'receipt.py').write_bytes(initial.encode())
        self.assertEqual(bench.score(path, 'initial'), (5, 5))
        self.assertEqual(bench.score(path, 'change'), (2, 5))
        (path / 'receipt.py').write_bytes(initial.replace('FREE', '0 VND').encode())
        self.assertEqual(bench.score(path, 'initial'), (2, 5))
        self.assertEqual(bench.score(path, 'change'), (5, 5))

    def test_cli_not_ready_does_not_consume_the_pilot(self):
        with patch.object(bench, 'load_v1'), patch.object(bench.session.client, 'executable', return_value=None), \
                patch.object(bench.session.client, 'discover_models', return_value={'writer': ['low']}), \
                patch.object(bench, 'trial') as trial, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                bench.main(['--live', 'pilot', '--model', 'writer', '--effort', 'low', '--ledger', str(self.file)])
            trial.assert_not_called()
            self.assertFalse(self.file.exists())

    def test_repeated_imports_read_the_verified_archive_for_this_run(self):
        results = []
        for number in (1, 2):
            folder = self.root / str(number)
            archive = self.root / (str(number) + '.zip')
            source = f'run = {number}'.encode()
            with ZipFile(archive, 'w') as z:
                z.writestr('scripts/session.py', source)
            fixture = {'scripts/session.py': hashlib.sha256(source).hexdigest()}
            with patch.object(bench, 'V1_HASHES', fixture):
                results.append(bench.load_v1(folder, archive).run)
        self.assertEqual(results, [1, 2])

    def test_last_slot_is_reserved_once_by_two_concurrent_workers(self):
        ledger = self.ledger()
        ledger.begin('bug', 'v1')

        def claim(mode):
            try:
                ledger.reserve('T1', mode)
                return 1
            except ValueError:
                return 0

        with patch.object(bench, 'MAX_TURNS', 1), ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(claim, ['work', 'review'])), 1)
        self.assertEqual(len(self.ledger().trials['bug/v1']['turns']), 1)
