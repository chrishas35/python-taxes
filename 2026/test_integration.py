"""Synthetic boundary tests and independently worked examples."""
import unittest
from decimal import Decimal as D
from f1040 import F1040
from supporting import (schedule_se, schedule_a, care_credit, child_credits,
                        hsa_forms, minimum_tax, qbi_deduction, business_credit_limit)
from ok511 import oklahoma_tax, tax_table, resident_511, schedule_511_d


def wage_return(wages, **kwargs):
    return F1040(dict(wages=wages, wages_medicare=wages, **kwargs))


class SupportingBoundaries(unittest.TestCase):
    def test_salt_phaseout_and_mfs(self):
        def salt(agi, separate=False):
            return schedule_a(dict(income_or_sales_tax=100000, eligibility_reviewed=True), agi, separate)['salt']
        self.assertEqual([salt(x) for x in (505000, 505100, 606334)], [40400, 40370, 10000])
        self.assertEqual([salt(x, True) for x in (252500, 252600, 303167)], [20200, 20170, 5000])

    def test_charity_floor_limits_and_8283(self):
        def gifts(value, **kwargs):
            return schedule_a(dict(eligibility_reviewed=True, **kwargs), value)
        self.assertEqual(gifts(100000, cash_public_charity=60000)['charity'], 59500)
        self.assertEqual(gifts(100000, cash_public_charity=500)['charity'], 0)
        with self.assertRaises(NotImplementedError):
            gifts(100000, cash_public_charity=60001)
        with self.assertRaises(NotImplementedError):
            gifts(100000, cash_public_charity=1, noncash_public_charity_50=1)
        self.assertFalse(gifts(100000, noncash_public_charity_50=500)['form8283_required'])
        self.assertFalse(gifts(100000, noncash_public_charity_50=501)['form8283_required'])
        self.assertTrue(gifts(100000, noncash_public_charity_50=1001)['form8283_required'])
        self.assertTrue(gifts(100000, noncash_public_charity_50=5501)['form8283_section_b_review'])

    def test_itemized_limitation_exact_fraction_and_amt(self):
        f = wage_return(700000, schedule_a=dict(eligibility_reviewed=True,
                         income_or_sales_tax=10000, mortgage_interest_allowed=30000))
        self.assertEqual(f.itemized_reduction, 2162)  # round(40000 * 2/37), not 2160
        self.assertEqual(f.deduction, 37838)
        self.assertEqual(f.amt['amti'], 670000)  # SALT restored, section 68 disregarded
        f = wage_return(700000, schedule_a=dict(eligibility_reviewed=True,
                         mortgage_interest_allowed=16500))
        self.assertFalse(f.itemizes)
        self.assertEqual(f.deduction, 16100)

    def test_se_threshold_and_wage_cap(self):
        self.assertEqual(schedule_se(432, 0)['tax'], 0)
        self.assertEqual(schedule_se(433, 0)['tax'], 62)
        self.assertEqual(schedule_se(10000, 184500), {'net': 9235, 'tax': 268, 'deduction': 134})
        self.assertEqual(schedule_se(10000, 184000)['tax'], 330)

    def test_medicare_and_niit_boundaries(self):
        for status, threshold in (('single', 200000), ('joint', 250000), ('separate', 125000)):
            self.assertEqual(wage_return(threshold, status=status).additional_medicare, 0)
            self.assertEqual(wage_return(threshold+10000, status=status).additional_medicare, 90)
        f = wage_return(200000, taxable_interest=10000)
        self.assertEqual(f.niit, 380)
        self.assertEqual(f.additional_medicare, 0)
        f = wage_return(199000, taxable_interest=10000)
        self.assertEqual(f.niit, 342)
        f = wage_return(210000,medicare_withheld=3135)
        self.assertEqual(f.additional_medicare_withholding,90)
        self.assertEqual(f.payments,90)

    def test_joint_se_caps_are_per_spouse(self):
        f = F1040(dict(status='joint',wages=[184500,0],wages_medicare=[184500,0],
            wages_ss=[184500,0],business_profit=[10000,10000],business_qbi_reviewed=True))
        self.assertEqual([row['tax'] for row in f.se],[268,1413])
        self.assertEqual(f.se_tax,1681)
        with self.assertRaises(ValueError):
            F1040(dict(status='joint',wages=184500,wages_medicare=184500,
                wages_ss=[184500,0],business_profit=[10000,10000],business_qbi_reviewed=True))

    def test_amt_exemption_phaseouts_and_capital_stacking(self):
        for idx, threshold, exemption in ((0,500000,90100),(1,1000000,140200),(2,500000,70100)):
            self.assertEqual(minimum_tax(threshold,idx,0,0,(49450,545500))['exemption'],exemption)
            self.assertEqual(minimum_tax(threshold+1000,idx,0,0,(49450,545500))['exemption'],exemption-500)
        # Independent final 6251 Part III lines: excess 59800, preferred 30000,
        # ordinary AMT 29800*.26; regular ordinary income 103900 means no zero-rate space.
        result = minimum_tax(200000,1,30000,103900,(98900,613700))
        self.assertEqual(result['tentative'], 12248)
        mfs = minimum_tax(640202,2,0,0,(49450,306850))
        self.assertEqual(mfs['amti'],640203)

    def test_care_schedule_boundaries_and_benefit_double_count(self):
        care = dict(persons=2, expenses=6000, eligibility_reviewed=True)
        for joint, agi, rate in ((False,15000,50),(False,15001,49),(False,43000,36),
                                  (False,43001,35),(False,75000,35),(False,75001,34),
                                  (False,103000,21),(False,103001,20),
                                  (True,150000,35),(True,150001,34),(True,206001,20)):
            self.assertEqual(care_credit(care,agi,[100000,100000],joint,False)['rate'],rate)
        data=dict(care,expenses=10000,benefits=8000,plan_limit=7500,taxable_benefits_in_wages=500,benefit_owner=0)
        f = wage_return([50500,50000],status='joint',care=data)
        self.assertEqual(f.agi,100500)  # $500 already in W-2 wages is not added twice
        self.assertEqual(f.care['excluded'],7500)
        self.assertEqual(f.care['credit'],0)
        small=dict(care,benefits=1000,plan_limit=7500,taxable_benefits_in_wages=0,benefit_owner=0)
        self.assertEqual(care_credit(small,11000,[1000,10000],True,False)['credit'],500)

    def test_child_credit_and_other_dependent_boundaries(self):
        data=dict(children=1,other_dependents=1,eligibility_reviewed=True)
        self.assertEqual(child_credits(data,(400000,400000),10000,100000)['nonrefundable'],2700)
        self.assertEqual(child_credits(data,(400001,400000),10000,100000)['nonrefundable'],2650)
        self.assertEqual(child_credits(data,(401000,400000),10000,100000)['nonrefundable'],2650)
        self.assertEqual(child_credits(dict(children=1,eligibility_reviewed=True), (15000,200000),0,15000)['refundable'],1700)
        self.assertEqual(child_credits(dict(other_dependents=1,eligibility_reviewed=True),(0,200000),0,0)['refundable'],0)
        with self.assertRaises(NotImplementedError):
            child_credits(dict(children=3,eligibility_reviewed=True),(10000,200000),0,10000)

    def test_hsa_spouse_limits(self):
        rows=[dict(coverage='family',full_year_eligible=True,base_allocation=4375,personal=5375,age55=True),
              dict(coverage='self',full_year_eligible=True,base_allocation=4375,personal=4375)]
        self.assertEqual(sum(row['deduction'] for row in hsa_forms(rows,True)),9750)
        with self.assertRaises(ValueError):
            hsa_forms([dict(row,base_allocation=8750,personal=0) for row in rows],True)
        with self.assertRaises(NotImplementedError):
            hsa_forms([dict(coverage='self',full_year_eligible=True,personal=4401)],False)

    def test_qbi_threshold_minimum_and_loss(self):
        self.assertEqual(qbi_deduction(1000,1000,0,0,1000,0,0)['deduction'],400)
        self.assertEqual(qbi_deduction(999,999,0,0,1000,0,0)['deduction'],200)
        self.assertEqual(qbi_deduction(10000,10000,0,-2000,100000,0,0)['deduction'],1600)
        self.assertEqual(qbi_deduction(-2000,-2000,0,0,100000,0,0)['loss_carryforward'],-2000)
        with self.assertRaises(NotImplementedError):
            qbi_deduction(1000,1000,0,0,201751,0,0)

    def test_form3800_general_and_specified_limits(self):
        # Final 2026 form: 50000 regular, 40000 TMT, 6250 quarter limit.
        self.assertEqual(business_credit_limit(20000,0,50000,0,40000,0),{'allowed':10000,'unused':10000})
        self.assertEqual(business_credit_limit(0,50000,50000,0,40000,0),{'allowed':43750,'unused':6250})
        self.assertEqual(business_credit_limit(500,0,10000,5000,15000,0)['allowed'],0)


