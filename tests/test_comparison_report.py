import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import comparison_report


class ComparisonReportTests(unittest.TestCase):
    def fixture(self, root, case, start, end):
        folder=root/case;folder.mkdir()
        manifest=dict(case=case,model='fixed',effort='low',variants=[dict(variant='old',commit='a'),dict(variant='new',commit='b')])
        (folder/'frozen-manifest.json').write_text(json.dumps(manifest))
        rows=[]
        for label,tokens in (('old',100),('new',80)):
            (folder/label).mkdir();(folder/label/'result.json').write_text(json.dumps(dict(usage={'outputTokens':10},turn_starts=1,retry=0)))
            rows.append(dict(variant=label,fresh_plus_output=tokens,accepted=True,usage_complete=True))
        snapshots=[dict(thread='host',task_id='same',stage=stage,usage=dict(recorded_new_input_plus_output=value))
                   for stage,value in (('execution-start',start),('execution-end',end))]
        (folder/'controller-usage.json').write_text(json.dumps(snapshots))
        return folder,dict(case=case,results=rows,saving_percent=20,recorded_pair_total=180)

    def test_shared_controller_counted_once_and_interval_is_separate(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);a,ar=self.fixture(root,'a',1000,1010);b,br=self.fixture(root,'b',1010,1030)
            with patch.object(comparison_report.paired_benchmark,'grade',side_effect=[ar,br]):
                with patch.object(comparison_report.task_cost,'report',return_value=dict(recorded_new_input_plus_output=5000,usage_complete=False)) as usage:
                    result=comparison_report.build([a,b],root/'report')
            self.assertEqual(usage.call_count,1)
            self.assertEqual(result['controller_observed_tokens'],5000)
            self.assertEqual(result['live_controller_observed_interval'],30)
            self.assertEqual(result['trial_tokens'],360)
            self.assertFalse(result['controller_complete'])
            self.assertFalse(result['general_savings_proven'])

    def test_duplicate_case_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);a,ar=self.fixture(root,'a',1,2)
            with patch.object(comparison_report.paired_benchmark,'grade',return_value=ar):
                with self.assertRaisesRegex(ValueError,'Duplicate'):comparison_report.build([a,a],root/'report')

    def test_catalog_or_failed_commands_do_not_prove_automatic_application(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);folder,report=self.fixture(root,'auto',1,2)
            manifest=json.loads((folder/'frozen-manifest.json').read_text());manifest['auto_activation']=True
            (folder/'frozen-manifest.json').write_text(json.dumps(manifest))
            event=dict(method='item/completed',params=dict(item=dict(type='commandExecution',command='read orqen/SKILL.md',aggregatedOutput='name: orqen\n# ORQEN',exitCode=1)))
            (folder/'new/events.jsonl').write_text(json.dumps(event)+'\n')
            with patch.object(comparison_report.paired_benchmark,'grade',return_value=report):
                with patch.object(comparison_report.task_cost,'report',return_value={}):
                    comparison_report.build([folder],root/'report')
            result=json.loads((root/'report/summary.json').read_text())
            self.assertFalse(result['cases'][0]['results'][1]['automatic_use_observed'])


if __name__=='__main__':unittest.main()
