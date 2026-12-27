"""Exercise the active 2026 entry point with annual caller patterns."""
import ast
import contextlib
import copy
import io
from pathlib import Path
import unittest
from form import Form, FilingStatus
from f1040 import F1040
from ok511 import OK511
from plan import marginal_tax_rate, sweep_input_for_marginal_rates


def wages(value=100000, **extra):
    return dict(status=FilingStatus.SINGLE,wages=value,wages_ss=value,
                wages_medicare=value,medicare_withheld=value*.0145,**extra)


class AnnualAPI(unittest.TestCase):
    def test_real_2025_example_input_dictionaries(self):
        root=Path(__file__).resolve().parent.parent
        for name in ('example_single.py','example_joint_return.py','example_joint_return_amt.py'):
            tree=ast.parse((root/'2025'/name).read_text())
            node=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='inputs' for t in n.targets))
            data=eval(compile(ast.Expression(node.value),str(root/'2025'/name),'eval'),{'FilingStatus':FilingStatus})
            # Deliberate review gates and state scope differences are explicit.
            data.pop('CA540sp',None)
            data['business_qbi_reviewed']=True
            f=F1040(data)
            state=OK511(data,f)
            self.assertIsInstance(f,Form)
            self.assertEqual(f.forms[0],f)
            self.assertEqual(state['1'],f['11a'])
            self.assertEqual(f['2a'],700)
            self.assertEqual(f['7a'],5500)
            self.assertEqual(f['s2_4'],707)
            self.assertEqual(f['13a'],929)
            self.assertEqual(f['24']-f['33'],f.tax_due())
            self.assertIsNone(f.get('unsupported'))
            self.assertEqual(f['unsupported'],0)
            output=io.StringIO()
            with contextlib.redirect_stdout(output):
                f.printAllForms(); state.printAllForms()
            self.assertIn('Form 1040:',output.getvalue())
            self.assertIn('Schedule SE:',output.getvalue())
            self.assertIn('Form 511:',output.getvalue())
            if name.endswith('_amt.py'):
                self.assertGreater(f['s2_2'],0)

    def test_overrides_recalculate_dependents(self):
        base=wages()
        f=F1040(dict(base,F1040={'1a':110000,'2b':100}))
        self.assertEqual(f['11a'],110100)
        self.assertEqual(f['15'],94000)
        f['2b']=200
        self.assertEqual(f['2b'],200)
        self.assertEqual(f['11a'],110100)  # Annual Form writes are not reactive after construction.
        self.assertGreater(f['24'],F1040(base)['24'])
        f=F1040(dict(base,itemize_deductions=True,F1040sa={'11':20000}))
        sa=next(x for x in f.forms if x.__class__.__name__=='F1040sa')
        self.assertEqual(sa['14'],19500)
        self.assertEqual(f['12e'],19500)
        f=F1040(dict(base,business_income=10000,business_qbi_reviewed=True,F1040sse={'2':20000}))
        se=next(x for x in f.forms if x.__class__.__name__=='F1040sse')
        self.assertEqual(se['4a'],18470)
        self.assertEqual(f['s2_4'],se['12'])
        amt=F1040(dict(wages(250000),F6251={'5':0}))
        self.assertGreater(amt['s2_2'],F1040(wages(250000))['s2_2'])
        with self.assertRaises(ValueError): F1040(dict(base,F1040sa={'13':1}))
        with self.assertRaises(NotImplementedError): F1040(dict(base,F1040sa={'9':1}))

    def test_precision_and_marginal_planning(self):
        data=wages(100000.25)
        f=F1040(dict(data,disable_rounding=True))
        self.assertEqual(f['11a'],100000.25)
        self.assertAlmostEqual(f['16'],.1*12400+.12*38000+.22*(83900.25-50400))
        rate,a,b=marginal_tax_rate(F1040,data,'wages')
        self.assertAlmostEqual(rate,.22)
        self.assertTrue(a.disable_rounding)
        self.assertEqual(a.inputs['wages'],data['wages'])
        xs,rates=sweep_input_for_marginal_rates(F1040,data,'wages',0,3000,print_prop_diffs=False)
        self.assertEqual(xs,[0,1000,2000])
        self.assertTrue(all(abs(x-.22)<1e-8 for x in rates))
        # A genuine high-income joint sweep must not invoke 8995 with zero business income.
        joint=dict(status=FilingStatus.JOINT,wages=[500000,100000],wages_ss=[184500,100000],
                   wages_medicare=[500000,100000],medicare_withheld=[9950,1450])
        rate,_,_=marginal_tax_rate(F1040,joint,'wages')
        self.assertAlmostEqual(rate,.359)

    def test_state_graph_overrides_precision_and_schedules(self):
        inputs=wages(150000,state_withholding=7000,exemptions=1,
                     OK511A={'1':1000},OK511B={'1':200},OK511C={'3':500},
                     OK511={'21':8000})
        f=F1040(inputs); state=OK511(inputs,f)
        self.assertEqual((state['2'],state['6'],state['8']),(1000,200,500))
        self.assertEqual(state['7'],149200)
        self.assertEqual(state['33'],8000)
        self.assertEqual(state['38'],max(0,8000-state['20']))
        self.assertEqual(state.tax_due(),state['20']-state['33'])
        precision=dict(inputs,disable_rounding=True)
        state2=OK511(precision,F1040(precision))
        self.assertNotEqual(state2['14'],round(state2['14']))
        state3=OK511(dict(inputs,OK511={'13':95000}),f)
        self.assertEqual(state3['14'],4060)
        state4=OK511(dict(inputs,OK511={'13':95100,'21':100.5}),f)
        self.assertEqual((state4['14'],state4['21']),(4065,101))
        with self.assertRaises(ValueError): OK511(dict(inputs,OK511={'4':100}),f)
        with self.assertRaises(ValueError): OK511(dict(inputs,ok={'reviewed_subtractions':1}),f)

    def test_distribution_only_and_amt_preferred_stack(self):
        f=F1040(wages(100000,capital_gain_dist=10000))
        self.assertEqual(f['7a'],10000)
        self.assertEqual(f['11a'],110000)
        f=F1040(wages(20000,capital_gain_long=80000))
        amt=next(x for x in f.forms if x.__class__.__name__=='F6251')
        # Regular ordinary taxable income 3900; all AMT capital income fits at 0%.
        self.assertEqual(amt['9'],0)

    def test_precision_all_supported_children(self):
        data=dict(status=FilingStatus.JOINT,wages=[60000.25,40000.25],
            wages_medicare=[60000.25,40000.25],wages_ss=[60000.25,40000.25],
            pass_throughs=[dict(kind='s_corp',owner=0,allowed_income=10000.25,qbi=10000.25,
                passive=False,se_profit=0,limitations_reviewed=True,basis_7203_reviewed=True,
                business_credit=500.25,credit_category='specified')],
            hsa=[dict(coverage='self',full_year_eligible=True,personal=4400),
                 dict(coverage='self',full_year_eligible=True,personal=4400)],
            transactions=[dict(term='long',proceeds=10000.25,basis=8000,adjustments_reviewed=True)],
            dependents=dict(children=1,eligibility_reviewed=True),
            care=dict(persons=1,expenses=3000,eligibility_reviewed=True),
            schedule_a=dict(eligibility_reviewed=True,income_or_sales_tax=10000,
                mortgage_interest_allowed=30000.25),disable_rounding=True,
            ok=dict(exemptions=3,reviewed_state_income_tax_in_salt=10000,withholding=5000.25))
        f=F1040(data); state=OK511(data,f)
        self.assertAlmostEqual(f['11a'],103201)
        self.assertAlmostEqual(f['13a'],2000.05)
        self.assertAlmostEqual(f.business_credit['allowed'],500.25)
        self.assertTrue(any(x.__class__.__name__=='F8949' for x in f.forms))
        self.assertAlmostEqual(f['12e'],40000.25)
        self.assertAlmostEqual(state['21'],5000.25)
        changed=copy.deepcopy(data)
        changed['F8949']={'long':3000.25}
        self.assertAlmostEqual(F1040(changed)['7a'],3000.25)

    def test_numerical_changes_from_prior_scoped_rounding(self):
        f=F1040(dict(status=FilingStatus.JOINT,wages=[100000.5,100000.5],
            wages_medicare=[100000.5,100000.5],withholding=30000.5))
        # Joint wages are summed before line rounding, while a .50 payment uses round().
        self.assertEqual((f['11a'],f['15'],f['33'],f['34']),(200001,167801,30000,3660))
        f=F1040(wages(200055,business_income=500,business_qbi_reviewed=True))
        # 13 SE tax / 2 => round(6.5)=6. Medicare lines round separately:
        # 55*.009=>0 and 462*.009=>4, instead of rounding their combined 4.653.
        self.assertEqual((f['s1_15'],f['s2_11'],f['11a'],f['24']),(6,4,200549,36859))
        f=F1040(wages(100000,business_income=1003,business_qbi_reviewed=True,
                      dividends=1001,reit_dividends=1001))
        # Business QBI 932*.2=>186 and REIT 1001*.2=>200; sum=386.
        # The old aggregate worksheet rounded (932+1001)*.2 to 387.
        self.assertEqual((f['13a'],f['15'],f['24']),(386,85447,13652))

    def test_explicit_unsupported_previous_annual_modules(self):
        for extra in ({'F8606':{'1':100}},{'foreign_tax':100},{'F8995A':{'1':100}},
                      {'F8889':{'12':100}}, {'F1040sd':{'18':100}},
                      {'F8959':{'14':100}}, {'F1040sse':{'1a':100}},
                      {'capital_gain_long':1,'F8949':{'long':1}},
                      {'qualifying_children':1,'dependents':dict(children=1,eligibility_reviewed=True)}):
            with self.assertRaises(ValueError): F1040(dict(wages(),**extra))


if __name__=='__main__': unittest.main()
