import sys
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import verify as verify_module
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

    def test_failed_check_keeps_a_salient_middle_diagnostic(self):
        with tempfile.TemporaryDirectory() as folder:
            command=[sys.executable,"-c",(
                "print('opening log');print('x'*12000);"
                "print('MIDDLE FAILURE: assertion details');print('y'*12000);"
                "raise SystemExit(2)")]
            result=verify(folder,command)
            self.assertEqual(result["status"],"failed")
            self.assertIn("MIDDLE FAILURE",result["output"])
            self.assertLessEqual(len(result["output"].encode("utf-8")),8192)

    def test_capture_detects_sensitive_output_across_chunks(self):
        capture=verify_module._OutputCapture()
        capture.feed(b"prefix api_")
        capture.feed(b"key=secret-value\n")
        self.assertTrue(capture.sensitive)

    def test_test_status_uses_the_log_tail_not_the_compact_display_sample(self):
        with tempfile.TemporaryDirectory() as folder:
            script=("print('x'*12000);"
                    "print('Ran 2 tests in 0.001s');"
                    "print('OK (skipped=2)');"
                    "print('y'*3000)")
            result=verify(folder,[sys.executable,"-c",script,"unittest"])
            self.assertEqual(result["status"],"skipped")
            self.assertEqual(result["counts"]["tests_skipped"],2)

    def test_distinct_middle_errors_are_retained_once(self):
        capture=verify_module._OutputCapture()
        raw=(b'x'*12000+b'\nAssertionError: FIRST at app.py:2\n'
             +b'y'*12000+b'\nTypeError: SECOND at app.ts:4\n'+b'z'*12000)
        for start in range(0,len(raw),4096):
            capture.feed(raw[start:start+4096])
        output=capture.render()
        self.assertEqual(output.count(b'FIRST at app.py:2'),1)
        self.assertEqual(output.count(b'SECOND at app.ts:4'),1)
        self.assertLessEqual(len(output),8192)

    def test_diagnostic_quota_is_reported(self):
        capture=verify_module._OutputCapture()
        for index in range(6):
            raw=b'x'*12000+f'\nError: distinct-{index}\n'.encode()+b'y'*12000
            for start in range(0,len(raw),4096):
                capture.feed(raw[start:start+4096])
        self.assertTrue(capture.diagnostics_limited)
        self.assertIn(b'distinct-0',capture.render())
        self.assertLessEqual(len(capture.render()),8192)

    def test_sensitive_value_split_across_reads_withholds_failure_output(self):
        with tempfile.TemporaryDirectory() as folder:
            command=[sys.executable,'-c',(
                "import sys;sys.stdout.buffer.write(b'x'*4092+b'\\npas'+"
                "b'sword=fixture-only\\n'+b'y'*12000);raise SystemExit(2)")]
            result=verify(folder,command)
            self.assertEqual(result['status'],'failed')
            self.assertIn('withheld',result['output'])
            self.assertNotIn('fixture-only',result['output'])

    def test_capture_failure_is_unverified(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(verify_module._OutputCapture,'feed',side_effect=OSError('fixture')):
                result=verify(folder,[sys.executable,'-c',"print('ok')"])
            self.assertEqual(result['status'],'unverified')
            self.assertFalse(result['output_complete'])

    def test_batch_budget_is_measured_in_utf8_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            checks={
                "one":[sys.executable,"-c","import sys;sys.stdout.buffer.write(('Error: first '+chr(0x1f600)*6000).encode('utf-8'));raise SystemExit(2)"],
                "two":[sys.executable,"-c","import sys;sys.stdout.buffer.write(('Error: second '+chr(0x1f680)*6000).encode('utf-8'));raise SystemExit(3)"],
            }
            result=verify_many(folder,checks)
            total=sum(len(row["receipt"]["output"].encode("utf-8")) for row in result["checks"])
            self.assertLessEqual(total,8192)
            for label,row in zip(('first','second'),result['checks']):
                self.assertIn(label,row['receipt']['output'])
                self.assertNotIn(chr(0xfffd),row['receipt']['output'])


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
            joined="\n".join(row["receipt"]["output"] for row in rows)
            self.assertIn("unit failure",joined)
            self.assertIn("type failure",joined)
            self.assertLessEqual(sum(len(row["receipt"]["output"].encode("utf-8")) for row in rows),8192)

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
