import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import local_history

class HistoryTests(unittest.TestCase):
    def test_history_omits_command_and_output(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"CODEX_HOME":folder}):
            local_history.append(dict(status="passed",exit_code=0,elapsed_seconds=1,command=["secret"],output="private"))
            text=(Path(folder)/"orqen/history.json").read_text()
            self.assertNotIn("secret",text)
            self.assertNotIn("private",text)
            self.assertIsNone(local_history.records()[0]["model_tokens"])

    def test_cache_clear_preserves_unrelated_files(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"CODEX_HOME":folder}):
            root=Path(folder)/"orqen/cache"
            root.mkdir(parents=True)
            (root/"packet.json").write_text("{}")
            (root/"keep.txt").write_text("keep")
            self.assertEqual(local_history.clear_cache()["removed"],1)
            self.assertTrue((root/"keep.txt").exists())

if __name__=="__main__":
    unittest.main()
