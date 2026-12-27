"""Scoped 2026 resident Form 511 using the official tax table and worksheet."""
from decimal import Decimal, ROUND_HALF_UP
import csv
from functools import lru_cache
from pathlib import Path
from f1040 import STATUSES, dollars
from common import number, schema, annual_calculation
from form import FilingStatus
from okform import OKForm
from ok511d import OK511D
from ok511fg import OK511F, OK511G


@lru_cache(maxsize=1)
def tax_table():
    with Path(__file__).with_name('ok_tax_table.csv').open() as stream:
        return tuple(tuple(int(row[k]) for k in ('at_least', 'less_than', 'single_separate', 'joint_head_widow'))
                     for row in csv.DictReader(stream))


def oklahoma_tax(taxable, status, disable_rounding=False):
    taxable = number(taxable)
    if not disable_rounding:
        taxable = taxable.quantize(Decimal(1),rounding=ROUND_HALF_UP)
    if taxable < 0:
        raise ValueError('Taxable income cannot be negative')
    idx = STATUSES.index(status) if isinstance(status,str) else status
    if taxable < 95000:
        for low, high, single, joint in tax_table():
            if low <= taxable < high:
                return single if idx in (0, 2) else joint
        raise ValueError('Incomplete Oklahoma tax table')
    tax=(4060 if idx in (0,2) else 3845)+(taxable-95000)*Decimal('.045')
    return tax if disable_rounding else int(tax.quantize(Decimal(1),rounding=ROUND_HALF_UP))


def schedule_511_d(federal, reviewed_state_income_tax_in_salt):
    """Final 2026 511-D; reviewer allocates capped federal SALT to income/sales tax."""
    if not federal.itemizes or federal.schedule_a is None:
        raise ValueError('Calculated federal Schedule A required for 511-D')
    removed = dollars(reviewed_state_income_tax_in_salt)
    if number(reviewed_state_income_tax_in_salt) < 0 or removed > federal.schedule_a['salt']:
        raise ValueError('Invalid state income/sales tax allocation within allowed federal SALT')
    medical = federal.schedule_a['medical']
    charity = federal.schedule_a['charity']
    after_state_tax = federal.deduction - removed
    limited_other = after_state_tax - medical - charity
    return max(0, min(17000,limited_other) + medical + charity)


OK_KEYS = {'exemptions','reviewed_subtractions','reviewed_additions','reviewed_adjustments',
    'reviewed_ok_itemized','reviewed_credits','payments','withholding','estimated_payments','use_tax',
    'reviewed_ok_eic_base','reviewed_refundable_credits','reviewed_credits_excludes_calculated',
    'reviewed_refundable_credits_excludes_eitc','reviewed_hsa_additional_tax','reviewed_state_income_tax_in_salt'}

