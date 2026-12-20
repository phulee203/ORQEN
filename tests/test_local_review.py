"""Local review must reject semantic changes and stale candidates."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from scripts import router
class LocalReview(unittest.TestCase):
 def test_lf_requires_exact_bytes_and_syntax(self):
  cfg={'goal':'Normalize line endings in x.py to LF','route':{},'git':{'root':'.'}}
  task={'id':'T1','revision':1}
  candidate={'excluded':[],'files':{'x.py':'update'},'base':'old','commit':'new','diff':''}
  for before,after,level in [(b'def f():\r\n return 1\r\n',b'def f():\n return 1\n','L1'),
                             (b'def f():\r\n return 1\r\n',b'def f():\n return 2\n','L2'),
                             (b'broken(\r\n',b'broken(\n','L2')]:
   with patch.object(router.isolation,'run',side_effect=[SimpleNamespace(stdout=before),SimpleNamespace(stdout=after)]):
    self.assertEqual(router.review_level(cfg,task,candidate)[0],level)
  task['revision']=2
  self.assertEqual(router.review_level(cfg,task,candidate)[0],'L2')
