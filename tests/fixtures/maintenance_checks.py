"""Independent maintenance acceptance programs. Never imported by workers."""
CHECKS={
'pagination':"""from pagination import page
a=[1,2,3]; assert page(a,1,2)==[2,3]; assert page(a,0,0)==[]; assert page(a,9,2)==[];assert a==[1,2,3]
for x,y in [(-1,1),(0,-1)]:
 try: page(a,x,y)
 except ValueError: pass
 else: raise AssertionError('negative accepted')
""",
'config':"""from config import timeout
for value in ['1','300','15']: assert timeout({'TIMEOUT':value})==int(value)
for value in ['', 'abc','0','-1','301','1.5','  ','1_0']: assert timeout({'TIMEOUT':value})==30
assert timeout({})==30
d={'TIMEOUT':'8'};assert timeout(d)==8;assert d=={'TIMEOUT':'8'}
""",
'cart':"""from pricing import total
from receipt import receipt
assert total([(0,8),(2,3)])==6
assert receipt([(1,12.5)])=='12.50 USD'
assert receipt([], 'VND')=='0.00 VND'
for items in [[(-1,2)],[(2,-1)]]:
 for f in [total,receipt]:
  try: f(items)
  except ValueError: pass
  else: raise AssertionError('negative accepted')
""",
'tests':r"""import unittest
from pathlib import Path
original=Path('slug.py').read_text()
assert original.strip()=='def slug(text):\n    return "-".join(text.lower().split())'
suite=unittest.defaultTestLoader.discover('.')
assert suite.countTestCases()>=4
assert unittest.TextTestRunner().run(suite).wasSuccessful()
import subprocess, sys
for source in ['def slug(text): return text','def slug(text): return ""','def slug(text): return "-".join(text.split())']:
 Path('slug.py').write_text(source)
 result=subprocess.run([sys.executable,'-B','-m','unittest'],capture_output=True)
 assert result.returncode == 1 and b'FAILED (failures=' in result.stderr, result.stderr
"""
}