class OK511(OKForm):
    """Full-year residents only; federal Form 1040 must be calculated first."""
    @annual_calculation
    def __init__(f, inputs, federal):
        config=dict(inputs.get('ok',{}))
        schema(config,OK_KEYS)
        for key,value in config.items():
            if value is not None and not key.endswith(('excludes_calculated','excludes_eitc')):
                if number(value)<0: raise ValueError(key+' must be nonnegative')
        exemptions=config.get('exemptions',inputs.get('exemptions',0))
        if number(exemptions)<0 or int(exemptions)!=exemptions: raise ValueError('Integral nonnegative exemptions required')
        if config.get('payments') and (config.get('withholding') or config.get('estimated_payments') or inputs.get('state_withholding')):
            raise ValueError('Use combined payments or separate withholding/estimates')
        allowed={'1','2','3','5','6','7','8','9','10','11','12','13','14a','14b','14','15','17','18','19','20','21','22','23','28','31','33','34','38','39','42'}
        schema(inputs.get('OK511',{}),allowed)
        for name,limit in [('OK511A',18),('OK511B',10),('OK511C',7)]:
            schema(inputs.get(name,{}),{str(x) for x in range(1,limit+1)})
        for name,allowed_lines in [('OK511D',{str(x) for x in range(1,12)}),('OK511F',{'1','2','3','4','5','7'}),('OK511G',{'1','2','4'})]:
            schema(inputs.get(name,{}),allowed_lines)
        super().__init__(inputs)
        f.must_file=True; f.filing_ready=False; f.addForm(f)
        f['1']=federal['11a']; f.comment['1']='Federal AGI'
        # A/B/C eligibility is externally reviewed; their numbered lines are transfers.
        for name,last,total,key in [('OK511A',18,'2','reviewed_subtractions'),('OK511B',10,'6','reviewed_additions'),('OK511C',7,'8','reviewed_adjustments')]:
            if name in inputs and key in config: raise ValueError('Duplicate state schedule inputs')
            child=f.addForm(ReviewedSchedule(inputs,name,last,config.get(key)))
            f[total]=child[str(last)]
        f['3']=f['1']-f['2']; f['5']=f['3']
        f['7']=f['5']+f['6']; f['9']=f['7']-f['8']
        d=f.addForm(OK511D(inputs,federal))
        f['10']=d['11'] if federal.props['itemized'] else [6350,12700,6350,9350,12700][federal.inputs['status']]
        f['11']=1000*exemptions
        f['12']=f['10']+f['11']
        f['13']=max(0,f['9']-f['12'])
        f['14a']=oklahoma_tax(f['13'],federal.inputs['status'],f.disable_rounding)
        if any(h['taxable'] for h in federal.hsa) and config.get('reviewed_hsa_additional_tax') is None:
            raise NotImplementedError('Taxable HSA distributions require reviewed state additional tax')
        f['14b']=config.get('reviewed_hsa_additional_tax',0)
        f['14']=f['14a']+f['14b']
        g=f.addForm(OK511G(inputs,federal,f)); credit=f.addForm(OK511F(inputs,federal,g.ratio))
        f['15']=credit['7']
        if config.get('reviewed_credits') and f['15'] and config.get('reviewed_credits_excludes_calculated') is not True:
            raise ValueError('Reviewed credits must exclude calculated 511-F credit')
        f['17']=config.get('reviewed_credits',0)
        f['18']=max(0,f['14']-f['15']-f['17'])
        f['19']=config.get('use_tax',0)
        f['20']=f['18']+f['19']
        f['21']=config.get('withholding',inputs.get('state_withholding',0))
        f['22']=config.get('estimated_payments',0)
        f['23']=config.get('payments',0)
        f['28']=g['4']
        if config.get('reviewed_refundable_credits') and f['28'] and config.get('reviewed_refundable_credits_excludes_eitc') is not True:
            raise ValueError('Refundable credits must exclude calculated EITC')
        # Unclassified external refundable pool is a planning transfer, not a filed line.
        f['31']=f.rowsum(['21','22','23','28'])+config.get('reviewed_refundable_credits',0)
        f['33']=f['31']
        f['34']=max(0,f['33']-f['20']); f['38']=f['34']
        f['39']=max(0,f['20']-f['33']); f['42']=f['39']
        f.comment.update({'13':'Oklahoma taxable income','14':'Oklahoma income tax','20':'Tax including use tax','21':'Oklahoma withholding','33':'Payments and credits','38':'Refund','42':'Amount owed'})
        f.warnings=['Planning only; residency, eligibility and omitted special tax/credits require review.','511-EIC base uses 2020 eligibility rules.']

    def title(f): return 'Form 511'

    def tax_due(f): return f['20']-f['33']

class ReviewedSchedule(OKForm):
    @annual_calculation
    def __init__(f, inputs, name, last, reviewed):
        # Preserve named nested input conventions while keeping review status explicit.
        super().__init__(dict(disable_rounding=inputs.get('disable_rounding',False)))
        f.name=name
        rows=inputs.get(name,{})
        for key,value in rows.items(): f[key]=value
        f.overrides=dict(rows)
        f[str(last)]=reviewed if reviewed is not None else (f.rowsum([str(x) for x in range(1,last)]) or 0)
        f.must_file=bool(f[str(last)])

    def title(f): return f.name.replace('OK','Schedule ')+' (reviewed transfers)'


def resident_511(federal, **kwargs):
    """Compatibility summary; new callers should use OK511(inputs, federal)."""
    state=OK511(dict(status=federal.inputs['status'],disable_rounding=federal.disable_rounding,ok=kwargs),federal)
    return dict(state.data,partial_tax_after_reviewed_credits=state['20'],payments=state['33'],
                partial_balance=state.tax_due(),filing_ready=False,warnings=state.warnings)
