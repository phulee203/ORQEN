import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import offline


class OfflineTests(unittest.TestCase):
    def test_resume_keeps_historical_evidence_without_rerun(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'source';root.mkdir();(root/'SKILL.md').write_text('skill')
            out=Path(temp)/'run'
            with patch.object(offline,'plan',return_value=[('check',['python','test.py'])]):
                with patch.object(offline.verify,'verify',return_value=dict(status='passed',counts={'tests_run':1})) as check:
                    first=offline.run(root,out)
                    second=offline.run(root,out,resume=True)
            self.assertEqual(check.call_count,1)
            self.assertTrue(first['current_verification'])
            self.assertFalse(second['current_verification'])
            self.assertTrue(second['steps'][0]['historical'])
            self.assertTrue((out/'REPORT.md').is_file())

    def test_changed_inputs_failures_and_ownership_do_not_retry(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'source';root.mkdir();(root/'SKILL.md').write_text('old')
            out=Path(temp)/'run'
            with patch.object(offline,'plan',return_value=[('check',['python'])]):
                with patch.object(offline.verify,'verify',return_value=dict(status='failed',output='failure')) as check:
                    self.assertEqual(offline.run(root,out)['status'],'incomplete')
                    with self.assertRaisesRegex(ValueError,'diagnosis'):offline.run(root,out,resume=True)
                    (root/'SKILL.md').write_text('new')
                    with self.assertRaisesRegex(ValueError,'Inputs changed'):offline.run(root,out,resume=True)
                self.assertEqual(check.call_count,1)
                (out/'owner.lock').write_text('123')
                with self.assertRaisesRegex(ValueError,'ownership'):offline.run(root,out,resume=True)

    def test_no_tests_does_not_pass_and_output_must_be_external(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'source';root.mkdir()
            with self.assertRaisesRegex(ValueError,'outside'):offline.run(root,root/'run')
            with patch.object(offline,'plan',return_value=[('empty',['python'])]):
                with patch.object(offline.verify,'verify',return_value=dict(status='no_tests')):
                    self.assertEqual(offline.run(root,Path(temp)/'run')['status'],'incomplete')

    def test_explicit_retry_preserves_failure_and_only_runs_unresolved_step(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'source';root.mkdir();out=Path(temp)/'run'
            with patch.object(offline,'plan',return_value=[('first',['a']),('second',['b'])]):
                with patch.object(offline.verify,'verify',side_effect=[dict(status='passed'),dict(status='timeout'),dict(status='passed')]) as check:
                    self.assertEqual(offline.run(root,out)['status'],'incomplete')
                    self.assertEqual(offline.inspect(out)['ownership'],'unlocked')
                    self.assertEqual(offline.run(root,out,resume=True,retry_step='second')['status'],'passed')
                    self.assertEqual(check.call_count,3)
            state=json.loads((out/'checkpoint.json').read_text())
            self.assertEqual(state['steps'][1]['previous_attempts'][0]['status'],'timeout')


if __name__=='__main__':unittest.main()
