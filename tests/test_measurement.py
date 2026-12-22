import unittest
from scripts.measurement import summarize, skill_reads, skill_read_evidence

class MeasurementTests(unittest.TestCase):
    def test_cached_input_is_not_added_twice(self):
        value=summarize([{"type":"turn.completed","usage":{"input_tokens":100,"cached_input_tokens":80,"output_tokens":10}}])
        self.assertEqual(value["recorded_total_tokens"],110)
        self.assertEqual(value["uncached_input_tokens"],20)
        self.assertEqual(value["cached_input_tokens"],80)
        self.assertEqual(value["output_tokens"],10)
        self.assertTrue(value["usage_complete"])
        self.assertIsNone(value["tool_output_bytes_complete"])
        self.assertIsNone(value["model_calls"])

    def test_missing_child_usage_is_incomplete(self):
        value=summarize([{"type":"item.completed","item":{"tool":"spawn_agent"}},
                        {"type":"turn.completed","usage":{"input_tokens":100,"cached_input_tokens":0,"output_tokens":10}}])
        self.assertFalse(value["usage_complete"])

    def test_missing_usage_is_not_zero(self):
        value=summarize([])
        self.assertFalse(value["usage_complete"])
        self.assertIsNone(value["recorded_total_tokens"])
        self.assertIsNone(value["uncached_input_tokens"])
        self.assertIsNone(value["model_calls"])
        self.assertIsNone(value["user_interventions"])

    def test_cli_event_telemetry_counts_turns_tools_and_agent_text(self):
        text="done ✓"
        rows=[
            {"type":"item.completed","item":{"type":"tool_call","tool":"exec_command"}},
            {"type":"item.completed","item":{"type":"agent_message","text":text}},
            {"type":"turn.completed","usage":{"input_tokens":20,"cached_input_tokens":5,"output_tokens":3}},
        ]
        value=summarize(rows)
        self.assertEqual(value["completed_turns"],1)
        self.assertEqual(value["completed_tool_calls"],1)
        self.assertEqual(value["agent_message_bytes"],len(text.encode("utf-8")))
        self.assertIsNone(value["command_output_bytes"])
        self.assertFalse(value["tool_output_bytes_complete"])
        self.assertIsNone(value["model_calls"])
        self.assertIsNone(value["user_interventions"])

    def test_command_output_bytes_only_count_returned_output(self):
        output="result ✓\n"
        value=summarize([{"type":"item.completed","item":{"type":"command_execution","aggregated_output":output}}])
        self.assertEqual(value["completed_tool_calls"],1)
        self.assertEqual(value["command_output_bytes"],len(output.encode("utf-8")))
        self.assertTrue(value["tool_output_bytes_complete"])


    def test_skill_reads_require_returned_source(self):
        attempted={"type":"item.completed","item":{"type":"command_execution",
                    "command":"Get-Content orqen/SKILL.md","aggregated_output":"Permission denied"}}
        actual={"type":"item.completed","item":{"type":"command_execution",
                "aggregated_output":"name: orqen\n# ORQEN"}}
        self.assertEqual(skill_reads([attempted]),[])
        self.assertEqual(skill_reads([actual]),["orqen"])
        self.assertEqual(skill_read_evidence([actual]),dict(observed=["orqen"],complete=True))

    def test_opaque_tool_call_leaves_skill_activation_unknown(self):
        rows=[
            {"type":"item.completed","item":{"type":"tool_call","tool":"exec_command"}},
            {"type":"turn.completed","usage":{"input_tokens":1,"cached_input_tokens":0,"output_tokens":1}},
        ]
        self.assertEqual(skill_read_evidence(rows),dict(observed=[],complete=False))

    def test_event_and_turn_ids_are_deduplicated(self):
        rows=[
            {"type":"item.completed","id":"tool-1","item":{"type":"tool_call","tool":"exec_command"}},
            {"type":"item.completed","id":"tool-1","item":{"type":"tool_call","tool":"exec_command"}},
            {"type":"turn.completed","id":"event-1","turn_id":"turn-1","usage":{"input_tokens":10,"cached_input_tokens":3,"output_tokens":2}},
            {"type":"turn.completed","id":"event-2","turn_id":"turn-1","usage":{"input_tokens":10,"cached_input_tokens":3,"output_tokens":2}},
        ]
        value=summarize(rows)
        self.assertEqual(value["completed_tool_calls"],1)
        self.assertEqual(value["completed_turns"],1)
        self.assertEqual(value["recorded_total_tokens"],12)
        self.assertEqual(value["duplicate_event_ids"],2)

    def test_missing_cached_usage_stays_unknown(self):
        value=summarize([{"type":"turn.completed","usage":{"input_tokens":10,"output_tokens":2}}])
        self.assertFalse(value["usage_complete"])
        self.assertIsNone(value["uncached_input_tokens"])
        self.assertIsNone(value["recorded_total_tokens"])
        self.assertEqual(value["missing_usage_fields"],["cached_input_tokens"])

    def test_parent_and_worker_usage_are_not_added_when_scope_is_unknown(self):
        rows=[
            {"type":"item.completed","item":{"type":"collab_agent_spawn"}},
            {"type":"turn.completed","turn_id":"parent","usage":{"input_tokens":100,"cached_input_tokens":20,"output_tokens":10}},
            {"type":"turn.completed","turn_id":"worker","worker_id":"worker-1",
             "usage":{"input_tokens":50,"cached_input_tokens":5,"output_tokens":2}},
        ]
        value=summarize(rows)
        self.assertEqual(value["parent_recorded_total_tokens"],110)
        self.assertEqual(value["recorded_worker_usage"]["input_tokens"],50)
        self.assertIsNone(value["recorded_total_tokens"])
        self.assertIsNone(value["usage_includes_worker_tokens"])
        self.assertFalse(value["usage_complete"])

    def test_read_repeats_and_mcp_bytes_are_counted_without_paths(self):
        command="Get-Content -LiteralPath 'logs/run.log'; Get-Content -LiteralPath 'src/app.py'; Get-Content -LiteralPath 'logs/run.log'"
        mcp="done ✓"
        rows=[
            {"type":"item.completed","item":{"type":"command_execution","command":command,"aggregated_output":"ok ✓"}},
            {"type":"item.completed","item":{"type":"mcp_tool_call","status":"completed","result":mcp}},
        ]
        value=summarize(rows)
        self.assertEqual(value["command_execution_calls"],1)
        self.assertEqual(value["get_content_calls"],3)
        self.assertEqual(value["unique_files_read"],2)
        self.assertEqual(value["repeated_file_reads"],1)
        self.assertEqual(value["log_read_calls"],2)
        self.assertEqual(value["potential_log_polls"],1)
        self.assertEqual(value["subcommand_segments"],3)
        self.assertTrue(value["subcommand_segments_complete"])
        self.assertEqual(value["mcp_result_payload_bytes"],len(mcp.encode("utf-8")))
        self.assertEqual(value["returned_tool_output_bytes"],len("ok ✓".encode("utf-8"))+len(mcp.encode("utf-8")))

    def test_shell_subcommands_ignore_separators_inside_quotes(self):
        rows=[{"type":"item.completed","item":{"type":"command_execution",
                "command":["pwsh","-Command","Write-Output 'a; b'; Get-Content -LiteralPath 'x.log'"],
                "aggregated_output":"ok"}}]
        value=summarize(rows)
        self.assertEqual(value["command_execution_calls"],1)
        self.assertEqual(value["subcommand_segments"],2)

    def test_read_count_can_be_known_while_file_identity_is_unknown(self):
        value=summarize([{"type":"item.completed","item":{"type":"command_execution",
                          "command":"Get-Content file.log","aggregated_output":""}}])
        self.assertEqual(value["get_content_calls"],1)
        self.assertFalse(value["read_telemetry_complete"])
        self.assertIsNone(value["unique_files_read"])

    def test_per_turn_reset_values_are_summed_as_independent_turns(self):
        rows=[{"type":"turn.completed","turn_id":"one","usage":{"input_tokens":100,"cached_input_tokens":0,"output_tokens":10}},
              {"type":"turn.completed","turn_id":"two","usage":{"input_tokens":15,"cached_input_tokens":0,"output_tokens":2}}]
        self.assertEqual(summarize(rows)["recorded_total_tokens"],127)

if __name__=="__main__":
    unittest.main()
