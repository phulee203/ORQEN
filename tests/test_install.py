import base64
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("installer", Path(__file__).resolve().parents[1]/"scripts/install.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)

class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="swarm spaces tiếng Việt ")
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.source=self.root/"source"
        (self.source/"scripts").mkdir(parents=True)
        (self.source/"SKILL.md").write_text("name: swarm\n## Execute with native agents\n")
        for name in ("board.py", "console.py"):
            (self.source/"scripts"/name).write_text("# fixture")
        (self.source/"node_modules").mkdir()
        (self.source/"tests").mkdir()
        self.home=self.root/"user"
        self.codex=self.root/"custom codex"
        self.codex.mkdir()
        self.instructions=self.codex/"AGENTS.md"
        self.target=self.home/".agents/skills/orqen"
        self.legacy=self.codex/"skills/swarm"

    def run_install(self, action="install", **kwargs):
        return installer.run(action,self.home,self.codex,self.source,**kwargs)

    def test_roundtrip_preserves_later_edits_and_crlf(self):
        original=b"User rules\r\n"
        self.instructions.write_bytes(original)
        self.run_install()
        first=self.instructions.read_bytes()
        self.run_install()
        self.assertEqual(first,self.instructions.read_bytes())
        self.instructions.write_bytes(first+b"Later rule\n")
        self.run_install("uninstall")
        self.assertEqual(self.instructions.read_bytes(),original+b"Later rule\n")

    def test_preserves_bom_unicode_and_no_final_newline(self):
        for original in (b"\xef\xbb\xbfRules", "Quy tắc\r\n".encode(), b"last line"):
            self.instructions.write_bytes(original)
            self.run_install()
            self.run_install("uninstall")
            self.assertEqual(self.instructions.read_bytes(),original)

    def test_uninstall_removes_created_instructions(self):
        self.run_install()
        self.run_install("uninstall")
        self.assertFalse(self.instructions.exists())

    def test_override(self):
        (self.codex/"AGENTS.override.md").write_text("Override")
        with self.assertRaises(ValueError):
            self.run_install()
        self.assertFalse(self.target.exists())

    def test_empty_override_and_skill_only(self):
        (self.codex/"AGENTS.override.md").touch()
        self.run_install()
        self.assertTrue(self.run_install("doctor")["global_activation"])
        (self.codex/"AGENTS.override.md").write_text("Override")
        self.run_install("update",skill_only=True)
        self.assertIn(installer.START.encode(), self.instructions.read_bytes())

    def test_skill_only_never_creates_global_instructions(self):
        self.run_install(skill_only=True)
        self.assertFalse(self.instructions.exists())

    def test_no_runtime_or_test_dependencies_in_payload(self):
        self.run_install()
        self.assertFalse((self.target/"node_modules").exists())
        self.assertFalse((self.target/"tests").exists())

    def test_unmanaged_install_untouched(self):
        self.target.mkdir(parents=True)
        (self.target/"SKILL.md").write_text("custom")
        with self.assertRaises(ValueError):
            self.run_install()
        self.assertEqual((self.target/"SKILL.md").read_text(),"custom")

    def test_duplicate_name_refused(self):
        other=self.home/".agents/skills/other"
        other.mkdir(parents=True)
        (other/"SKILL.md").write_text("---\nname: swarm\n---")
        with self.assertRaises(ValueError):
            self.run_install()

    def test_malformed_instructions_untouched(self):
        self.instructions.write_text(installer.END+"\n"+installer.START)
        with self.assertRaises(ValueError):
            self.run_install()
        self.assertFalse(self.target.exists())

    def test_dry_run_has_no_writes(self):
        before=sorted(str(p) for p in self.root.rglob("*"))
        self.run_install(dry=True)
        self.assertEqual(before, sorted(str(p) for p in self.root.rglob("*")))

    def test_update_removes_obsolete_files(self):
        self.run_install()
        (self.target/"obsolete").touch()
        (self.source/"scripts/new.py").write_text("new")
        self.run_install("update")
        self.assertFalse((self.target/"obsolete").exists())
        self.assertTrue((self.target/"scripts/new.py").exists())

    def test_failed_instruction_write_restores_old_install(self):
        self.run_install(skill_only=True)
        (self.target/"old").write_text("keep")
        original=installer.atomic
        def fail(path,data):
            if path == self.instructions and installer.START.encode() in data:
                raise PermissionError("injected")
            return original(path,data)
        with patch.object(installer,"atomic",side_effect=fail):
            with self.assertRaises(PermissionError):
                self.run_install("update")
        self.assertEqual((self.target/"old").read_text(),"keep")
        self.assertFalse(self.instructions.exists())
        self.assertFalse((self.codex/"swarm-install-v4/transaction.json").exists())

    def test_failed_receipt_write_restores_instructions(self):
        self.run_install()
        before=self.instructions.read_bytes()
        original=installer.atomic
        failed=False
        def fail(path,data):
            nonlocal failed
            if path.name=="receipt.json" and not failed:
                failed=True
                raise PermissionError("injected")
            return original(path,data)
        with patch.object(installer,"atomic",side_effect=fail):
            with self.assertRaises(PermissionError):
                self.run_install("uninstall")
        self.assertEqual(self.instructions.read_bytes(),before)
        self.assertTrue((self.target/installer.MARKER).exists())

    def test_interrupted_update_recovery(self):
        self.run_install()
        state=self.codex/"swarm-install-v4"
        backup=state/"simulated-backup"
        self.target.rename(backup)
        self.target.mkdir()
        (self.target/"incomplete").touch()
        journal={"undo":[
            {"kind":"move","path":str(self.target),"backup":str(backup)},
            {"kind":"create","path":str(self.target)}]}
        (state/"transaction.json").write_text(json.dumps(journal))
        result=self.run_install("update")
        self.assertTrue(result["recovered"])
        self.assertFalse((self.target/"incomplete").exists())
        self.assertTrue((self.target/"SKILL.md").exists())

    def test_legacy_directory_roundtrip(self):
        import shutil
        self.legacy.parent.mkdir(parents=True)
        shutil.copytree(self.source,self.legacy)
        self.run_install()
        self.assertFalse(self.legacy.exists())
        self.assertEqual(len(self.run_install("doctor")["skill_registrations"]),1)
        self.run_install("update")
        self.run_install("uninstall")
        self.assertTrue((self.legacy/"scripts/board.py").exists())

    @unittest.skipUnless(os.name=="nt","Windows junction")
    def test_legacy_junction_target_is_never_deleted(self):
        self.legacy.parent.mkdir(parents=True)
        subprocess.run(["cmd","/c","mklink","/J",str(self.legacy),str(self.source)],
                       check=True,capture_output=True)
        self.run_install()
        self.assertFalse(installer.exists(self.legacy))
        self.assertTrue((self.source/"scripts/board.py").exists())
        self.run_install("uninstall")
        self.assertEqual(self.legacy.resolve(),self.source.resolve())
        installer.remove(self.legacy)
        self.assertTrue(self.source.exists())

    def test_uninstall_rolls_back_if_legacy_path_occupied(self):
        import shutil
        self.legacy.parent.mkdir(parents=True)
        shutil.copytree(self.source,self.legacy)
        self.run_install()
        self.legacy.mkdir()
        with self.assertRaises(ValueError):
            self.run_install("uninstall")
        self.assertTrue((self.target/installer.MARKER).exists())


    def test_repeated_recovery_keeps_restored_old_skill(self):
        self.run_install()
        state=self.codex/"swarm-install-v4"
        journal=state/"transaction.json"
        journal.write_text(json.dumps({"undo":[
            {"kind":"move","path":str(self.target),"backup":str(state/"already-restored")},
            {"kind":"create","path":str(self.target),"marker":"different-transaction"}]}))
        installer.recover(journal)
        self.assertTrue((self.target/"SKILL.md").exists())

    def test_killed_updater_releases_lock_and_recovers(self):
        import sys
        self.run_install()
        old=(self.target/"SKILL.md").read_bytes()
        script = (
            "import importlib.util, os; from pathlib import Path; "
            "spec=importlib.util.spec_from_file_location('i', " + repr(str(Path(installer.__file__))) + "); "
            "i=importlib.util.module_from_spec(spec); spec.loader.exec_module(i); "
            "original=i.atomic; "
            "i.atomic=lambda p,d: os._exit(73) if p.name=='receipt.json' else original(p,d); "
            "i.run('update',Path(" + repr(str(self.home)) + "),Path(" + repr(str(self.codex)) +
            "),Path(" + repr(str(self.source)) + "))"
        )
        result=subprocess.run([sys.executable,"-c",script],capture_output=True,timeout=20)
        self.assertEqual(result.returncode,73,result.stderr)
        self.assertTrue(self.run_install("doctor")["pending_recovery"])
        result=self.run_install("update")
        self.assertTrue(result["recovered"])
        self.assertEqual((self.target/"SKILL.md").read_bytes(),old)


    def test_only_required_parser_runtime_is_packaged(self):
        runtime=self.source/"node_modules/typescript"
        (runtime/"lib").mkdir(parents=True)
        (runtime/"lib/typescript.js").write_text("// parser fixture")
        (runtime/"package.json").write_text('{"main":"lib/typescript.js"}')
        (runtime/"LICENSE.txt").write_text("license fixture")
        (runtime/"ThirdPartyNoticeText.txt").write_text("notice fixture")
        (runtime/"lib/unneeded.js").write_text("// excluded")
        docs=self.source/"docs"
        docs.mkdir()
        (docs/"dependency-inventory.json").write_text('{"dependencies":[]}')
        (docs/"benchmark-v5.md").write_text("internal benchmark evidence")
        self.run_install()
        self.assertTrue((self.target/"node_modules/typescript/lib/typescript.js").exists())
        self.assertTrue((self.target/"node_modules/typescript/LICENSE.txt").exists())
        self.assertTrue((self.target/"node_modules/typescript/ThirdPartyNoticeText.txt").exists())
        self.assertFalse((self.target/"node_modules/typescript/lib/unneeded.js").exists())
        self.assertEqual((self.target/"docs/dependency-inventory.json").read_text(),'{"dependencies":[]}')
        self.assertFalse((self.target/"docs/benchmark-v5.md").exists())


    def test_v4_migration_and_uninstall_restore_receipt(self):
        import shutil
        v4=self.home/".agents/skills/swarm"
        v4.parent.mkdir(parents=True)
        shutil.copytree(self.source,v4)
        (v4/installer.MARKER).write_text("4.3-preview")
        original=installer.BLOCK.replace("orqen","swarm").encode()
        self.instructions.write_bytes(original)
        state=self.codex/"swarm-install-v4"
        state.mkdir()
        old_receipt=b'{"version":"4.3-preview"}'
        (state/"receipt.json").write_bytes(old_receipt)
        self.run_install()
        self.assertFalse(v4.exists())
        self.assertIn(b"use the orqen skill",self.instructions.read_bytes())
        self.run_install("uninstall")
        self.assertTrue(v4.exists())
        self.assertEqual(self.instructions.read_bytes(),original)
        self.assertEqual((state/"receipt.json").read_bytes(),old_receipt)

if __name__=="__main__":
    unittest.main()
