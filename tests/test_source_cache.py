from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import source_cache

class CacheTests(unittest.TestCase):
    def test_hit_and_source_invalidation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/"project"
            root.mkdir()
            cache=Path(folder)/"cache"
            file=root/"a.py"
            file.write_text("def total():\n    return 1\n")
            first,hit=source_cache.context(root,"Explain total in a.py",cache)
            self.assertFalse(hit)
            with patch.object(source_cache.auto_context,"context",side_effect=AssertionError("Unnecessary parse")):
                second,hit=source_cache.context(root,"Explain total in a.py",cache)
            self.assertTrue(hit)
            self.assertEqual(first,second)
            file.write_text("def total():\n    return 2\n")
            changed,hit=source_cache.context(root,"Explain total in a.py",cache)
            self.assertFalse(hit)
            self.assertIn("return 2",changed["fragments"][0]["source"])

    def test_profile_invalidation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"a.py").write_text("VALUE=1")
            cache=root/"cache"
            source_cache.context(root,"Read a.py",cache)
            (root/".orqen.json").write_text("{}")
            self.assertFalse(source_cache.context(root,"Read a.py",cache)[1])

if __name__=="__main__":
    unittest.main()
