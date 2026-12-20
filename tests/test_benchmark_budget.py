import json
from pathlib import Path
import tempfile
import unittest
from scripts.benchmark_budget import initialize,remaining,reserve
from scripts.measurement import execution_failures

class BudgetTests(unittest.TestCase):
    def test_imports_prior_sessions_once_without_resetting(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"budget.json"
            prior=[{"case":"bug","variant":"baseline","state":"failed"},
                   {"case":"unknown","variant":"unknown","state":"reserved"}]
            result=initialize(path,5,prior)
            self.assertEqual(result["remaining"],3)
            self.assertEqual(remaining(path),3)
            with self.assertRaisesRegex(ValueError,"already exists"):
                initialize(path,5,[])

    def test_counts_prior_reservations(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"budget.json"
            path.write_text(json.dumps({"maximum_sessions":2,"sessions":[{"number":1}]}))
            self.assertEqual(reserve(path,"bug","v5"),2)
            with self.assertRaises(ValueError):
                reserve(path,"bug","v5")

    def test_failed_start_is_distinct_from_test_failure(self):
        blocked=[{"type":"item.completed","item":{"type":"command_execution","status":"failed","exit_code":None}}]
        test=[{"type":"item.completed","item":{"type":"command_execution","status":"completed","exit_code":1}}]
        self.assertTrue(execution_failures(blocked))
        self.assertFalse(execution_failures(test))

if __name__=="__main__":
    unittest.main()
