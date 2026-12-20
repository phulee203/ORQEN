from pathlib import Path
import tempfile
import unittest
from scripts.benchmark_corpus import prepare
from scripts.benchmark_plan import evaluate

class CorpusTests(unittest.TestCase):
    def test_full_shape_and_seed_behavior(self):
        source=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/"corpus"
            plan=prepare(source,root)
            self.assertEqual(len(plan["jobs"]),108)
            baseline=[job for job in plan["jobs"] if job["variant"]=="baseline"]
            self.assertEqual(sum(job["category"]=="coding" for job in baseline),24)
            self.assertEqual(sum(job["category"]=="negative" for job in baseline),12)
            self.assertEqual(sum(job["language"]=="vi" for job in baseline),18)
            checked=set()
            for job in baseline:
                if job["base_case"] in checked:
                    continue
                checked.add(job["base_case"])
                result=evaluate(job,root)
                self.assertEqual(result["status"]=="passed",job["category"]=="negative",(job["case"],result))

    def test_new_case_reference_fixes_pass(self):
        fixes={
            "rounding":{"invoice.py":"from decimal import Decimal, ROUND_HALF_UP\ndef total_amount(prices):\n    return sum((Decimal(str(p)) for p in prices),Decimal('0')).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)\n"},
            "docs":{"README.md":"# Demo\nVersion 2.0.0\nKeep this line.\n"},
            "counts":{"counts.py":"def counts(values):\n    result={}\n    for value in values:\n        if value is None: continue\n        value=value.strip().casefold()\n        if value: result[value]=result.get(value,0)+1\n    return result\n"},
            "js_ids":{"ids.js":"function uniqueById(values){const seen=new Set();return values.filter(v=>{if(seen.has(v.id))return false;seen.add(v.id);return true;});}module.exports={uniqueById};\n"},
            "js_limit":{"limit.js":"function parseLimit(text){if(typeof text!=='string'||!/^[0-9]+$/.test(text))return 20;const n=Number(text);return n>=1&&n<=100?n:20;}module.exports={parseLimit};\n"},
            "units":{"units.py":"def convert(cm):\n    if cm<0: raise ValueError()\n    return cm/100\n","report.py":"from units import convert\ndef report(cm): return f'{convert(cm):.2f} m'\n"}}
        source=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/"corpus"
            plan=prepare(source,root)
            for job in plan["jobs"]:
                if job["variant"]!="baseline" or job["language"]!="en" or job["base_case"] not in fixes:
                    continue
                for name,value in fixes[job["base_case"]].items():
                    (root/job["workspace"]/name).write_bytes(value.encode())
                result=evaluate(job,root)
                self.assertEqual(result["status"],"passed",(job["case"],result))

if __name__=="__main__":
    unittest.main()
