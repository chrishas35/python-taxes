"""Synthetic validation outside the minimally changed annual tree."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'2026'))
from f1040 import F1040
from form import FilingStatus
from f2441 import F2441
from f1040sse import F1040sse
from f1040sa import F1040sa
from f6251 import F6251

class Minimal(unittest.TestCase):
    def inputs(self,**extra):
        return dict(status=FilingStatus.SINGLE,wages=100000,wages_ss=100000,
            wages_medicare=100000,medicare_withheld=1450,**extra)
    def test_wage_tax_and_graph(self):
        f=F1040(self.inputs())
        self.assertEqual((f['11a'],f['15'],f['16']),(100000,83900,13170))
        self.assertEqual(f.tax_due(),f['24']-f['33'])
        self.assertTrue(any(type(x).__name__=='F8801' for x in f.forms))
        self.assertTrue(any(type(x).__name__=='F2210' for x in f.forms))
    def test_preserved_automatic_paths(self):
        f=F1040(self.inputs(senior=True,foreign_tax=100,prior_amt_credit=100,
            F1040={'6a':10000},F8606={'1':1000,'2':0,'8':1000}))
        self.assertGreater(f['s1a_37'],0)
        self.assertGreater(f['6b'],0)
        self.assertEqual(f['s3_1'],100)
        self.assertTrue(any(type(x).__name__=='F8606' for x in f.forms))
        f=F1040(self.inputs(foreign_tax=601,foreign_investment_income=10000))
        self.assertTrue(any(type(x).__name__=='F1116' for x in f.forms))
        self.assertGreater(f['s3_1'],0)
    def test_care_boundaries(self):
        for agi,rate in [(15000,50),(15001,49),(43001,35),(75001,34),(103001,20)]:
            self.assertEqual(F2441.credit_percent(agi),rate)
        self.assertEqual(F2441.credit_percent(150001,FilingStatus.JOINT),34)
    def test_amt_mfs_and_precision(self):
        data=self.inputs(disable_rounding=True,F6251={'2i':100000})
        f=F1040(data)
        amt=next(x for x in f.forms if type(x).__name__=='F6251')
        self.assertEqual(amt['5'],90100)
        self.assertGreater(amt['11'],0)
        data=self.inputs();data['status']=FilingStatus.SEPARATE
        # Call AMT directly: the inherited care form rejects MFS even with no care expenses.
        f=F1040(self.inputs())
        sa=next(x for x in f.forms if type(x).__name__=='F1040sa')
        sd=next(x for x in f.forms if type(x).__name__=='F1040sd')
        amt=F6251(dict(data,F6251={'3':600000}),f,sa,sd,sd)
        self.assertGreater(amt['4'],640200)
    def test_salt_and_se(self):
        f=F1040(self.inputs())
        sa=F1040sa(self.inputs(state_withholding=100000),f)
        self.assertEqual(sa['5e'],40400)
        se=F1040sse(dict(business_income=10000,wages_ss=184500))
        self.assertEqual(se['12'],268)

    def test_new_deduction_rules(self):
        f=F1040(self.inputs(nonitemizer_cash_charity=1000))
        self.assertEqual(f['15'],82900)
        f=F1040(self.inputs(F1040sa={'8a':30000,'11':5000},itemize_deductions=True))
        sa=next(x for x in f.forms if type(x).__name__=='F1040sa')
        self.assertEqual(sa['14'],4500)
        data=self.inputs(F1040sa={'8a':40000},itemize_deductions=True)
        data.update(wages=700000,wages_ss=184500,wages_medicare=700000)
        f=F1040(data)
        self.assertEqual(f['12e'],37838)
        amt=next(x for x in f.forms if type(x).__name__=='F6251')
        self.assertEqual(amt['4'],660000)
    def test_qbi_selection_and_minimum(self):
        data=self.inputs(business_income=1000,qbi_minimum_eligible=True)
        self.assertEqual(F1040(data)['13a'],400)
        data=self.inputs()
        data['wages']=217850;data['wages_medicare']=217850
        f=F1040(data)
        self.assertTrue(any(type(x).__name__=='F8995' for x in f.forms))
        data['wages']=217851;data['wages_medicare']=217851
        f=F1040(data)
        self.assertTrue(any(type(x).__name__=='F8995A' for x in f.forms))

    def test_phase_in_widths(self):
        data=self.inputs(additional_qbi=10000)
        data.update(wages=255350,wages_medicare=255350)
        f=F1040(data)
        self.assertEqual(f['13a'],1000)
        a=next(x for x in f.forms if type(x).__name__=='F8995A')
        self.assertEqual((a['23'],a['24']),(75000,50))
        data.update(status=FilingStatus.JOINT,wages=[255350,255350],
                    wages_ss=[184500,184500],wages_medicare=[255350,255350],
                    medicare_withheld=[3702.575,3702.575])
        f=F1040(data)
        self.assertEqual(f['13a'],1000)
    def test_salt_phaseout_and_care_cap(self):
        from form import Form
        for status,agi,expected in [(0,505100,40370),(0,606334,10000),(2,252600,20170)]:
            parent=Form({});parent['11b']=agi
            sa=F1040sa(dict(status=status,state_withholding=100000),parent)
            self.assertEqual(sa['5e'],expected)
        f=F1040(self.inputs(F2441={'12':10000,'16':10000},dependent_care_persons=1))
        care=next(x for x in f.forms if type(x).__name__=='F2441')
        self.assertEqual((care['25'],f['1e']),(7500,2500))

if __name__=='__main__':unittest.main()
