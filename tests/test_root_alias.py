import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from scripts import board, edits


class RootAliasTests(unittest.TestCase):
    def test_root_alias_is_allowed_but_internal_link_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder).resolve();real=base/'real';real.mkdir();alias=base/'alias'
            if os.name=='nt':
                result=subprocess.run(['cmd','/c','mklink','/J',str(alias),str(real)],capture_output=True)
                self.assertEqual(result.returncode,0)
            else:alias.symlink_to(real,target_is_directory=True)
            run='012345abcdef';(real/run).mkdir();(real/'code.py').write_text('value=1')
            with patch.object(board,'ROOT',alias):
                self.assertEqual(board.directory(run).resolve(),(real/run).resolve())
            self.assertEqual(edits.relative(alias,'code.py'),Path('code.py'))
            self.assertIsNone(edits.relative(alias,'../outside.py'))
            outside=base/'outside';outside.mkdir();escape=real/'escape'
            if os.name=='nt':
                result=subprocess.run(['cmd','/c','mklink','/J',str(escape),str(outside)],capture_output=True)
                self.assertEqual(result.returncode,0)
            else:escape.symlink_to(outside,target_is_directory=True)
            self.assertIsNone(edits.relative(alias,'escape/private.py'))


if __name__=='__main__':unittest.main()