class IntegratedReturns(unittest.TestCase):
    def test_complete_synthetic_examples_independent_work(self):
        from example_returns import scenario
        single, joint, iso = scenario(), scenario(True), scenario(True,100000)
        # Independently worked from published rate schedules:
        # single ordinary 89617 =>14427.74 plus 1125 capital tax;
        # joint ordinary 173517 =>27597.74 plus 1125 capital tax;
        # ISO AMT ordinary 165517*.26 plus 1125 =44159.42.
        self.assertEqual((single['regular_tax'],single['total_tax']),(15553,16260))
        self.assertEqual((joint['regular_tax'],joint['total_tax']),(28723,27230))
        self.assertEqual((iso['amt'],iso['total_tax']),(15436,44866))

    def test_2025_example_parity_single_and_joint(self):
        # Same income categories as the existing annual examples, using 2026 rules.
        for status,wages,profits,ss in (
            ('single',100000,5000,100000),
            ('joint',[100000,100000],[5000,0],[100000,100000])):
            f=F1040(dict(status=status,wages=wages,wages_medicare=wages,wages_ss=ss,
                business_profit=profits,business_qbi_reviewed=True,taxable_interest=1500,
                dividends=3000,qualified_dividends=2000,long_gain=5500,
                schedule_a=dict(income_or_sales_tax=11000 if status=='single' else 21000,
                                cash_public_charity=500,eligibility_reviewed=True)))
            # 5000 profit -354 SE deduction; AGI includes interest/dividends/gains.
            self.assertEqual((f.agi,f.qbi['deduction'],f.se_tax),(114646 if status=='single' else 214646,929,707))
            self.assertEqual(f.amt_tax,0)

    def test_iso_amt_example(self):
        f=wage_return(200000,status='joint',reviewed_amt_adjustments=100000)
        # AMTI 300000 - exemption 140200 =159800; .26 =41548.
        self.assertEqual((f.regular_tax,f.amt['tentative'],f.amt_tax),(26340,41548,15208))

    def test_k1_basis_3800_hsa_8949_and_credits(self):
        data=dict(status='joint',wages=[60000,40000],wages_medicare=[60000,40000],
            pass_throughs=[dict(kind='s_corp',owner=0,allowed_income=10000,qbi=10000,
                passive=False,se_profit=0,limitations_reviewed=True,basis_7203_reviewed=True,
                business_credit=500,credit_category='general')],
            hsa=[dict(coverage='self',full_year_eligible=True,personal=4400),
                 dict(coverage='self',full_year_eligible=True,personal=4400)],
            transactions=[dict(term='long',proceeds=10000,basis=8000,adjustment=0,adjustments_reviewed=True)],
            dependents=dict(children=1,eligibility_reviewed=True),
            care=dict(persons=1,expenses=3000,eligibility_reviewed=True))
        f=F1040(data)
        self.assertEqual(f.agi,103200)
        self.assertEqual(f.qbi['deduction'],2000)
        self.assertEqual(f.care['allowed_credit'],1050)
        self.assertEqual(f.child_credit['nonrefundable'],2200)
        self.assertEqual(f.regular_tax,7544)  # 67000 ordinary =>7544; 2000 LTCG at 0%
        self.assertEqual(f.total_tax,3794)
        self.assertEqual(f.business_credit['allowed'],500)
        self.assertTrue(f.required_forms)
        for conflict in (dict(reviewed_schedule_e=1),dict(short_gain=1),dict(reviewed_nonrefundable_credits=1)):
            with self.assertRaises(ValueError):
                F1040(dict(data,**conflict))
        data['pass_throughs'][0]['basis_7203_reviewed']=False
        with self.assertRaises(ValueError):
            F1040(data)


