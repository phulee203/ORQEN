import tempfile
import unittest
from pathlib import Path
from scripts import profiles

class ProfileTests(unittest.TestCase):
    def test_roundtrip_and_preserve_other_checks(self):
        with tempfile.TemporaryDirectory() as folder:
            profiles.save_check(folder,"test",["python","-m","unittest"])
            profiles.save_check(folder,"lint",["node","--check","app.js"])
            self.assertEqual(len(profiles.load(folder)["checks"]),2)

    def test_shell_text_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder)/".orqen.json").write_text('{"version":1,"checks":{"test":"python -m unittest"}}')
            with self.assertRaises(ValueError):
                profiles.load(folder)
if __name__=="__main__":
    unittest.main()
