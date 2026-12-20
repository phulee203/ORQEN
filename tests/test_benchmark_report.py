import json
from pathlib import Path
import tempfile
import unittest
from scripts.benchmark_report import report

class BenchmarkReportTests(unittest.TestCase):
    def test_failed_attempt_cost_is_retained(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            rows=[]
            for variant in ("baseline","v4","v5"):
                for index in range(2):
                    stem=variant+str(index)
                    (root/(stem+".jsonl")).write_text(json.dumps({"type":"turn.completed","usage":{"input_tokens":100,"cached_input_tokens":50,"output_tokens":10}}))
                    (root/(stem+".check")).write_text(json.dumps({"status":"passed" if index else "failed","exit_code":0 if index else 1}))
                    rows.append(dict(case="bug",variant=variant,events=stem+".jsonl",check_receipt=stem+".check"))
            result=report(rows,root)
            self.assertEqual(result["variants"]["v5"]["total_tokens"],220)
            self.assertEqual(result["variants"]["v5"]["tokens_per_accepted"],220)

    def test_unmatched_cases_are_rejected(self):
        with self.assertRaises(ValueError):
            report([],Path("."))
if __name__=="__main__":
    unittest.main()
