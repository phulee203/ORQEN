"""Exercise the documented Windows source workflow without models or owner config."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts import install

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == "nt", "Windows command launcher integration")
class SourceInstallTests(unittest.TestCase):
    def test_source_install_first_task_update_and_uninstall(self):
        with tempfile.TemporaryDirectory(prefix="orqen dùng thử ") as folder:
            base = Path(folder)
            source = base / "source checkout có dấu"
            source.mkdir()
            for name in install.PAYLOAD:
                entry = ROOT / name
                if entry.is_dir():
                    shutil.copytree(entry, source / name, ignore=install.IGNORE)
                elif entry.is_file():
                    shutil.copy2(entry, source / name)
            runtime = ROOT / "node_modules/typescript"
            self.assertTrue((runtime / "lib/typescript.js").is_file(), "Run npm ci first")
            for name in ("package.json", "lib/typescript.js", "LICENSE.txt", "ThirdPartyNoticeText.txt"):
                destination = source / "node_modules/typescript" / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(runtime / name, destination)
            home = base / "test user"
            codex = base / "codex config"
            codex.mkdir()
            instructions = codex / "AGENTS.md"
            original = "Keep my rules.\r\n".encode()
            instructions.write_bytes(original)
            env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), CODEX_HOME=str(codex),
                       CODEX_SWARM_HOME=str(base / "boards"), PYTHONIOENCODING="utf-8")
            launcher = source / "ORQEN.cmd"

            def run(*args, expected=0, installed=False):
                entry = home / ".agents/skills/orqen/ORQEN.cmd" if installed else launcher
                result = subprocess.run([str(entry), *map(str, args)], cwd=base, env=env,
                                        capture_output=True, encoding="utf-8", timeout=90)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                return json.loads(result.stdout)

            self.assertTrue(run("install", "--dry-run")["dry_run"])
            self.assertFalse((home / ".agents").exists())
            self.assertTrue(run("install")["installed"])
            doctor = run("doctor")
            self.assertTrue(doctor["global_activation"])
            self.assertTrue(doctor["js_context_available"])
            self.assertFalse(doctor["activation_verified"])
            work = base / "demo project"
            shutil.copytree(source / "examples/invoice-rounding", work)
            packet = run("collect", "--workspace", work, "--goal", "Explain total_amount in invoice.py",
                         installed=True)
            self.assertIn("def total_amount", packet["context"]["fragments"][0]["source"])
            baseline = run("verify", "--workspace", work, "--", sys.executable, "-m", "unittest",
                           "discover", "-v", expected=1, installed=True)
            self.assertEqual(baseline["status"], "failed")
            (work / "invoice.py").write_text(
                'from decimal import Decimal, ROUND_HALF_UP\n\n'
                'def total_amount(prices):\n'
                '    return sum((Decimal(str(value)) for value in prices), Decimal("0")).quantize('\
                'Decimal("0.01"), rounding=ROUND_HALF_UP)\n', encoding="utf-8")
            run("profile", "--workspace", work, "--name", "test", "--", sys.executable,
                "-m", "unittest", "discover", "-v", installed=True)
            result = run("verify", "--workspace", work, "--profile", "test", installed=True)
            self.assertEqual(result["status"], "passed")
            self.assertEqual(result["counts"]["tests_run"], 3)
            (work / "app.ts").write_text(
                'export function total(values: number[]) { return values.reduce((a,b) => a+b, 0); }\n'
                'export function unrelated() { return 99; }\n', encoding="utf-8")
            packet = run("collect", "--workspace", work, "--goal", "Explain total in app.ts", installed=True)
            fragment = packet["context"]["fragments"][0]["source"]
            self.assertIn("function total", fragment)
            self.assertNotIn("unrelated", fragment)
            instructions.write_bytes(instructions.read_bytes() + b"Later user rule.\n")
            self.assertTrue(run("update")["installed"])
            self.assertFalse(run("uninstall")["installed"])
            self.assertEqual(instructions.read_bytes(), original + b"Later user rule.\n")
            self.assertTrue((work / "invoice.py").is_file())
            self.assertTrue((work / ".orqen.json").is_file())


if __name__ == "__main__":
    unittest.main()
