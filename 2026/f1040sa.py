from common import annual_calculation
from decimal import Decimal as D
from form import Form, FilingStatus
from common import number, dollars
from supporting import schedule_a

class F1040sa(Form):
    @annual_calculation
    def __init__(f, inputs, f1040):
        super().__init__(inputs)
        data = inputs.get('schedule_a')
        if data is None:
            # Upstream numbered Schedule A inputs. Mortgage amounts are already limited.
            data = dict(eligibility_reviewed=True, medical=f['1'],
                income_or_sales_tax=inputs.get('state_withholding', 0) + inputs.get('extra_state_tax_payments', 0),
                property_tax=f['5b'] + f['5c'], mortgage_interest_allowed=f['8a']+f['8b']+f['8c']+f['9'],
                cash_public_charity=f['11'], noncash_public_charity_50=f['12'])
        if f['9']:
            raise NotImplementedError('Investment interest requires reviewed regular and AMT itemized totals')
        f.details = schedule_a(data, number(f1040['11b']), inputs['status'] == FilingStatus.SEPARATE)
        f['1'] = data.get('medical', 0)
        f['2'] = f1040['11b']
        f['3'] = number(f['2']) * D('.075')
        f['4'] = max(0, f['1'] - f['3'])
        f['5a'] = data.get('income_or_sales_tax', 0)
        if 'schedule_a' in inputs:
            f['5b'] = data.get('property_tax', 0)
        f['5d'] = f.rowsum(['5a', '5b', '5c'])
        f['5e'] = min(f['5d'], f.details['salt_cap'])
        f.comment['5e'] = 'SALT deduction'
        f['7'] = f['5e']
        if 'schedule_a' in inputs:
            f['8a'] = data.get('mortgage_interest_allowed', 0)
        f['10'] = f['8a'] if 'schedule_a' in inputs else (f.rowsum(['8a', '8b', '8c', '9']) or 0)
        f['11'] = data.get('cash_public_charity', 0)
        f['12'] = data.get('noncash_public_charity_50', 0)
        # Validate gifts and recompute the floor from effective numbered lines.
        effective = dict(data, medical=f['1'], income_or_sales_tax=f['5a'],
            property_tax=f['5b']+f['5c'], mortgage_interest_allowed=f['10'],
            cash_public_charity=f['11'], noncash_public_charity_50=f['12'])
        f.details = schedule_a(effective, number(f1040['11b']), inputs['status'] == FilingStatus.SEPARATE)
        f['14'] = f.details['charity']
        f['17'] = f.rowsum(['4', '7', '10', '14'])
        if 'reviewed_itemized' in inputs:
            f['17'] = inputs['reviewed_itemized']
        f.details.update(salt=f['5e'], medical=f['4'], charity=f['14'], total=f['17'])
        f.props['SALT_capped'] = f['5d'] > f['5e']

    def title(f):
        return 'Schedule A'
