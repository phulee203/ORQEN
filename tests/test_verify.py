import sys
import tempfile
import unittest
from scripts.verify import verify

class VerifyTests(unittest.TestCase):
    def test_exit_status_and_scope(self):
        with tempfile.TemporaryDirectory() as folder:
            good=verify(folder,[sys.executable,"-c","print('ok')"])
            bad=verify(folder,[sys.executable,"-c","raise SystemExit(3)"])
            self.assertEqual(good["status"],"passed")
            self.assertEqual(bad["status"],"failed")
            self.assertEqual(bad["exit_code"],3)

    def test_output_is_bounded(self):
        with tempfile.TemporaryDirectory() as folder:
            result=verify(folder,[sys.executable,"-c","print('x'*20000)"])
            self.assertTrue(result["output_truncated"])
            self.assertLessEqual(len(result["output"]),8192)


    def test_timeout_is_not_reported_as_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            result=verify(folder,[sys.executable,"-c","import time; time.sleep(5)"],timeout=0.1)
            self.assertEqual(result["status"],"timeout")
            self.assertNotEqual(result["exit_code"],0)

if __name__=="__main__":
    unittest.main()
