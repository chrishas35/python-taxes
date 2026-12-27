from common import annual_calculation
from form import Form, FilingStatus
from common import number
from supporting import child_credits

class F8812(Form):
    @annual_calculation
    def __init__(f, inputs, f1040, available, earned):
        super().__init__(inputs)
        data = inputs.get('dependents')
        if data is None:
            data = dict(children=inputs.get('qualifying_children',0),other_dependents=inputs.get('other_dependents',0),eligibility_reviewed=True)
        f.details = child_credits(data,(number(f1040['11a']),400000 if inputs['status']==FilingStatus.JOINT else 200000),number(available),number(earned))
        f['14'],f['27'] = f.details['nonrefundable'],f.details['refundable']
        f.details.update(nonrefundable=f['14'],refundable=f['27'])
        f.must_file = bool(data.get('children') or data.get('other_dependents'))

    def title(f):
        return 'Schedule 8812'
