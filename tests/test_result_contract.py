import sys
import tempfile
import unittest
from pathlib import Path

from scripts import console, delivery, results, session, verify


class ResultContractTests(unittest.TestCase):
    def test_panel_rejects_failed_subtests_and_unexpected_successes(self):
        fixtures = (
            ('with self.subTest(value=1):\n            self.fail("subtest failure")', 'failures'),
            ('with self.subTest(value=1):\n            raise RuntimeError("subtest error")', 'errors'),
            ('pass', 'unexpected_successes'),
        )
        for body, count in fixtures:
            with self.subTest(count=count), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                decorator = '    @unittest.expectedFailure\n' if count == 'unexpected_successes' else ''
                (root / 'test_sample.py').write_text(
                    'import unittest\nclass Sample(unittest.TestCase):\n' + decorator +
                    '    def test_case(self):\n        ' + body + '\n', encoding='utf-8')
                result = delivery._unittest_receipt(root, root)
                self.assertEqual(result['status'], 'failed')
                self.assertEqual(result['counts'][count], 1)

    def test_receipts_keep_a_shared_schema_and_conservative_legacy_status(self):
        value = results.receipt('passed', kind='command', output='complete', output_truncated=True)

        self.assertEqual(value['schema'], 'orqen.result.v1')
        self.assertEqual(value['status'], 'passed')
        self.assertTrue(value['output_truncated'])
        self.assertEqual(value['baseline']['status'], 'not_run')
        self.assertEqual(results.normalize({'ok': False})['status'], 'unverified')
        self.assertEqual(results.normalize({'ok': False}, false_status='failed')['status'], 'failed')
        with self.assertRaises(ValueError):
            results.receipt('unknown', kind='command')

    def test_cli_recognizes_unittest_and_pytest_empty_or_skipped_runs(self):
        unittest_command = [sys.executable, '-m', 'unittest']
        empty, empty_counts = verify._recognized_test_result(
            unittest_command, 'Ran 0 tests in 0.001s', 0)
        skipped, skipped_counts = verify._recognized_test_result(
            unittest_command, 'Ran 2 tests in 0.001s OK (skipped=2)', 0)
        expected_failure, expected_counts = verify._recognized_test_result(
            unittest_command, 'Ran 1 test in 0.001s\n\nOK (expected failures=1)', 0)
        pytest_command = [sys.executable, '-m', 'pytest']
        no_pytest_tests, no_pytest_counts = verify._recognized_test_result(
            pytest_command, 'no tests ran in 0.01s', 5)
        skipped_pytest, skipped_pytest_counts = verify._recognized_test_result(
            pytest_command, '================ 2 skipped in 0.01s ================', 0)

        self.assertEqual(empty, 'no_tests')
        self.assertEqual(empty_counts['tests_run'], 0)
        self.assertEqual(skipped, 'skipped')
        self.assertEqual(skipped_counts['tests_skipped'], 2)
        self.assertEqual(expected_failure, 'passed')
        self.assertEqual(expected_counts['failures'], 0)
        self.assertEqual(no_pytest_tests, 'no_tests')
        self.assertEqual(no_pytest_counts['tests_run'], 0)
        self.assertEqual(skipped_pytest, 'skipped')
        self.assertEqual(skipped_pytest_counts['tests_skipped'], 2)

    def test_cli_receipt_preserves_unittest_empty_and_fully_skipped_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            tests = Path(folder) / 'tests'
            tests.mkdir()
            (tests / '__init__.py').write_text('', encoding='utf-8')
            command = [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests']

            empty = verify.verify(folder, command)
            (tests / 'test_skipped.py').write_text('\n'.join([
                'import unittest',
                'class OnlySkipped(unittest.TestCase):',
                '    @unittest.skip("fixture")',
                '    def test_skipped(self):',
                '        self.fail("must stay skipped")',
            ]), encoding='utf-8')
            skipped = verify.verify(folder, command)

        self.assertEqual(empty['schema'], 'orqen.result.v1')
        self.assertEqual(empty['status'], 'no_tests')
        self.assertEqual(empty['counts']['tests_run'], 0)
        self.assertEqual(skipped['status'], 'skipped')
        self.assertEqual(skipped['counts']['tests_run'], 1)
        self.assertEqual(skipped['counts']['tests_skipped'], 1)

    def test_panel_receipt_and_markdown_report_keep_counts_and_review_criteria(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            tests = root / 'tests'
            tests.mkdir()
            (tests / '__init__.py').write_text('', encoding='utf-8')
            no_tests = delivery._unittest_receipt(root, root, 'a' * 40)
            (tests / 'test_skipped.py').write_text('\n'.join([
                'import unittest',
                'class OnlySkipped(unittest.TestCase):',
                '    @unittest.skip("fixture")',
                '    def test_skipped(self):',
                '        self.fail("must stay skipped")',
            ]), encoding='utf-8')
            skipped = delivery._unittest_receipt(root, root, 'b' * 40)
            (tests / 'test_skipped.py').unlink()
            (tests / 'test_failed.py').write_text('\n'.join([
                'import unittest',
                'class FailingCheck(unittest.TestCase):',
                '    def test_failed(self):',
                '        self.fail("fixture failure")',
            ]), encoding='utf-8')
            failed = delivery._unittest_receipt(root, root, 'c' * 40)

            task = dict(id='T1', title='Count checks', owner='agent-1', state='done', revision=1,
                        brief='Keep the count check.', evidence='The check was completed.', review='',
                        reason='', commit='b' * 40)
            review = session.review_receipt(
                root, task, 'accept', 'Reviewed the change.', 'reviewer',
                response={'criteria': [dict(id='C1', status='pass',
                                            evidence='Observed the expected count in the result.')]},
                expected=[dict(id='C1', text='Preserve the test count')], valid=True)
            data = dict(
                id='run-1', title='Result contract', status='active',
                tasks=[dict(task, review_result=review)],
                console={
                    'goal': 'Result contract',
                    'files': [],
                    'git': dict(root=str(root), branch='orqen/run-1', base='a' * 40, tip='b' * 40),
                    'verification': dict(tip='b' * 40, check='unittest', ok=False,
                                         verification=skipped),
                    'journal': [], 'applied': False, 'rollback': False, 'combined': [], 'mergeError': '',
                })

            view = delivery.view(data)
            report = console.report(data)

        self.assertEqual(no_tests['status'], 'no_tests')
        self.assertEqual(no_tests['counts']['tests_run'], 0)
        self.assertEqual(view['verification']['status'], 'skipped')
        self.assertFalse(view['verified'])
        self.assertIn('passed', report)
        self.assertIn('Preserve the test count', report)
        self.assertIn('Observed the expected count in the result.', report)
        self.assertIn('skipped', report)
        self.assertIn('tests run 1', report)
        self.assertIn('Baseline:', report)
        self.assertIn('not_run', report)
        self.assertEqual(failed['status'], 'failed')
        self.assertEqual(failed['counts']['failures'], 1)
