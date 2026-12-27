"""Synthetic 2026 single, joint and ISO-AMT planning scenarios."""
import json
from f1040 import F1040
from form import FilingStatus
from ok511 import OK511


def scenario(joint=False, iso=0):
    wages = [100000,100000] if joint else 100000
    inputs = dict(status=FilingStatus.JOINT if joint else FilingStatus.SINGLE, wages=wages,
        wages_medicare=wages, wages_ss=wages,
        medicare_withheld=[1450,1450] if joint else 1450,
        business_income=[5000,0] if joint else 5000,
        business_qbi_reviewed=True, taxable_interest=1500, tax_exempt_interest=700,
        dividends=3000, qualified_dividends=2000, capital_gain_long=5500,
        nonitemizer_cash_charity=500,
        reviewed_amt_adjustments=iso,
        schedule_a=dict(income_or_sales_tax=21000 if joint else 11000,
                        cash_public_charity=500,eligibility_reviewed=True))
    if joint and not iso:
        inputs['dependents'] = dict(children=1,eligibility_reviewed=True)
    federal = F1040(inputs)
    state = OK511(dict(inputs,exemptions=2 if joint else 1),federal)
    return dict(status=inputs['status'],iso_adjustment=iso,agi=federal.agi,
                regular_tax=federal.regular_tax,amt=federal.amt_tax,
                se_tax=federal.se_tax,qbi=federal.qbi['deduction'],
                total_tax=federal.total_tax,ok_tax=state['14'],filing_ready=False)


if __name__ == '__main__':
    print(json.dumps([scenario(),scenario(True),scenario(True,100000)],indent=2))
