import json
import tempfile
import unittest
from pathlib import Path
from scripts.benchmark_report import report

class BenchmarkReportTests(unittest.TestCase):
    def test_reports_observed_metrics_and_preserves_unknowns(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            records=[]
            for index,variant in enumerate(("baseline","v4","v5")):
                events=root/f"{index}.jsonl"
                rows=[
                    {"type":"item.completed","item":{"type":"tool_call","tool":"exec_command"}},
                    {"type":"item.completed","item":{"type":"agent_message","text":"ok"}},
                    {"type":"turn.completed","usage":{"input_tokens":10,"cached_input_tokens":3,"output_tokens":2}},
                ]
                events.write_text("".join(json.dumps(row)+"\n" for row in rows),encoding="utf-8")
                check=root/f"{index}.check.json"
                check.write_text(json.dumps({"status":"passed","exit_code":0}),encoding="utf-8")
                records.append(dict(case="bug",variant=variant,events=events.name,check_receipt=check.name,
                                    elapsed_seconds=1.5,event_log_bytes=events.stat().st_size,stderr_bytes=0,
                                    activation=dict(expected="orqen",observed=[],observation_complete=False,matches=None)))
            result=report(records,root)["variants"]
            for variant in ("baseline","v4","v5"):
                row=result[variant]
                self.assertEqual(row["completed_turns"],1)
                self.assertEqual(row["completed_tool_calls"],1)
                self.assertEqual(row["agent_message_bytes"],2)
                self.assertIsNone(row["command_output_bytes"])
                self.assertEqual(row["check_status_counts"],{"passed":1})
                self.assertFalse(row["skill_read_telemetry_complete"])
                self.assertEqual(row["skill_read_counts"]["unknown"],1)
                self.assertEqual(row["elapsed_seconds_median"],1.5)
                self.assertIsNone(row["model_calls"])
                self.assertIsNone(row["user_interventions"])

if __name__=="__main__":
    unittest.main()
