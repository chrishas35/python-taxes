from common import annual_calculation
from okform import OKForm
from common import number

class OK511D(OKForm):
    @annual_calculation
    def __init__(f, inputs, federal):
        super().__init__(inputs)
        config=inputs.get('ok',{})
        supplied=config.get('reviewed_ok_itemized')
        allocation=config.get('reviewed_state_income_tax_in_salt')
        if allocation is not None and supplied is not None:
            raise ValueError('Use calculated 511-D or reviewed total, not both')
        if not federal.props['itemized']:
            if supplied is not None or allocation is not None: raise ValueError('Federal/state itemizing choices must agree')
            return
        f.must_file=True
        if supplied is not None:
            if number(supplied)<0: raise ValueError('Oklahoma itemized total cannot be negative')
            f['11']=supplied
            return
        if allocation is None: raise ValueError('Provide reviewed state income/sales tax allocation or 511-D total')
        sa=next(x for x in federal.forms if x.__class__.__name__=='F1040sa')
        if 'reviewed_itemized' in federal.inputs: raise ValueError('Calculated federal Schedule A required for 511-D')
        if number(allocation)<0 or number(allocation)>sa['5e']: raise ValueError('Invalid income/sales tax allocation within allowed SALT')
        f['1']=federal['12e']
        f['2']=allocation
        f['3']=f['1']-f['2']
        f['4']=sa['4']; f['5']=sa['14']
        f['6']=f['3']-f['4']-f['5']
        f['8']=17000
        if f['6']>f['8']:
            f['9']=f['4']; f['10']=f['5']
            f['11']=max(0,f['8']+f['9']+f['10'])
        else:
            f['11']=max(0,f['3'])

    def title(f): return 'Schedule 511-D'
