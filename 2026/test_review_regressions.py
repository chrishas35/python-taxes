import unittest
from f1040 import F1040
from ok511 import OK511
from form import FilingStatus

class ReviewRegressions(unittest.TestCase):
    def data(self, **extra):
        return dict(status=FilingStatus.SINGLE,wages=40000,wages_medicare=40000,
                    care=dict(persons=1,expenses=3000,eligibility_reviewed=True),**extra)

    def test_care_override_transfers(self):
        for override,expected in [({'11':123},123),({'9':123},123)]:
            f=F1040(self.data(F2441=override))
            self.assertEqual(f['s3_2'],expected)

    def test_state_overrides_transfer(self):
        data=self.data(OK511F={'7':123},OK511G={'4':99})
        f=F1040(data); state=OK511(data,f)
        self.assertEqual((state['15'],state['28']),(123,99))
        data=dict(status=FilingStatus.SINGLE,wages=100000,wages_medicare=100000,
            F1040sa={'8a':25000},OK511D={'11':123},
            ok=dict(reviewed_state_income_tax_in_salt=0))
        self.assertEqual(OK511(data,F1040(data))['10'],123)

    def test_hsa_counts(self):
        row=dict(coverage='self',full_year_eligible=True,personal=1000)
        for status,rows in [(FilingStatus.SINGLE,[row,row]),(FilingStatus.JOINT,[row])]:
            with self.assertRaises(ValueError): F1040(dict(status=status,hsa=rows))
        self.assertEqual(F1040(dict(status=FilingStatus.SINGLE,hsa=[row]))['s1_13'],1000)
        self.assertEqual(F1040(dict(status=FilingStatus.JOINT,hsa=[row,row]))['s1_13'],2000)
        for status in (FilingStatus.SINGLE,FilingStatus.JOINT):
            self.assertEqual(F1040(dict(status=status))['s1_13'],0)

    def test_hsa_invalid_and_override_records(self):
        from f8889 import F8889
        for data in (dict(status=FilingStatus.SINGLE,hsa=[]),
                     dict(status=FilingStatus.SINGLE,hsa=None),
                     dict(status=FilingStatus.JOINT,F8889={'13':100}),
                     dict(status=FilingStatus.JOINT,F8889=[{'13':100}])):
            with self.assertRaises(ValueError): F1040(data)
        with self.assertRaises(ValueError): F8889(dict(status=FilingStatus.SINGLE),1)
        f=F1040(dict(status=FilingStatus.JOINT,F8889=[{'13':100},{'13':200}]))
        self.assertEqual(f['s1_13'],300)

    def test_nested_context_restoration(self):
        from common import annual_calculation
        class Calculation:
            @annual_calculation
            def outer(self,inputs):
                self.inner(inputs)
                self.after_inner=self._calculating
            @annual_calculation
            def inner(self,inputs):
                pass
        calculation=Calculation()
        calculation.outer({})
        self.assertTrue(calculation.after_inner)
        self.assertFalse(calculation._calculating)
