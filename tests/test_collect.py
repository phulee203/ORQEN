import tempfile
from pathlib import Path
import unittest
from scripts.collect import collect

class CollectTests(unittest.TestCase):
    def test_collects_named_function_without_other_function(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"app.py").write_text("def total(values):\n    return sum(values)\n\ndef other():\n    return 99\n")
            result=collect(root,"Explain total in app.py")
            source=result["context"]["fragments"][0]["source"]
            self.assertIn("sum(values)",source)
            self.assertNotIn("def other",source)
            self.assertTrue(result["context"]["incomplete"])

    def test_missing_project_is_reported(self):
        with self.assertRaises(ValueError):
            collect(Path("Z:/orqen-nonexistent-fixture"),"Task")

if __name__=="__main__":
    unittest.main()
