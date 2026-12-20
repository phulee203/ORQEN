import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from scripts.integrity import inspect

class IntegrityTests(unittest.TestCase):
    def test_detects_changed_payload(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            file=root/"VERSION"
            file.write_text("5")
            (root/"manifest.json").write_text(json.dumps({"VERSION":hashlib.sha256(file.read_bytes()).hexdigest()}))
            self.assertEqual(inspect(root)["status"],"passed")
            file.write_text("tampered")
            self.assertEqual(inspect(root)["status"],"failed")

    def test_rejects_parent_path(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"manifest.json").write_text(json.dumps({"../outside":"bad"}))
            with self.assertRaises(ValueError):
                inspect(root)
if __name__=="__main__":
    unittest.main()
