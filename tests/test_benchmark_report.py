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
                self.assertEqual(row["input_tokens"],10)
                self.assertEqual(row["cached_input_tokens"],3)
                self.assertEqual(row["uncached_input_tokens"],7)
                self.assertEqual(row["output_tokens"],2)
                self.assertEqual(row["retry_attempts"],0)
                self.assertIsNone(row["subcommand_calls"])
                self.assertEqual(row["agent_message_bytes"],2)
                self.assertIsNone(row["command_output_bytes"])
                self.assertEqual(row["check_status_counts"],{"passed":1})
                self.assertFalse(row["skill_read_telemetry_complete"])
                self.assertEqual(row["skill_read_counts"]["unknown"],1)
                self.assertEqual(row["elapsed_seconds_median"],1.5)
                self.assertIsNone(row["model_calls"])
                self.assertIsNone(row["user_interventions"])

    def test_worker_usage_remains_separate_when_inclusion_is_unknown(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            records=[]
            for index,variant in enumerate(("baseline","v4","v5")):
                events=root/f"worker-{index}.jsonl"
                rows=[
                    {"type":"item.completed","item":{"type":"collab_agent_spawn"}},
                    {"type":"turn.completed","turn_id":"parent","usage":{"input_tokens":100,"cached_input_tokens":20,"output_tokens":10}},
                    {"type":"turn.completed","turn_id":"worker","worker_id":"w1",
                     "usage":{"input_tokens":50,"cached_input_tokens":5,"output_tokens":2}},
                ]
                events.write_text("".join(json.dumps(row)+"\n" for row in rows),encoding="utf-8")
                check=root/f"worker-{index}.check.json"
                check.write_text(json.dumps({"status":"passed","exit_code":0}),encoding="utf-8")
                records.append(dict(case="worker",variant=variant,events=events.name,check_receipt=check.name))
            result=report(records,root)["variants"]
            for row in result.values():
                self.assertFalse(row["usage_complete"])
                self.assertIsNone(row["total_tokens"])
                self.assertEqual(row["worker_recorded_turns"],1)
                self.assertEqual(row["worker_usage_unknown_attempts"],1)

    def test_report_aggregates_observed_exec_subcommands_and_repeat_reads(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            records=[]
            for index,variant in enumerate(("baseline","v4","v5")):
                events=root/f"reads-{index}.jsonl"
                rows=[
                    {"type":"item.completed","item":{"type":"command_execution",
                     "command":"Get-Content -LiteralPath 'logs/check.log'; Get-Content -LiteralPath 'logs/check.log'",
                     "aggregated_output":"ok"}},
                    {"type":"turn.completed","turn_id":"turn-1",
                     "usage":{"input_tokens":12,"cached_input_tokens":2,"output_tokens":3}},
                ]
                events.write_text("".join(json.dumps(row)+"\n" for row in rows),encoding="utf-8")
                check=root/f"reads-{index}.check.json"
                check.write_text(json.dumps({"status":"passed","exit_code":0}),encoding="utf-8")
                records.append(dict(case="read",variant=variant,events=events.name,check_receipt=check.name))
            result=report(records,root)["variants"]
            for row in result.values():
                self.assertEqual(row["command_execution_calls"],1)
                self.assertEqual(row["subcommand_segments"],2)
                self.assertEqual(row["repeated_file_reads"],1)
                self.assertEqual(row["log_read_calls"],2)
                self.assertEqual(row["potential_log_polls"],1)
                self.assertEqual(row["returned_tool_output_bytes"],2)

if __name__=="__main__":
    unittest.main()
