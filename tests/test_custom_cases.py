from pathlib import Path
import tempfile
import unittest
from scripts import paired_benchmark


class CustomCaseTests(unittest.TestCase):
    def test_private_case_cannot_escape_workspace_or_modify_smoke(self):
        for filename in ('../escape.py','test_smoke.py'):
            spec=dict(source_file=filename,source='',reference='',smoke='',oracle='',prompt='')
            with tempfile.TemporaryDirectory() as temp:
                out=Path(temp)/'run'
                with self.assertRaises(ValueError):paired_benchmark.prepare(out,case_name='private',case_spec=spec)
                self.assertFalse(out.exists())


if __name__=='__main__':unittest.main()
