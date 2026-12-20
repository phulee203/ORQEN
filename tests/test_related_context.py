from pathlib import Path
import tempfile
import unittest
from scripts.related_context import hints

class RelatedTests(unittest.TestCase):
    def test_python_call_sites_exclude_strings(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"pricing.py").write_text("def subtotal(values): return sum(values)\n")
            (root/"receipt.py").write_text("from pricing import subtotal\nresult = subtotal([1])\ntext = 'subtotal([2])'\n")
            result=hints(root,"Fix subtotal in pricing.py")
            self.assertEqual(result["candidates"],[dict(path="receipt.py",line=2,symbol="subtotal",kind="candidate-call")])
            self.assertFalse(result["complete"])

    def test_unknown_scope_does_not_scan(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(hints(Path(folder),"General task")["candidates"],[])

if __name__=="__main__":
    unittest.main()
