import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout
import io
import json
from scripts import local_history, orqen

class HistoryTests(unittest.TestCase):
    def test_history_omits_command_and_output(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"CODEX_HOME":folder}):
            local_history.append(dict(status="passed",exit_code=0,elapsed_seconds=1,
                                      project_id="p123",check_id="c456",command=["secret"],output="private"))
            text=(Path(folder)/"orqen/history.json").read_text()
            self.assertNotIn("secret",text)
            self.assertNotIn("private",text)
            self.assertEqual(local_history.records()[0]["project_id"],"p123")
            self.assertEqual(local_history.records()[0]["check_id"],"c456")
            self.assertIsNone(local_history.records()[0]["model_tokens"])

    def test_cache_clear_preserves_unrelated_files(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"CODEX_HOME":folder}):
            root=Path(folder)/"orqen/cache"
            root.mkdir(parents=True)
            (root/"packet.json").write_text("{}")
            (root/"keep.txt").write_text("keep")
            self.assertEqual(local_history.clear_cache()["removed"],1)
            self.assertTrue((root/"keep.txt").exists())

    def test_history_clear_removes_only_check_history(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"CODEX_HOME":folder}):
            local_history.append(dict(status="passed",exit_code=0,elapsed_seconds=1,project_id="p",check_id="c"))
            root=Path(folder)/"orqen"
            cache=root/"cache"
            cache.mkdir()
            (cache/"packet.json").write_text("{}")
            self.assertEqual(local_history.clear(),{"records_removed":1,"history_file_removed":True})
            self.assertEqual(local_history.records(),[])
            self.assertTrue((cache/"packet.json").is_file())
            self.assertEqual(local_history.clear(),{"records_removed":0,"history_file_removed":False})

    def test_history_clear_can_remove_malformed_saved_history(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"CODEX_HOME":folder}):
            root=Path(folder)/"orqen"
            root.mkdir()
            (root/"history.json").write_text("corrupted")
            self.assertEqual(local_history.clear(),{"records_removed":None,"history_file_removed":True})
            self.assertEqual(local_history.records(),[])

    def test_history_clear_cli_reports_deleted_records(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"CODEX_HOME":folder}):
            local_history.append(dict(status="failed",exit_code=1,elapsed_seconds=2,project_id="p",check_id="c"))
            output=io.StringIO()
            with patch("sys.argv",["orqen","history-clear"]), redirect_stdout(output):
                orqen.main()
            self.assertEqual(json.loads(output.getvalue()),{"records_removed":1,"history_file_removed":True})
            self.assertEqual(local_history.records(),[])

    def test_history_clear_reports_number_of_records_not_file_count(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"CODEX_HOME":folder}):
            for _ in range(3):
                local_history.append(dict(status="passed",exit_code=0,elapsed_seconds=1,project_id="p",check_id="c"))
            result=local_history.clear()
            self.assertEqual(result,{"records_removed":3,"history_file_removed":True})

if __name__=="__main__":
    unittest.main()
