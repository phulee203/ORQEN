from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

class DemoTests(unittest.TestCase):
    def test_demo_is_red_and_reference_fix_turns_green(self):
        source=Path(__file__).resolve().parents[1]/"examples/invoice-rounding"
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/"demo"
            shutil.copytree(source,root)
            command=[sys.executable,"-m","unittest","discover","-v"]
            before=subprocess.run(command,cwd=root,capture_output=True,text=True)
            self.assertNotEqual(before.returncode,0)
            self.assertIn("failures=1",before.stderr)
            file=root/"invoice.py"
            file.write_text("from decimal import Decimal, ROUND_HALF_UP\n\ndef total_amount(prices):\n    amount = sum((Decimal(str(value)) for value in prices), Decimal('0'))\n    return amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)\n")
            after=subprocess.run(command,cwd=root,capture_output=True,text=True)
            self.assertEqual(after.returncode,0,after.stderr)
            self.assertIn("Ran 3 tests",after.stderr)

if __name__=="__main__":
    unittest.main()
