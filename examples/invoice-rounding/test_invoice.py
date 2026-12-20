from decimal import Decimal
import unittest
from invoice import total_amount

class InvoiceTests(unittest.TestCase):
    def test_half_up_rounding(self):
        self.assertEqual(total_amount(["8.025"]), Decimal("8.03"))
    def test_sum_before_rounding(self):
        self.assertEqual(total_amount(["0.005","0.005"]), Decimal("0.01"))
    def test_empty(self):
        self.assertEqual(total_amount([]), Decimal("0.00"))
