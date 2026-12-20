from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from scripts.benchmark_plan import prepare, evaluate

class BenchmarkPlanTests(unittest.TestCase):
    def test_variants_start_identical_and_oracles_reject_seeds(self):
        source=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/"screening"
            plan=prepare(source,root)
            self.assertEqual(len(plan["jobs"]),18)
            self.assertEqual(plan["model_runs_started"],0)
            for case in {row["case"] for row in plan["jobs"]}:
                jobs=[row for row in plan["jobs"] if row["case"]==case]
                self.assertEqual(jobs[0]["source_hashes"],jobs[1]["source_hashes"])
                self.assertEqual(jobs[1]["source_hashes"],jobs[2]["source_hashes"])
                result=subprocess.run([sys.executable,"-B","-c",(root/jobs[0]["oracle"]).read_text()],
                    cwd=root/jobs[0]["workspace"],capture_output=True,timeout=30)
                self.assertNotEqual(result.returncode,0,case)


    def test_green_references_pass_without_mutating_candidates(self):
        reference={
          "bug":{"pricing.py":"def subtotal(units, price): return units * price\n"},
          "pagination":{"pagination.py":"def page(items, offset, limit):\n    if offset < 0 or limit < 0: raise ValueError()\n    return items[offset:offset+limit]\n"},
          "config":{"config.py":"def timeout(env):\n    value=env.get('TIMEOUT','30')\n    if not isinstance(value,str) or not value.isdecimal(): return 30\n    number=int(value)\n    return number if 1 <= number <= 300 else 30\n"},
          "cart":{"pricing.py":"def total(items):\n    if any(q < 0 or p < 0 for q,p in items): raise ValueError()\n    return sum(q*p for q,p in items)\n",
                  "receipt.py":"from pricing import total\ndef receipt(items, currency='USD'): return f'{total(items):.2f} {currency}'\n"},
          "dedupe":{"dedupe.py":"def unique(values):\n    out=[]\n    for value in values:\n        if value not in out: out.append(value)\n    return out\n"},
          "tests":{"test_slug.py":"import unittest\nfrom slug import slug\nclass SlugTest(unittest.TestCase):\n    def test_empty(self): self.assertEqual(slug(''),'')\n    def test_spaces(self): self.assertEqual(slug(' a  b '),'a-b')\n    def test_case(self): self.assertEqual(slug('A B'),'a-b')\n    def test_normal(self): self.assertEqual(slug('a-b'),'a-b')\n"}}
        source=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/"screening"
            plan=prepare(source,root)
            for job in [row for row in plan["jobs"] if row["variant"]=="baseline"]:
                workspace=root/job["workspace"]
                for name,value in reference[job["case"]].items():
                    (workspace/name).write_text(value)
                before={name:(workspace/name).read_bytes() for name in job["source_hashes"]}
                result=evaluate(job,root)
                self.assertEqual(result["status"],"passed",(job["case"],result))
                self.assertEqual(before,{name:(workspace/name).read_bytes() for name in before})

if __name__=="__main__":
    unittest.main()
