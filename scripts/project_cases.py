"""Project-shaped fixtures; local screening is not real-project validation."""


def get(name):
    if name == 'invoice':
        source="from decimal import Decimal\nfrom tax import tax_amount\ndef invoice_total(prices, discount=0):\n    subtotal=sum((Decimal(str(p)) for p in prices),Decimal('0'))\n    return subtotal+tax_amount(subtotal)-Decimal(str(discount))\n"
        tax="from decimal import Decimal, ROUND_DOWN\ndef tax_amount(base):\n    return (base*Decimal('0.10')).quantize(Decimal('0.01'),rounding=ROUND_DOWN)\n"
        fixed="from decimal import Decimal\nfrom tax import tax_amount\ndef invoice_total(prices, discount=0):\n    subtotal=sum((Decimal(str(p)) for p in prices),Decimal('0'))-Decimal(str(discount))\n    return subtotal+tax_amount(subtotal)\n"
        oracle="from decimal import Decimal\nfrom invoice import invoice_total\nfrom tax import tax_amount\nassert invoice_total([10],2)==Decimal('8.80')\nassert invoice_total(['0.05'])==Decimal('0.06')\nassert tax_amount(Decimal('0.05'))==Decimal('0.01')\nassert invoice_total([])==Decimal('0')\nassert invoice_total([5,5],2)==Decimal('8.80')\nprint('5 independent invoice checks passed')\n"
        return dict(source_file='invoice.py',source=source,files={'tax.py':tax},
                    editable_files=['invoice.py','tax.py'],reference=fixed,
                    references={'tax.py':tax.replace('ROUND_DOWN','ROUND_HALF_UP')},
                    smoke="import unittest\nfrom invoice import invoice_total\nclass Smoke(unittest.TestCase):\n    def test_zero(self): self.assertEqual(invoice_total([]),0)\n",
                    oracle=oracle,prompt='Fix invoice.py and tax.py: apply discounts before tax and round tax half up to cents using Decimal. Preserve APIs and input values. Run python -m unittest test_smoke. Only edit invoice.py and tax.py. Use the local orqen skill. No subagents, retries or other model sessions.')
    if name == 'write-tests':
        implementation="from decimal import Decimal, ROUND_HALF_UP\ndef total_amount(prices):\n    return sum((Decimal(str(v)) for v in prices),Decimal('0')).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)\n"
        source="import unittest\nclass InvoiceTests(unittest.TestCase):\n    def test_placeholder(self): self.assertTrue(True)\n"
        reference="import unittest\nfrom decimal import Decimal\nfrom invoice import total_amount\nclass InvoiceTests(unittest.TestCase):\n    def test_half_up(self): self.assertEqual(total_amount(['0.005']),Decimal('0.01'))\n    def test_empty(self): self.assertEqual(total_amount([]),Decimal('0.00'))\n    def test_strings(self): self.assertEqual(total_amount(['1.20','2.30']),Decimal('3.50'))\n"
        oracle="""import pathlib,subprocess,sys,unittest
suite=unittest.defaultTestLoader.discover('.',pattern='test_invoice.py')
assert suite.countTestCases()>=3
result=unittest.TextTestRunner().run(suite)
assert result.wasSuccessful()
path=pathlib.Path('invoice.py');original=path.read_text()
mutants=[original.replace('ROUND_HALF_UP','ROUND_DOWN'),original.replace('Decimal(str(v))','Decimal(int(float(v)))'),original.replace("Decimal('0'))","Decimal('1'))")]
for mutant in mutants:
    path.write_text(mutant)
    run=subprocess.run([sys.executable,'-B','-m','unittest','test_invoice'],capture_output=True)
    assert run.returncode!=0, 'Submitted tests missed a mutant'
path.write_text(original)
print('Normal implementation accepted; all three mutants rejected')
"""
        return dict(source_file='test_invoice.py',source=source,files={'invoice.py':implementation},
                    reference=reference,oracle=oracle,
                    smoke="import unittest\nfrom invoice import total_amount\nclass Smoke(unittest.TestCase):\n    def test_empty(self): self.assertEqual(total_amount([]),0)\n",
                    prompt='Replace placeholder test_invoice.py with at least three unittest regression cases for invoice.total_amount: half-up rounding, empty input and decimal strings. Do not edit invoice.py or test_smoke.py. Run python -m unittest test_invoice test_smoke. Use the local orqen skill. No subagents, retries or other model sessions.')
    raise ValueError('Unknown project case.')
