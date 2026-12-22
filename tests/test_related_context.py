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

    def test_returns_test_paths_without_loading_typescript_tests(self):
        from unittest.mock import patch
        from scripts import related_context
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"src").mkdir()
            (root/"tests").mkdir()
            (root/"src"/"pricing.tsx").write_text("export function total() { return 1; }\n")
            (root/"src"/"pricing.test.tsx").write_text("test('total', () => {});\n")
            (root/"tests"/"pricing.spec.tsx").write_text("test('total', () => {});\n")
            reader=related_context.edits.read_text
            def forbid_tests(path,info):
                if path.name.endswith((".test.tsx",".spec.tsx")):
                    raise AssertionError("Lazy test hints must not load test source.")
                return reader(path,info)
            with patch.object(related_context.edits,"read_text",side_effect=forbid_tests):
                result=hints(root,"Inspect total in src/pricing.tsx")
            self.assertEqual(result["test_candidates"],["src/pricing.test.tsx","tests/pricing.spec.tsx"])
            self.assertEqual(result["candidates"],[])

    def test_test_candidate_names_cover_supported_source_extensions(self):
        from unittest.mock import patch
        from scripts import related_context
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            cases={
                "src/calc.py":"tests/test_calc.py",
                "src/calc.js":"tests/calc.test.js",
                "src/calc.jsx":"tests/calc.spec.jsx",
                "src/calc.ts":"tests/calc.test.ts",
                "src/calc.tsx":"tests/calc.spec.tsx",
            }
            for source,test in cases.items():
                source_path=root/source
                test_path=root/test
                source_path.parent.mkdir(parents=True,exist_ok=True)
                test_path.parent.mkdir(parents=True,exist_ok=True)
                source_path.write_text("source fixture\n")
                test_path.write_text("test fixture\n")
                with patch.object(related_context.edits,"read_text",side_effect=AssertionError("Test candidates must be lazy.")):
                    found=related_context._test_candidates(root,f"Inspect {source}",8)
                self.assertIn(test,found,source)

    def test_typescript_call_sites_ignore_comments_and_strings(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"src").mkdir()
            (root/"src"/"pricing.ts").write_text(
                "export function subtotal(values: number[]): number { return values.reduce((a,b) => a+b,0); }\n")
            (root/"src"/"app.ts").write_text(
                "import { subtotal } from './pricing';\n"
                "const result = subtotal([1, 2]);\n"
                "const note = 'subtotal([3])';\n"
                "// subtotal([4])\n")
            result=hints(root,"Inspect subtotal in src/pricing.ts")
            self.assertEqual(result["candidates"],[
                dict(path="src/app.ts",line=2,symbol="subtotal",kind="candidate-call")])

if __name__=="__main__":
    unittest.main()
