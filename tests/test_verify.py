import sys
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts.verify import identifiers, verify, verify_many

class VerifyTests(unittest.TestCase):
    def test_project_and_check_ids_are_stable_and_distinct(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as other:
            command=[sys.executable,"-c","print('ok')"]
            project,check=identifiers(folder,command)
            self.assertEqual(len(project),24)
            self.assertEqual(len(check),24)
            self.assertEqual((project,check),identifiers(folder,command))
            self.assertNotEqual(project,identifiers(other,command)[0])
            self.assertNotEqual(check,identifiers(folder,command+["--different"])[1])

    def test_exit_status_and_scope(self):
        with tempfile.TemporaryDirectory() as folder:
            good=verify(folder,[sys.executable,"-c","print('ok')"])
            bad=verify(folder,[sys.executable,"-c","raise SystemExit(3)"])
            self.assertEqual(good["status"],"passed")
            self.assertEqual(len(good["project_id"]),24)
            self.assertEqual(len(good["check_id"]),24)
            self.assertEqual(bad["status"],"failed")
            self.assertEqual(bad["exit_code"],3)

    def test_output_is_bounded(self):
        with tempfile.TemporaryDirectory() as folder:
            result=verify(folder,[sys.executable,"-c","print('x'*20000)"])
            self.assertTrue(result["output_truncated"])
            self.assertEqual(result["output"],"")
            self.assertTrue(result["output_omitted"])
            self.assertEqual(result["output_bytes"],20000+len(os.linesep.encode("utf-8")))

    def test_failed_check_keeps_a_bounded_diagnostic_tail(self):
        with tempfile.TemporaryDirectory() as folder:
            command=[sys.executable,"-c","print('failure-start');print('x'*20000);raise SystemExit(2)"]
            result=verify(folder,command)
            self.assertEqual(result["status"],"failed")
            self.assertFalse(result["output_omitted"])
            self.assertTrue(result["output_truncated"])
            self.assertLessEqual(len(result["output"]),8192)


    def test_timeout_is_not_reported_as_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            result=verify(folder,[sys.executable,"-c","import time; time.sleep(5)"],timeout=0.1)
            self.assertEqual(result["status"],"timeout")
            self.assertNotEqual(result["exit_code"],0)

    def test_named_checks_run_as_one_compact_batch_and_keep_each_status(self):
        with tempfile.TemporaryDirectory() as folder:
            checks={
                "lint":[sys.executable,"-c","print('ok')"],
                "unit":[sys.executable,"-c","print('unit failure');print('x'*12000);raise SystemExit(2)"],
                "types":[sys.executable,"-c","print('type failure');print('y'*12000);raise SystemExit(3)"],
            }
            result=verify_many(folder,checks)
            self.assertEqual(result["status"],"failed")
            self.assertEqual(result["counts"]["statuses"],{"failed":2,"passed":1})
            rows=result["checks"]
            self.assertEqual([row["name"] for row in rows],["lint","unit","types"])
            self.assertEqual(rows[0]["receipt"]["output"],"")
            self.assertEqual(rows[1]["receipt"]["status"],"failed")
            self.assertLessEqual(sum(len(row["receipt"]["output"]) for row in rows),8192)

    def test_verify_all_cli_runs_every_saved_profile_check(self):
        import io
        import json
        from contextlib import redirect_stdout
        from scripts import orqen
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            checks={
                "lint":[sys.executable,"-c","print('ok')"],
                "unit":[sys.executable,"-c","print('passed');raise SystemExit(0)"],
            }
            (root/".orqen.json").write_text(json.dumps({"version":1,"checks":checks}),encoding="utf-8")
            output=io.StringIO()
            with patch("sys.argv",["orqen","verify","--all","--workspace",str(root)]):
                with patch.object(orqen.local_history,"append"):
                    with redirect_stdout(output):
                        code=orqen.main()
            self.assertEqual(code,0)
            result=json.loads(output.getvalue())
            self.assertEqual(result["counts"]["checks"],2)
            self.assertEqual(result["status"],"passed")
            self.assertTrue(all(row["receipt"]["status"]=="passed" for row in result["checks"]))

if __name__=="__main__":
    unittest.main()
