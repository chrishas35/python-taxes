from common import annual_calculation
from form import Form, FilingStatus
from common import number
from supporting import business_credit_limit

class F3800(Form):
    @annual_calculation
    def __init__(f, inputs, f1040, sched_e, amt, personal):
        super().__init__(inputs)
        data = sched_e.allocations
        f.details = dict(allowed=inputs.get('reviewed_general_business_credit',0),unused=None)
        if data['credits'] and 'reviewed_general_business_credit' not in inputs:
            if inputs['status']==FilingStatus.SEPARATE or inputs.get('reviewed_nonrefundable_credits') or data['unclassified_credits']:
                raise NotImplementedError('Form 3800 category/MFS/credit allocation needs reviewed allowed amount')
            f.details = business_credit_limit(number(data['general_credits']), number(data['specified_credits']),
                number(f1040['16']),number(amt['11']),number(amt['9']),number(personal))
        f['38'] = f.details['allowed']
        if f['38'] > max(0,f1040['18']-personal):
            raise ValueError('Business credit exceeds remaining income tax')
        if f['38'] and inputs.get('reviewed_nonrefundable_credits'):
            raise ValueError('Business credit cannot mix with unclassified reviewed pool')
        f.details['allowed'] = f['38']
        f.must_file = bool(f['38'] or data['credits'])

    def title(f):
        return 'Form 3800 (scoped Part II limits)'
