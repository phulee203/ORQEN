import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from scripts.runtime_probe import sandbox

class RuntimeProbeTests(unittest.TestCase):
    def test_generated_probe_really_reads_writes_tests_and_cleans_up(self):
        import subprocess
        import sys
        run_local=subprocess.run
        with tempfile.TemporaryDirectory() as folder:
            def execute(command,**kwargs):
                self.assertEqual(command[1:4],['sandbox','-P',':workspace'])
                return run_local([sys.executable,'-c',command[-1]],cwd=folder,capture_output=True,text=True)
            with patch('scripts.runtime_probe.executable',return_value='codex'):
                with patch('scripts.runtime_probe.subprocess.run',side_effect=execute):
                    result=sandbox(workspace=folder)
            self.assertTrue(result['workspace_test_verified'])
            self.assertFalse(result['full_access_fallback'])
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_requires_successful_write_marker(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("scripts.runtime_probe.executable",return_value="codex"):
                with patch("scripts.runtime_probe.subprocess.run",return_value=SimpleNamespace(returncode=0,stdout="",stderr="")):
                    result=sandbox(workspace=folder)
                self.assertEqual(result["status"],"failed")
                with patch("scripts.runtime_probe.subprocess.run",return_value=SimpleNamespace(returncode=0,stdout="ORQEN_WORKSPACE_WRITE_OK\n",stderr="")) as run:
                    result=sandbox(workspace=folder)
            self.assertEqual(result["status"],"passed")
            self.assertTrue(result["workspace_write_verified"])
            self.assertIn("-P",run.call_args.args[0])
            self.assertIn("-c",run.call_args.args[0])

    def test_nonzero_result_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("scripts.runtime_probe.executable",return_value="codex"):
                with patch("scripts.runtime_probe.subprocess.run",return_value=SimpleNamespace(returncode=1,stdout="",stderr="blocked")):
                    result=sandbox(workspace=folder)
            self.assertEqual(result["status"],"failed")
            self.assertFalse(result["workspace_write_verified"])

    def test_missing_workspace_fails_before_subprocess(self):
        with tempfile.TemporaryDirectory() as folder:
            missing=Path(folder)/"missing"
            with patch("scripts.runtime_probe.executable",return_value="codex"):
                with patch("scripts.runtime_probe.subprocess.run") as run:
                    result=sandbox(workspace=missing)
        self.assertEqual(result["status"],"failed")
        run.assert_not_called()

if __name__=="__main__":
    unittest.main()
