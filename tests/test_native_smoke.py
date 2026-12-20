"""Evidence parsing must not count skill names or failed reads as activation."""
import unittest
from smoke_native import inspect_events

class NativeEvidenceTests(unittest.TestCase):
    def test_self_report_is_insufficient(self):
        result=inspect_events([{"type":"item.completed","item":{"type":"agent_message","text":"Using Swarm"}}])
        self.assertEqual(result["activation"],"unobserved")

    def test_attempted_command_is_insufficient(self):
        result=inspect_events([{"type":"item.completed","item":{"type":"command_execution",
            "command":"Get-Content swarm/SKILL.md","aggregated_output":"Permission denied"}}])
        self.assertEqual(result["activation"],"unobserved")

    def test_failed_mcp_read_is_insufficient(self):
        result=inspect_events([{"type":"item.completed","item":{"type":"mcp_tool_call",
            "status":"failed","result":{"text":"name: swarm # Swarm V4 native preview"}}}])
        self.assertEqual(result["activation"],"unobserved")

    def test_actual_skill_output_counts(self):
        result=inspect_events([{"type":"item.completed","item":{"id":"read-1","type":"command_execution",
            "aggregated_output":"name: swarm\n# Swarm V4 native preview"}}])
        self.assertEqual(result["skill_read_evidence"],["read-1"])

    def test_panel_and_delegation_are_separate(self):
        result=inspect_events([
            {"type":"item.completed","item":{"type":"command_execution","command":"python console.py --launch"}},
            {"type":"item.completed","item":{"type":"tool_call","tool":"spawn_agent"}}])
        self.assertTrue(result["panel_launch_observed"])
        self.assertTrue(result["agent_spawn_observed"])

if __name__ == "__main__":
    unittest.main()
