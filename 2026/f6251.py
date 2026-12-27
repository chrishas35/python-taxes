from common import annual_calculation, number
from decimal import Decimal as D
from form import Form

class F6251(Form):
    @annual_calculation
    def __init__(f, inputs, f1040, sched_a, sched_d, amt_sched_d=None):
        super().__init__(inputs)
        if amt_sched_d is not None and amt_sched_d is not sched_d:
            raise NotImplementedError('Different AMT capital basis requires reviewed AMT adjustment')
        idx=inputs['status']
        itemizes=f1040.props['itemized']
        if itemizes and 'reviewed_itemized' in inputs and 'reviewed_amt_itemized' not in inputs:
            raise ValueError('Reviewed itemized deductions require reviewed_amt_itemized')
        if inputs.get('reviewed_additional_deductions') and 'reviewed_amt_additional_deductions' not in inputs:
            raise ValueError('Additional deductions need explicit AMT counterpart')
        amt_itemized=(inputs['reviewed_amt_itemized'] if 'reviewed_itemized' in inputs else sched_a['17']-sched_a['5e']) if itemizes else 0
        # Section 68 does not apply for AMT. External deduction differences are explicit.
        f['1a']=f1040['14']
        f['1b']=f1040['11b']-f['1a']
        f['2a']=f1040['12e']-amt_itemized
        f['2g']=inputs.get('private_activity_bond_interest',0)
        f['3']=inputs.get('reviewed_amt_adjustments',0)+inputs.get('reviewed_additional_deductions',0)-inputs.get('reviewed_amt_additional_deductions',0)
        amti=f['1b']+f['2a']+f['2g']+f['2i']+f['3']
        exemption=[90100,140200,70100,90100,140200][idx]
        phaseout=1000000 if idx in (1,4) else 500000
        if idx==2:
            amti+=min(exemption,max(0,amti-(phaseout+2*exemption))*.5)
        f['4']=amti
        f['5']=max(0,exemption-max(0,f['4']-phaseout)*.5)
        f['6']=max(0,f['4']-f['5'])
        switch=122250 if idx==2 else 244500
        def tax(value):
            return min(value,switch)*D('.26')+max(0,value-switch)*D('.28')
        excess=number(f['6'])
        regular_preferred=f1040['3a']+max(0,min(sched_d['15'],sched_d['16']))
        preferred=number(min(f['6'],regular_preferred))
        ordinary=excess-preferred
        regular_ordinary=number(max(0,f1040['15']-regular_preferred))
        limits=f1040.CAPITAL[idx]
        zero=min(preferred,max(0,limits[0]-regular_ordinary))
        fifteen=min(preferred-zero,max(0,limits[1]-max(regular_ordinary,limits[0])))
        f['7']=min(tax(excess),tax(ordinary)+fifteen*D('.15')+(preferred-zero-fifteen)*D('.20'))
        f['9']=f['7']
        f['10']=f1040['16']
        f['11']=max(0,f['9']-f['10'])
        f.details=dict(amti=f['4'],exemption=f['5'],tentative=f['9'])
        f.must_file=bool(f['11'] or inputs.get('reviewed_amt_adjustments') or f['2i'])
        f.props['AMT']=bool(f['11'])

    def title(f): return 'Form 6251'
