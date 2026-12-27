from common import annual_calculation
from form import Form, FilingStatus
from common import number
from supporting import care_credit

class F2441(Form):
    @annual_calculation
    def __init__(f, inputs, earned):
        super().__init__(inputs)
        f.inputs, f.earned = inputs, list(map(number, earned))
        f.details = dict(taxable=0,credit=0,excluded=0)
        if 'care' in inputs:
            # Benefits and earned limits precede AGI; rate is finalized in part2.
            f.details = care_credit(inputs['care'], 0, f.earned,
                inputs['status']==FilingStatus.JOINT, inputs['status']==FilingStatus.SEPARATE)
        f['26'] = f.details['taxable']
        f['25'] = f.details['excluded']
        f.must_file = 'care' in inputs

    def part2(f, f1040):
        return f._part2(f.inputs, f1040)

    @annual_calculation
    def _part2(f, inputs, f1040):
        if f.must_file:
            f.details = care_credit(f.inputs['care'], number(f1040['11a']), f.earned,
                f.inputs['status']==FilingStatus.JOINT, f.inputs['status']==FilingStatus.SEPARATE)
        f['9'] = f.details['credit']
        f['11'] = min(f['9'], f1040['18'])
        f.details.update(taxable=f['26'], credit=f['9'], allowed_credit=f['11'])
        return f['11']

    def title(f):
        return 'Form 2441'
