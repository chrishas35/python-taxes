import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'2026'))
from f1040 import F1040
from ca540 import CA540
from form import FilingStatus

class Elections(unittest.TestCase):
    def data(self,wages=100000,**extra):
        return dict(status=FilingStatus.SINGLE,exemptions=1,wages=wages,wages_ss=min(wages,184500),
                    wages_medicare=wages,medicare_withheld=wages*.0145,**extra)
    def test_cash_alternative(self):
        f=F1040(self.data(F1040sa={'8a':16000,'11':1000},nonitemizer_cash_charity=1000))
        self.assertFalse(f.props['itemized'])
        self.assertEqual((f['15'],f['16']),(82900,12950))
    def test_reduced_itemized_alternative(self):
        f=F1040(self.data(700000,F1040sa={'8a':16500}))
        self.assertFalse(f.props['itemized'])
        self.assertEqual((f['15'],f['16']),(683900,209000))
    def test_california_floor(self):
        data=self.data(F1040sa={'8a':30000,'11':5000})
        f=F1040(data);state=CA540(data,f)
        self.assertEqual((f['12e'],state['18'],state['19']),(34500,35000,65000))

    def test_explicit_choices_tie_and_precision(self):
        for precision in (False,True):
            for wages,mortgage,gifts,business in [(100000,16000,1000,0),
                    (700000,16500,0,0),(217850,16000,1000,1000),
                    (100000,16600,1000,0),(100000,16100,0,0),
                    (100000.25,16000.75,1000,0)]:
                data=self.data(wages,F1040sa={'8a':mortgage,'11':gifts},
                    business_income=business,nonitemizer_cash_charity=gifts,
                    disable_rounding=precision)
                standard=F1040(dict(data,itemize_deductions=False))
                itemized=F1040(dict(data,itemize_deductions=True))
                automatic=F1040(data)
                self.assertAlmostEqual(automatic['14'],max(standard['14'],itemized['14']))
                self.assertEqual(automatic.props['itemized'],itemized['14']>standard['14'])
                self.assertTrue(itemized.props['itemized'])
                self.assertFalse(standard.props['itemized'])
                self.assertNotIn('itemize_deductions',data)
    def test_california_independent_adjustments(self):
        for precision in (False,True):
            data=self.data(F1040sa={'8a':30000,'11':5000},
                CA540sca={'2_B11':1000,'2_C11':100},disable_rounding=precision)
            federal=F1040(data);state=CA540(data,federal)
            self.assertEqual(state['18'],34100)
        data=self.data(F1040sa={'8a':30000,'11':200})
        f=F1040(data)
        self.assertEqual(CA540(data,f)['18'],30200)
