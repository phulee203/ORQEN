import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import dogfood, orqen


class DogfoodTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name)
        self.home = base / "home-测试"
        self.codex = base / "codex"
        self.state = base / "local state"
        self.stable = self.home / ".agents/skills/orqen"
        self.stable.mkdir(parents=True)
        (self.stable / "SKILL.md").write_text("stable original", encoding="utf-8")
        (self.stable / dogfood.install.MARKER).write_text("5.0.0-beta.1 installed", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def args(self):
        return dict(home=self.home, codex=self.codex, state=self.state)

    def candidate(self):
        result = dogfood.prepare(**self.args())
        return result["candidate_id"], result

    def make_complete_stable(self):
        complete = Path(self.temp.name) / "complete stable"
        dogfood._copy_payload(dogfood.ROOT, complete)
        (complete / "SKILL.md").write_text("stable original", encoding="utf-8")
        (complete / dogfood.install.MARKER).write_text("5.0.0-beta.1 installed", encoding="utf-8")
        import shutil
        shutil.rmtree(self.stable)
        complete.rename(self.stable)

    def validate_without_running(self, candidate_id):
        output = dict(status="passed", exit_code=0, elapsed_seconds=1.25,
                      counts=dict(tests_run=3, tests_skipped=0, failures=0, errors=0))
        with patch.object(dogfood.verify, "verify", return_value=output):
            receipt = dogfood.validate(candidate_id, **self.args())
        self.assertEqual(receipt["status"], "passed")

    def test_prepare_stages_outside_stable_without_changing_it(self):
        before = dogfood.fingerprint(self.stable)
        candidate_id, result = self.candidate()
        candidate = self.state / "candidates" / candidate_id
        self.assertEqual(before, dogfood.fingerprint(self.stable))
        self.assertEqual(result["version"], (dogfood.ROOT / "VERSION").read_text().strip())
        self.assertTrue((candidate / "scripts/dogfood.py").is_file())
        metadata = (self.state / "candidates" / (candidate_id + ".json")).read_text(encoding="utf-8")
        self.assertNotIn(str(dogfood.ROOT), metadata)
        self.assertNotIn("prompt", metadata.casefold())

    def test_promotion_requires_matching_passed_candidate_and_rollback_restores_stable(self):
        self.make_complete_stable()
        candidate_id, prepared = self.candidate()
        with self.assertRaises(ValueError):
            dogfood.promote(candidate_id, **self.args())
        self.validate_without_running(candidate_id)
        promoted = dogfood.promote(candidate_id, **self.args())
        self.assertEqual(promoted["status"], "stable")
        self.assertEqual(dogfood.fingerprint(self.stable), prepared["payload_sha256"])
        restored = dogfood.rollback(candidate_id, **self.args())
        self.assertEqual(restored["status"], "rolled_back")
        self.assertEqual((self.stable / "SKILL.md").read_text(encoding="utf-8"), "stable original")

    def test_changed_stable_blocks_promotion(self):
        candidate_id, _ = self.candidate()
        self.validate_without_running(candidate_id)
        (self.stable / "SKILL.md").write_text("new local edit", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Stable changed"):
            dogfood.promote(candidate_id, **self.args())
        self.assertEqual((self.stable / "SKILL.md").read_text(encoding="utf-8"), "new local edit")

    def test_usage_record_keeps_metrics_but_discards_raw_event_content(self):
        events = Path(self.temp.name) / "events.jsonl"
        rows = [
            {"type": "item.completed", "item": {"type": "command_execution",
             "command": "Get-Content C:/private/secret.log", "aggregated_output": "secret source text"}},
            {"type": "turn.completed", "usage": {"input_tokens": 80,
             "cached_input_tokens": 25, "output_tokens": 10}},
            {"type": "turn.completed", "turn_id": "worker-1", "worker_id": "worker",
             "usage": {"input_tokens": 15, "cached_input_tokens": 4, "output_tokens": 2}},
        ]
        events.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        result = dogfood.record_usage(events, candidate_id="candidate", **self.args())
        saved = (self.state / "usage.jsonl").read_text(encoding="utf-8")
        self.assertEqual(result["usage"]["recorded_usage"]["input_tokens"], 80)
        self.assertEqual(result["usage"]["recorded_worker_usage"]["input_tokens"], 15)
        self.assertNotIn("secret.log", saved)
        self.assertNotIn("secret source text", saved)
        self.assertIn("recorded_worker_usage", saved)

    def test_candidate_keeps_timed_out_and_focused_validation_attempts_separate(self):
        candidate_id,_=self.candidate()
        timeout=dict(status="timeout",exit_code=1,elapsed_seconds=900.0,counts=None)
        passed=dict(status="passed",exit_code=0,elapsed_seconds=2.0,
                    counts=dict(tests_run=49,tests_skipped=0,failures=0,errors=0))
        with patch.object(dogfood.verify,"verify",side_effect=[timeout,passed]):
            first=dogfood.validate(candidate_id,**self.args())
            second=dogfood.validate(candidate_id,focused=True,**self.args())
        self.assertEqual(first["status"],"timeout")
        self.assertEqual(second["status"],"passed")
        self.assertEqual(second["scope"],"focused")
        _,metadata=dogfood._metadata(self.state,candidate_id)
        self.assertEqual([item["status"] for item in metadata["validation_attempts"]],["timeout","passed"])
        self.assertEqual(metadata["validation_attempts"][0]["scope"],"full")

    def test_cli_exposes_profile_batch_and_dogfood_lifecycle(self):
        import io
        from contextlib import redirect_stdout
        output = io.StringIO()
        with patch("sys.argv", ["orqen", "verify", "--help"]), redirect_stdout(output):
            with self.assertRaises(SystemExit) as result:
                orqen.main()
        self.assertEqual(result.exception.code, 0)
        self.assertIn("--all", output.getvalue())
        with patch("sys.argv", ["dogfood", "--help"]), redirect_stdout(output):
            with self.assertRaises(SystemExit) as result:
                dogfood.main()
        self.assertEqual(result.exception.code, 0)
        for action in ("prepare", "validate", "promote", "rollback", "record"):
            self.assertIn(action, output.getvalue())

    def test_failed_validation_shows_diagnostics_without_persisting_log(self):
        candidate_id,_=self.candidate()
        failure=dict(status='failed',exit_code=1,elapsed_seconds=1,
                     output='Error: diagnostic-fixture-only',output_truncated=True,
                     output_complete=True,counts=None)
        with patch.object(dogfood.verify,'verify',return_value=failure):
            result=dogfood.validate(candidate_id,**self.args())
        self.assertEqual(result['diagnostics']['output'],failure['output'])
        self.assertTrue(result['diagnostics']['output_truncated'])
        path,metadata=dogfood._metadata(self.state,candidate_id)
        self.assertNotIn('diagnostics',metadata['validation'])
        self.assertNotIn('diagnostic-fixture-only',path.read_text())

    def test_validation_cli_returns_nonzero_for_every_nonpassing_status(self):
        import io
        from contextlib import redirect_stdout
        for status in ('failed','timeout','no_tests','skipped','unverified','not_run','passed'):
            with self.subTest(status=status), patch.object(dogfood,'validate',return_value=dict(status=status)):
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(dogfood.main(['validate','candidate']),0 if status=='passed' else 1)


if __name__ == "__main__":
    unittest.main()
