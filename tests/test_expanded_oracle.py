"""Regression checks for the benchmark oracle, without model calls."""
import ast
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

class Oracle(unittest.TestCase):
 def test_mutation_oracle(self):
  from fixtures.maintenance_checks import CHECKS as checks
  code=checks['tests']
  compile(code,'oracle','exec')
  good='''import unittest
from slug import slug
class T(unittest.TestCase):
 def test_empty(self): self.assertEqual(slug(""),"")
 def test_spaces(self): self.assertEqual(slug("  a  b "),"a-b")
 def test_case(self): self.assertEqual(slug("AB"),"ab")
 def test_ready(self): self.assertEqual(slug("a-b"),"a-b")
'''
  for source,passed in [(good,True),(good.replace('self.assertEqual','self.assertNotEqual'),False),(good.replace('slug("AB")','"ab"'),False)]:
   with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    (p/'slug.py').write_text('def slug(text):\n    return "-".join(text.lower().split())\n')
    (p/'test_slug.py').write_text(source)
    result=subprocess.run([sys.executable,'-B','-c',code],cwd=p,capture_output=True)
    self.assertEqual(result.returncode==0,passed,result.stderr.decode())
