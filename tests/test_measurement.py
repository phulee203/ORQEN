import unittest
from scripts.measurement import summarize, skill_reads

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


    def test_skill_reads_require_returned_source(self):
        attempted={"type":"item.completed","item":{"type":"command_execution",
                    "command":"Get-Content orqen/SKILL.md","aggregated_output":"Permission denied"}}
        actual={"type":"item.completed","item":{"type":"command_execution",
                "aggregated_output":"name: orqen\n# ORQEN"}}
        self.assertEqual(skill_reads([attempted]),[])
        self.assertEqual(skill_reads([actual]),["orqen"])

if __name__=="__main__":
    unittest.main()
