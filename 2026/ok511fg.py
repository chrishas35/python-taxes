from common import annual_calculation
from decimal import Decimal as D
from okform import OKForm
from common import number

class OK511G(OKForm):
    @annual_calculation
    def __init__(f, inputs, federal, state):
        super().__init__(inputs)
        base=inputs.get('ok',{}).get('reviewed_ok_eic_base')
        if base is None and federal['27a']: raise NotImplementedError('511-EIC uses 2020 eligibility; supply reviewed base')
        if base is not None and number(base)<0: raise ValueError('EITC base cannot be negative')
        agi, federal_agi=state['7'],federal['11a']
        if (base or federal['19'] or federal['28'] or federal['s3_2']) and federal_agi<=0: raise NotImplementedError('Nonpositive federal AGI ratio requires review')
        f.ratio=min(1,max(0,agi/federal_agi)) if federal_agi>0 else 1
        f['1']=base or 0
        f['2']=number(f['1'])*D('.05')
        # Ratios are not whole-dollar lines; preserve their precision.
        f.data['3']=f.ratio
        f['4']=number(f['2'])*number(f.ratio)
        f.must_file=bool(base)

    def title(f): return 'Schedule 511-G (reviewed 511-EIC base)'

class OK511F(OKForm):
    @annual_calculation
    def __init__(f, inputs, federal, ratio):
        super().__init__(inputs)
        if federal['11a']>100000: return
        f['1']=federal['s3_2']
        f['2']=number(f['1'])*D('.20')
        f['3']=federal['19']+federal['28']
        f['4']=number(f['3'])*D('.05')
        f['5']=max(f['2'],f['4'])
        f.data['6']=ratio
        f['7']=number(f['5'])*number(ratio)
        f.must_file=bool(f['7'])

    def title(f): return 'Schedule 511-F'
