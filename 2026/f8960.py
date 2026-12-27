from common import annual_calculation
from decimal import Decimal as D
from form import Form
from common import number

class F8960(Form):
    @annual_calculation
    def __init__(f, inputs, f1040, sched_e):
        super().__init__(inputs)
        deduction = inputs.get('reviewed_niit_deductions',0)
        if deduction and (not f1040.props['itemized'] or deduction > f1040['12e']):
            raise ValueError('NIIT deduction requires reviewed allocation within allowed itemized deductions')
        f['1'], f['2'] = f1040['2b'], f1040['3b']
        f['4a'] = sched_e.allocations['passive'] + inputs.get('reviewed_niit_schedule_e',0)
        f['5a'] = f1040['7a']
        f['8'] = f.rowsum(['1','2','4a','5a'])
        f['11'] = deduction
        f['12'] = max(0,f['8']-f['11'])
        f['13'] = f1040['11b']
        f['14'] = [200000,250000,125000,200000,250000][inputs['status']]
        f['15'] = max(0,f['13']-f['14'])
        f['16'] = min(f['12'],f['15'])
        f['17'] = number(f['16'])*D('.038')
        f.must_file = bool(f['17'])

    def title(f):
        return 'Form 8960'
