from common import annual_calculation
from form import Form
from common import number
from supporting import qbi_deduction

class F8995(Form):
    @annual_calculation
    def __init__(f, inputs, f1040, sched_d, qbi, active_qbi):
        super().__init__(inputs)
        f['2'] = qbi
        f['3'] = inputs.get('qbi_loss_carryforward', 0)
        if f['3'] > 0:
            raise ValueError('QBI loss carryforward must be negative')
        f['4'] = max(0, f['2'] + f['3'])
        preferred = f1040['3a'] + max(0,min(sched_d['15'],sched_d['16']))
        f.details = dict(deduction=inputs.get('reviewed_qbi_deduction',0),loss_carryforward=0)
        if 'reviewed_qbi_deduction' not in inputs and (qbi or inputs.get('pass_throughs') or any(inputs.get('business_income',[]) if isinstance(inputs.get('business_income'),list) else [inputs.get('business_income',0)]) or inputs.get('reit_dividends') or f['3']):
            f.details = qbi_deduction(number(f['2']),number(active_qbi),
                number(inputs.get('reit_dividends',0)),number(f['3']),
                number(max(0,f1040['11b']-f1040['12e']-f1040['13b'])), number(preferred),inputs['status'])
        f['15'] = f.details['deduction']
        f.details['deduction'] = f['15']
        f.must_file = bool(f['15'] or qbi or f['3'])

    def title(f):
        return 'Form 8995 (reviewed 8995-A transfer when supplied)'
