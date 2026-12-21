from pathlib import Path
import tempfile
import unittest
import zipfile
from scripts import package_release, integrity

class PackageTests(unittest.TestCase):
    def test_distribution_extracts_with_valid_manifest(self):
        source=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            result=package_release.build(source,root/"out")
            with zipfile.ZipFile(result["archive"]) as archive:
                archive.extractall(root/"extract")
            extracted=root/"extract/orqen"
            self.assertEqual(integrity.inspect(extracted)["status"],"passed")
            self.assertTrue((extracted/"ORQEN.cmd").exists())
            self.assertTrue((extracted/"README.md").exists())
            self.assertTrue((extracted/"examples/invoice-rounding/test_invoice.py").exists())
            self.assertTrue((extracted/"docs/dependency-inventory.json").exists())
            self.assertTrue((extracted/"node_modules/typescript/LICENSE.txt").exists())
            self.assertTrue((extracted/"node_modules/typescript/ThirdPartyNoticeText.txt").exists())
            self.assertFalse((extracted/"docs/plans").exists())
            self.assertFalse((extracted/"docs/benchmark-v5.md").exists())
            readme=(extracted/"README.md").read_text(encoding="utf-8")
            self.assertNotIn("docs/plans/",readme)
            self.assertIn("docs/dependency-inventory.json",readme)

if __name__=="__main__":
    unittest.main()
