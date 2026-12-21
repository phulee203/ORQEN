import unittest
from scripts.measurement import summarize, skill_reads, skill_read_evidence

class MeasurementTests(unittest.TestCase):
    def test_cached_input_is_not_added_twice(self):
        value=summarize([{"type":"turn.completed","usage":{"input_tokens":100,"cached_input_tokens":80,"output_tokens":10}}])
        self.assertEqual(value["recorded_total_tokens"],110)
        self.assertTrue(value["usage_complete"])
        self.assertIsNone(value["model_calls"])

    def test_missing_child_usage_is_incomplete(self):
        value=summarize([{"type":"item.completed","item":{"tool":"spawn_agent"}},
                        {"type":"turn.completed","usage":{"input_tokens":100,"cached_input_tokens":0,"output_tokens":10}}])
        self.assertFalse(value["usage_complete"])

    def test_missing_usage_is_not_zero(self):
        value=summarize([])
        self.assertFalse(value["usage_complete"])
        self.assertIsNone(value["recorded_total_tokens"])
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
        self.assertIsNone(value["model_calls"])
        self.assertIsNone(value["user_interventions"])

    def test_command_output_bytes_only_count_returned_output(self):
        output="result ✓\n"
        value=summarize([{"type":"item.completed","item":{"type":"command_execution","aggregated_output":output}}])
        self.assertEqual(value["completed_tool_calls"],1)
        self.assertEqual(value["command_output_bytes"],len(output.encode("utf-8")))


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

if __name__=="__main__":
    unittest.main()
