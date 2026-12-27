from common import annual_calculation
from form import Form


class F8995(Form):
    @annual_calculation
    def __init__(f, inputs, f1040, sched_d, qbi=None, active_qbi=None):
        super().__init__(inputs)
        if qbi is None:
            qbi=f1040['s1_3']-f1040['s1_15']
        if active_qbi is None:
            active_qbi=qbi
        f['2']=qbi
        f['3']=inputs.get('qbi_loss_carryforward',0)
        if f['3']>0:
            raise ValueError('QBI loss carryforward must be negative')
        f['4']=max(0,f['2']+f['3'])
        f['5']=f['4']*.2
        f['6']=inputs.get('reit_dividends',0)
        f['8']=f['6']
        f['9']=f['8']*.2
        f['10']=f['5']+f['9']
        f['11']=max(0,f1040['11b']-f1040['12e']-f1040['13b'])
        f['12']=f1040['3a']+max(0,min(sched_d['15'],sched_d['16']))
        f['13']=max(0,f['11']-f['12'])
        f['14']=f['13']*.2
        threshold=403500 if inputs['status']==1 else 201775 if inputs['status']==2 else 201750
        has_business=bool(qbi or inputs.get('pass_throughs') or f['3'] or f['6'])
        if has_business and f['11']>threshold and 'reviewed_qbi_deduction' not in inputs:
            raise NotImplementedError('8995-A wage/UBIA/SSTB phase-in needs reviewed QBI deduction')
        deduction=min(f['10'],f['14'])
        if active_qbi>=1000:
            deduction=max(400,deduction)
        f['15']=inputs.get('reviewed_qbi_deduction',deduction)
        f['16']=min(0,f['2']+f['3'])
        f['17']=0
        f.comment.update({'15':'QBI deduction (reviewed 8995-A amount when supplied)',
                          '16':'QBI loss carryforward'})
        f.details=dict(deduction=f['15'],loss_carryforward=f['16'])
        f.must_file=bool(f['15'] or has_business)

    def title(f):
        return 'Form 8995 (scoped simplified computation)'
