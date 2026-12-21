import unittest
from unittest.mock import patch
from scripts.benchmark_run import execute
from scripts.benchmark_profiles import profile_digest

class BenchmarkRunTests(unittest.TestCase):
    def test_no_live_flag_never_starts_process(self):
        with patch("subprocess.Popen",side_effect=AssertionError("Model process")):
            with self.assertRaises(ValueError):
                execute("missing","missing","missing")

    def test_invalid_budget_never_starts_process(self):
        with patch("subprocess.Popen",side_effect=AssertionError("Model process")):
            with self.assertRaises(ValueError):
                execute("missing","missing","missing",live=True,max_jobs=325)

    def fixtures(self,folder):
        import hashlib,json
        from pathlib import Path
        root=Path(folder)
        (root/"budget.json").write_text(json.dumps({"maximum_sessions":18,"sessions":[]}))
        jobs=[]
        (root/"oracle.py").write_text("pass")
        oracle_hash=hashlib.sha256((root/"oracle.py").read_bytes()).hexdigest()
        entries={}
        for variant in ("baseline","v4","v5"):
            workspace=root/"projects"/variant
            workspace.mkdir(parents=True)
            (workspace/"a.py").write_text("VALUE=1")
            home=root/"profiles"/variant
            home.mkdir(parents=True)
            (home/"config.toml").write_text('model="fixture"')
            entries[variant]=dict(profile="profiles/"+variant,configuration_sha256=profile_digest(home),approval_policy='never',default_permissions=':workspace',workspace_write_policy_observed=True)
            jobs.append(dict(case="bug",variant=variant,oracle="oracle.py",oracle_sha256=oracle_hash,workspace="projects/"+variant,prompt="Fix a.py",
                             source_hashes={"a.py":hashlib.sha256((workspace/"a.py").read_bytes()).hexdigest()}))
        plan=root/"plan.json"
        profiles=root/"profiles.json"
        plan.write_text(json.dumps({"jobs":jobs}))
        profiles.write_text(json.dumps({"offline_prompt_isolation_passed":True,"profiles":entries}))
        return plan,profiles,root/"results"

    def test_failed_sandbox_prevents_model_process(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            plan,profiles,out=self.fixtures(folder)
            with patch("scripts.benchmark_run.runtime_probe.sandbox",return_value={"status":"failed"}):
                with patch("subprocess.Popen",side_effect=AssertionError("Model started")):
                    with self.assertRaises(ValueError):
                        execute(plan,profiles,out,live=True,budget_ledger=plan.parent/"budget.json")

    def test_status_only_sandbox_probe_does_not_allow_model(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            plan,profiles,out=self.fixtures(folder)
            with patch("scripts.benchmark_run.runtime_probe.sandbox",return_value={"status":"passed"}):
                with patch("subprocess.Popen",side_effect=AssertionError("Model started")):
                    with self.assertRaises(ValueError):
                        execute(plan,profiles,out,live=True,budget_ledger=plan.parent/"budget.json")

    def test_insufficient_budget_prevents_partial_plan(self):
        import json,tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            plan,profiles,out=self.fixtures(folder)
            ledger=plan.parent/"budget.json"
            ledger.write_text(json.dumps({"maximum_sessions":2,"sessions":[]}))
            with patch("scripts.benchmark_run.runtime_probe.sandbox",side_effect=AssertionError("Preflight should stop first")):
                with patch("subprocess.Popen",side_effect=AssertionError("Model started")):
                    with self.assertRaisesRegex(ValueError,"complete plan needs 3 sessions"):
                        execute(plan,profiles,out,live=True,budget_ledger=ledger)

    def test_process_launch_failure_is_recorded_and_stops(self):
        import json,tempfile
        from scripts.benchmark_budget import remaining
        with tempfile.TemporaryDirectory() as folder:
            plan,profiles,out=self.fixtures(folder)
            with patch("scripts.benchmark_run.runtime_probe.sandbox",return_value={"status":"passed","workspace_write_verified":True}):
                with patch("scripts.benchmark_run.codex_client.executable",return_value="missing-codex"):
                    with patch("scripts.benchmark_run.benchmark_plan.evaluate",return_value={"status":"passed","exit_code":0}):
                        with patch("subprocess.Popen",side_effect=FileNotFoundError):
                            result=execute(plan,profiles,out,live=True,budget_ledger=plan.parent/"budget.json")
            rows=json.loads((out/"attempts.json").read_text())
            check=json.loads((out/"0.check.json").read_text())
            self.assertFalse(result["execution_complete"])
            self.assertEqual(rows[0]["launch_error"],"FileNotFoundError")
            self.assertIn("CLI process could not start.",rows[0]["infrastructure_failure"])
            self.assertEqual(check["status"],"unverified")
            self.assertEqual(remaining(plan.parent/"budget.json"),17)

    def test_fake_jobs_preserve_recorded_usage(self):
        import json,tempfile
        class Fake:
            pid=123
            def __init__(self,command,**kwargs):
                kwargs["stdout"].write(json.dumps({"type":"turn.completed","usage":{
                    "input_tokens":10,"cached_input_tokens":5,"output_tokens":1}})+"\n")
            def wait(self,timeout=None): return 0
        with tempfile.TemporaryDirectory() as folder:
            plan,profiles,out=self.fixtures(folder)
            with patch("scripts.benchmark_run.runtime_probe.sandbox",return_value={"status":"passed","workspace_write_verified":True}):
                with patch("scripts.benchmark_run.codex_client.executable",return_value="fake-codex"):
                    with patch("scripts.benchmark_run.benchmark_plan.evaluate",return_value={"status":"passed","exit_code":0}):
                        with patch("subprocess.Popen",side_effect=Fake):
                            result=execute(plan,profiles,out,live=True,budget_ledger=plan.parent/"budget.json")
            self.assertTrue(result["all_jobs_finished"])
            rows=json.loads((out/"attempts.json").read_text())
            self.assertEqual(len(rows),3)
            self.assertEqual(rows[0]["measurement"]["recorded_total_tokens"],11)
            self.assertEqual(rows[0]["event_log_bytes"],(out/rows[0]["events"]).stat().st_size)
            self.assertEqual(rows[0]["stderr_bytes"],0)

if __name__=="__main__":
    unittest.main()