class OklahomaTableTests(unittest.TestCase):
    def test_table_continuity_and_official_examples(self):
        rows=tax_table()
        self.assertEqual(len(rows),1826)
        self.assertEqual((rows[0][0],rows[-1][1]),(0,95000))
        self.assertTrue(all(a[1]==b[0] for a,b in zip(rows,rows[1:])))
        self.assertEqual(oklahoma_tax(14793,'joint'),235)  # packet example, page 25
        for low, high, single, joint in rows:
            for value in (low,high-1):
                self.assertEqual(oklahoma_tax(value,'single'),single)
                self.assertEqual(oklahoma_tax(value,'head'),joint)
        self.assertEqual(oklahoma_tax(95000,'single'),4060)
        self.assertEqual(oklahoma_tax(95000,'joint'),3845)

    def test_511_credits_and_separate_payments(self):
        f=wage_return(50000,dependents=dict(children=1,eligibility_reviewed=True))
        result=resident_511(f,exemptions=2,withholding=2000,estimated_payments=100)
        self.assertEqual(result['15'],110)
        self.assertEqual(result['payments'],2100)
        with self.assertRaises(ValueError):
            resident_511(f,exemptions=2,payments=100,withholding=100)

    def test_511_eic_and_hsa_safeguards(self):
        f=wage_return(20000,reviewed_eitc=1000)
        with self.assertRaises(NotImplementedError):
            resident_511(f,exemptions=1)
        self.assertEqual(resident_511(f,exemptions=1,reviewed_ok_eic_base=800)['28'],40)
        f=F1040(dict(hsa=[dict(coverage='none',full_year_eligible=True,
                              distributions=1000,qualified_expenses=0)]))
        with self.assertRaises(NotImplementedError):
            resident_511(f,exemptions=1)
        self.assertEqual(resident_511(f,exemptions=1,reviewed_hsa_additional_tax=100)['14'],100)

    def test_511_d_limit_and_medical_charity_exceptions(self):
        f=wage_return(100000,schedule_a=dict(eligibility_reviewed=True,medical=15000,
            income_or_sales_tax=10000,mortgage_interest_allowed=30000,cash_public_charity=5000))
        self.assertEqual(f.deduction,52000)
        self.assertEqual(schedule_511_d(f,10000),29000)
        result=resident_511(f,exemptions=1,reviewed_state_income_tax_in_salt=10000)
        self.assertEqual(result['13'],70000)
        with self.assertRaises(ValueError):
            schedule_511_d(f,10001)

    def test_511_credit_proration_and_duplicates(self):
        f=wage_return(80000,dependents=dict(children=1,eligibility_reviewed=True))
        result=resident_511(f,exemptions=2,reviewed_subtractions=20000)
        self.assertEqual(result['15'],83)
        with self.assertRaises(ValueError):
            resident_511(f,exemptions=2,reviewed_credits=100)


if __name__=='__main__':
    unittest.main()
