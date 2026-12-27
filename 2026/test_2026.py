import unittest
from decimal import Decimal
from f1040 import F1040, ordinary_tax, dollars, STATUSES, BRACKETS
from ok511 import resident_511


class FederalTests(unittest.TestCase):
    def test_joint(self):
        f = F1040(dict(status='joint', wages=200000, wages_medicare=200000, withholding=30000))
        self.assertEqual((f.agi, f.taxable_income, f.regular_tax, f.refund),
                         (200000, 167800, 26340, 3660))
        self.assertFalse(f.filing_ready)

    def test_published_brackets(self):
        self.assertEqual(ordinary_tax(100800, 'joint'), Decimal('11600'))
        self.assertEqual(ordinary_tax(105700, 'single'), Decimal('17966'))
        self.assertEqual(ordinary_tax(67450, 'head'), Decimal('7740'))
        self.assertEqual(ordinary_tax(384350, 'separate'), Decimal('103291.75'))
        for status, limits in zip(STATUSES, BRACKETS):
            for limit in limits:
                self.assertGreater(ordinary_tax(limit + 1, status), ordinary_tax(limit, status))

    def test_dependent(self):
        f = F1040(dict(wages=1000, wages_medicare=1000, dependent=True))
        self.assertEqual(f.deduction, 1450)
        self.assertEqual(f.regular_tax, 0)
        self.assertEqual(F1040(dict(dependent=True)).deduction, 1350)

    def test_age_blind_and_separate(self):
        self.assertEqual(F1040(dict(age_blind_count=2)).deduction, 20200)
        self.assertEqual(F1040(dict(status='separate', spouse_itemizes=True)).deduction, 0)

    def test_investments(self):
        self.assertEqual(F1040(dict(long_gain=50000)).regular_tax, 0)
        f = F1040(dict(wages=100000, wages_medicare=100000, long_gain=20000, dividends=5000, qualified_dividends=5000))
        self.assertEqual(f.regular_tax, 16920)

    def test_net_losses(self):
        f = F1040(dict(wages=100000, wages_medicare=100000, short_gain=-20000, long_gain=5000))
        self.assertEqual(f.agi, 97000)
        self.assertEqual(f.capital_loss_carryforward, 12000)
        self.assertEqual(F1040(dict(status='separate', short_gain=-9000)).agi, -1500)

    def test_reviewed_itemizing_k1_credits(self):
        f = F1040(dict(status='joint', wages=100000, wages_medicare=100000, reviewed_schedule_e=25000,
                       reviewed_niit_schedule_e=0, reviewed_amt_itemized=40000,
                       reviewed_itemized=40000, reviewed_qbi_deduction=5000,
                       reviewed_nonrefundable_credits=2200,
                       reviewed_refundable_credits=500, withholding=10000))
        self.assertEqual((f.agi, f.taxable_income, f.regular_tax, f.refund),
                         (125000, 80000, 9104, 3596))
        self.assertTrue(f.itemizes)

    def test_credit_floor(self):
        f = F1040(dict(reviewed_nonrefundable_credits=5000, reviewed_other_taxes=100,
                       reviewed_other_taxes_excludes_calculated=True))
        self.assertEqual(f.total_tax, 100)

    def test_reject_unsupported_and_invalid(self):
        for data in ({'k1': 100}, {'qualifying_children': 2}, {'wages': -1},
                     {'wages': float('nan')}, {'age_blind_count': 0.5},
                     {'qualified_dividends': 10}, {'dependent': 1}):
            with self.assertRaises((ValueError, TypeError)):
                F1040(data)
        self.assertEqual(dollars('12.5'), 13)


class OklahomaTests(unittest.TestCase):
    def test_published_worksheet(self):
        f = F1040(dict(wages=102350, wages_medicare=102350))
        self.assertEqual(resident_511(f, exemptions=1)['14'], 4060)
        f = F1040(dict(status='joint', wages=119700, wages_medicare=119700))
        result = resident_511(f, exemptions=2)
        self.assertEqual((result['13'], result['14']), (105000, 4295))

    def test_table_and_itemizing_gates(self):
        self.assertGreater(resident_511(F1040(dict(wages=50000, wages_medicare=50000)), exemptions=1)['14'], 0)
        f = F1040(dict(wages=200000, wages_medicare=200000, reviewed_itemized=40000,
                       reviewed_amt_itemized=40000))
        with self.assertRaises(ValueError):
            resident_511(f, exemptions=1)
        self.assertEqual(resident_511(f, exemptions=1, reviewed_ok_itemized=17000)['13'],182000)


if __name__ == '__main__':
    unittest.main()
