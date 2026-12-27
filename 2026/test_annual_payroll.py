"""Focused tests for annual-style payroll child forms."""
import unittest
from form import Form, FilingStatus
from f1040sse import F1040sse, SS_WAGE_LIMIT
from f8959 import F8959


class AnnualPayroll(unittest.TestCase):
    def test_se_wage_cap(self):
        self.assertEqual(SS_WAGE_LIMIT, 184500)
        f = F1040sse({'business_income': 10000, 'wages_ss': 184500})
        self.assertIsInstance(f, Form)
        self.assertEqual(f['10'], 0)
        self.assertEqual(f['11'], 268)
        self.assertEqual(f['12'], 268)
        self.assertEqual(f['13'], 134)
        self.assertTrue(f.mustFile())

    def test_se_precision(self):
        f = F1040sse({'business_income': 10000, 'wages_ss': 184500,
                     'disable_rounding': True})
        self.assertAlmostEqual(f['4a'], 9235)
        self.assertAlmostEqual(f['12'], 267.815)
        self.assertAlmostEqual(f['13'], 133.9075)

    def test_additional_medicare_joint(self):
        inputs = {'status': FilingStatus.JOINT,
                  'wages_medicare': [200000, 100000],
                  'medicare_withheld': [2900, 1450]}
        se = [F1040sse({'wages_ss': 0}), F1040sse({'wages_ss': 0})]
        f = F8959(inputs, se)
        self.assertEqual(f['18'], 450)
        self.assertEqual(f['24'], 0)
        self.assertTrue(f.mustFile())

    def test_se_dependency_and_override(self):
        se = F1040sse({'business_income': 10000, 'wages_ss': 184500})
        f = F8959({'status': FilingStatus.SINGLE,
                   'wages_medicare': 200000, 'medicare_withheld': 2900,
                   'F8959': {'14': 0}}, se)
        self.assertEqual(f['8'], se['6'])
        self.assertEqual(f['18'], 83)


if __name__ == '__main__':
    unittest.main()
