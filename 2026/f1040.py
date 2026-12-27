"""2026 annual Form 1040 planning graph. Final filing worksheets remain limited."""
from decimal import Decimal
from copy import copy
from form import Form, FilingStatus
from common import number, amount, count, schema, checked, dollars, annual_calculation
from f1040sse import F1040sse
from f8959 import F8959
from f1040sa import F1040sa
from f1040sd import F1040sd
from f1040se import F1040se
from f8889 import F8889
from f2441 import F2441
from f8995 import F8995
from f6251 import F6251
from f8960 import F8960
from f8812 import F8812
from f3800 import F3800


def status_index(status):
    if isinstance(status, str):
        return STATUSES.index(status)
    if type(status) is not int or status not in range(5):
        raise ValueError('status must be a FilingStatus value')
    return status

STATUSES = ('single', 'joint', 'separate', 'head', 'widow')
STANDARD = (16100, 32200, 16100, 24150, 32200)
BRACKETS = (
    (12400, 50400, 105700, 201775, 256225, 640600),
    (24800, 100800, 211400, 403550, 512450, 768700),
    (12400, 50400, 105700, 201775, 256225, 384350),
    (17700, 67450, 105700, 201750, 256200, 640600),
    (24800, 100800, 211400, 403550, 512450, 768700),
)
CAPITAL = ((49450, 545500), (98900, 613700), (49450, 306850),
           (66200, 579600), (98900, 613700))


def ordinary_tax(income, status):
    """Rate-schedule estimate; does not substitute for the IRS tax table."""
    result = Decimal(0)
    previous = 0
    for ceiling, rate in zip((*BRACKETS[status_index(status)], float('inf')),
                             ('0.10', '0.12', '0.22', '0.24', '0.32', '0.35', '0.37')):
        result += Decimal(max(0, min(income, ceiling) - previous)) * Decimal(rate)
        if income <= ceiling:
            break
        previous = ceiling
    return result



LEGACY_KEYS = {'reviewed_itemized', 'reviewed_niit_deductions', 'reviewed_amt_itemized', 'wages', 'qualified_dividends', 'short_gain', 'reviewed_adjustments', 'withholding', 'business_profit', 'reviewed_amt_additional_deductions', 'dependent', 'reviewed_niit_schedule_e', 'long_gain', 'wages_medicare', 'qbi_loss_carryforward', 'reviewed_additional_deductions', 'nonitemizer_cash_charity', 'medicare_withheld', 'schedule_a', 'reviewed_qbi_deduction', 'reviewed_amt_adjustments', 'reviewed_other_taxes', 'status', 'reviewed_eitc', 'reviewed_general_business_credit', 'reviewed_refundable_credits', 'transactions', 'reit_dividends', 'kiddie_tax_exempt', 'hsa', 'business_qbi_reviewed', 'age_blind_count', 'reviewed_adjustments_excludes_calculated', 'taxable_interest', 'reviewed_other_taxes_excludes_calculated', 'dividends', 'reviewed_nonrefundable_credits', 'care', 'reviewed_schedule_e', 'dependents', 'private_activity_bond_interest', 'wages_ss', 'pass_throughs', 'tax_exempt_interest', 'spouse_itemizes', 'estimated_payments'}

FORM_LINES = {
    'F1040': {'1a','1e','2a','2b','3a','3b','7a','8','9','10','11a','11b','12e','13a','13b','14','15','16','17','18','19','20','21','22','23','24','25a','25b','25c','25d','26','27a','28','31','32','33','34','37',
              's1_1','s1_3','s1_5','s1_7','s1_8f','s1_10','s1_13','s1_15','s1_26','s2_2','s2_4','s2_11','s2_12','s2_17c','s2_21','s3_1','s3_2','s3_6a','s3_6z','s3_8','s3_11','s3_15'},
    'F1040sa': {'1','2','3','4','5a','5b','5c','5d','5e','7','8a','8b','8c','9','10','11','12','14','17'},
    'F1040sd': {'1','2','3','4','5','6','7','8','9','10','11','12','13','14','15','16','21'},
    'F1040se': {'32','41'}, 'F8949': {'short','long'},
    'F1040sse': {'2','3','4a','4c','6','7','8a','8d','9','10','11','12','13'},
    'F8959': {'1','4','5','6','7','8','9','10','11','12','13','18','19','20','21','22','24'}, 'F8889': {'13','16','17b'},
    'F2441': {'9','11','25','26'}, 'F8995': {'2','3','4','5','6','8','9','10','11','12','13','14','15','16','17'},
    'F6251': {'1a','1b','2a','2g','2i','3','4','5','6','7','9','10','11'},
    'F8960': {'1','2','4a','5a','8','11','12','13','14','15','16','17'},
    'F8812': {'14','27'}, 'F3800': {'38'},
}
STATE_KEYS = {'ok','OK511','OK511A','OK511B','OK511C','OK511D','OK511F','OK511G'}
ANNUAL_KEYS = {'exemptions','qualifying_children','other_dependents','can_be_dependent',
    'age_blind_boxes','business_income','business_expenses','capital_gain_short','capital_loss_short',
    'capital_gain_long','capital_loss_long','capital_gain_dist','capital_gain_carryover_short',
    'capital_gain_carryover_long','state_withholding','extra_state_tax_payments','itemize_deductions',
    'state_refund_taxable','unemployment','disable_rounding','ss_withheld'}


def normalize(inputs):
    schema(inputs, LEGACY_KEYS | ANNUAL_KEYS | set(FORM_LINES) | STATE_KEYS)
    inputs = dict(inputs)
    inputs['status'] = idx = status_index(inputs.get('status', FilingStatus.SINGLE))
    for name, allowed in FORM_LINES.items():
        if name in inputs:
            rows = inputs[name] if isinstance(inputs[name],list) else [inputs[name]]
            if isinstance(inputs[name],list) and (name not in ('F8889','F1040sse') or len(rows)!=(2 if idx==1 else 1)):
                raise ValueError('Separate spouse override records required only for 8889/SE')
            for row in rows:
                schema(row, allowed)
                for value in row.values():
                    if value is not None: number(value)
    aliases = {'dependent':'can_be_dependent','age_blind_count':'age_blind_boxes',
               'business_profit':'business_income','short_gain':'capital_gain_short','long_gain':'capital_gain_long'}
    for old,new in aliases.items():
        if old in inputs:
            if new in inputs: raise ValueError('Duplicate input aliases: '+old+' and '+new)
            inputs[new] = inputs.pop(old)
    for flag in ('can_be_dependent','spouse_itemizes','business_qbi_reviewed','disable_rounding',
                 'reviewed_other_taxes_excludes_calculated','kiddie_tax_exempt',
                 'reviewed_adjustments_excludes_calculated','itemize_deductions'):
        if flag in inputs and type(inputs[flag]) is not bool:
            raise ValueError(flag+' must be boolean')
    structured = set(FORM_LINES) | STATE_KEYS | {'status','wages','wages_ss','wages_medicare','business_income',
        'business_expenses','medicare_withheld','ss_withheld','estimated_payments','pass_throughs',
        'schedule_a','transactions','hsa','care','dependents'}
    flags = {'can_be_dependent','spouse_itemizes','business_qbi_reviewed','disable_rounding',
        'reviewed_other_taxes_excludes_calculated','kiddie_tax_exempt',
        'reviewed_adjustments_excludes_calculated','itemize_deductions'}
    signed = {'capital_gain_short','capital_gain_long','capital_gain_carryover_short','capital_gain_carryover_long',
        'reviewed_schedule_e','reviewed_amt_adjustments','reviewed_niit_schedule_e','qbi_loss_carryforward'}
    for key in inputs.keys()-structured-flags:
        if key in ('age_blind_boxes','qualifying_children','other_dependents','exemptions'): count(inputs,key)
        else: amount(inputs,key,signed=key in signed)
    if count(inputs,'age_blind_boxes') > (4 if idx==1 else 2): raise ValueError('Invalid age/blind count')
    for key in ('wages','wages_ss','wages_medicare','business_income','business_expenses','medicare_withheld','ss_withheld'):
        value = inputs.get(key,[0,0] if idx==1 else 0)
        if idx==1:
            if not isinstance(value,(list,tuple)):
                if key=='wages' and any(k in inputs for k in ('business_income','pass_throughs','care')):
                    raise ValueError('Separate spouse wages required for business/pass-through/care')
                if key not in ('wages','wages_medicare') and value:
                    raise ValueError(key+' requires separate spouse values')
                value=[value,0]
            if len(value)!=2: raise ValueError(key+' requires two spouse values')
            inputs[key] = [float(number(v)) for v in value]
        else:
            inputs[key] = float(number(value))
        values = inputs[key] if idx==1 else [inputs[key]]
        if key not in ('business_income',) and any(v<0 for v in values): raise ValueError(key+' must be nonnegative')
    if inputs.get('qualified_dividends',0)>inputs.get('dividends',0): raise ValueError('Qualified dividends must be included in dividends')
    if inputs.get('reit_dividends',0)>inputs.get('dividends',0)-inputs.get('qualified_dividends',0): raise ValueError('REIT dividends must be included in nonqualified dividends')
    if ('transactions' in inputs or 'F8949' in inputs) and any(k in inputs for k in ('capital_gain_short','capital_loss_short','capital_gain_long','capital_loss_long','capital_gain_dist','capital_gain_carryover_short','capital_gain_carryover_long')):
        raise ValueError('Transactions and aggregate capital gains would double count')
    if 'dependents' in inputs and ('qualifying_children' in inputs or 'other_dependents' in inputs):
        raise ValueError('Use annual dependent counts or structured dependents, not both')
    if 'pass_throughs' in inputs and 'reviewed_schedule_e' in inputs: raise ValueError('Cannot mix pass-throughs and reviewed Schedule E')
    if inputs.get('reviewed_schedule_e') and not {'reviewed_niit_schedule_e','reviewed_qbi_deduction'} <= inputs.keys():
        raise ValueError('Reviewed Schedule E needs NIIT allocation and QBI deduction')
    if 'schedule_a' in inputs and ('F1040sa' in inputs or 'reviewed_itemized' in inputs): raise ValueError('Cannot mix alternative Schedule A inputs')
    if ('dependents' in inputs or 'care' in inputs or inputs.get('qualifying_children') or inputs.get('other_dependents')) and ('reviewed_nonrefundable_credits' in inputs or 'reviewed_refundable_credits' in inputs):
        raise ValueError('Calculated credits cannot mix with unclassified reviewed credits')
    if inputs.get('reviewed_other_taxes'): checked(inputs,'reviewed_other_taxes_excludes_calculated')
    if inputs.get('spouse_itemizes') and idx!=2: raise ValueError('spouse_itemizes requires separate status')
    estimates=inputs.get('estimated_payments',[])
    if not isinstance(estimates,(list,tuple)): estimates=[estimates]
    for value in estimates: amount({'value':value},'value')
    inputs['estimated_payments']=estimates
    return inputs


class F1040(Form):
    STD_DED = STANDARD
    AGE_BLIND = (2050,1650,1650,2050,1650)
    BRACKET_RATES = [.10,.12,.22,.24,.32,.35,.37]
    BRACKET_LIMITS = BRACKETS
    CAPGAIN15_LIMITS = [x[0] for x in CAPITAL]
    CAPGAIN20_LIMITS = [x[1] for x in CAPITAL]
    CAPITAL = CAPITAL
    SS_MAX = 11439

    @annual_calculation
    def __init__(f, inputs):
        original = inputs
        inputs = normalize(inputs)
        super().__init__(inputs)
        f.must_file=True
        f.addForm(f)
        f.inputs=inputs
        idx=inputs['status']
        joint=idx==FilingStatus.JOINT
        f.status=STATUSES[idx]  # Convenience label; public input uses FilingStatus.
        f.filing_ready=False
        if any(inputs['wages'] if joint else [inputs['wages']]) and 'wages_medicare' not in original:
            raise ValueError('Explicit W-2 Medicare wages required; Box 1 cannot substitute for Box 5')
        if inputs.get('state_refund_taxable') and 'reviewed_amt_adjustments' not in inputs:
            raise ValueError('Taxable state refund requires reviewed AMT adjustment')
        se = f.addForm(F1040se(inputs))
        data=se.allocations
        profits = [a-b for a,b in zip(inputs['business_income'],inputs['business_expenses'])] if joint else [inputs['business_income']-inputs['business_expenses']]
        if any(profits): checked(inputs,'business_qbi_reviewed')
        se_profits=[profit+data['se_profit'][i] for i,profit in enumerate(profits)]
        if any(se_profits) and 'wages_ss' not in original: raise ValueError('Explicit Social Security wages required for SE')
        sse=[]
        for i,profit in enumerate(se_profits):
            person=copy(inputs)
            person.update(business_income=profit,business_expenses=0,wages_ss=inputs['wages_ss'][i] if joint else inputs['wages_ss'])
            if isinstance(inputs.get('F1040sse'),list): person['F1040sse']=inputs['F1040sse'][i]
            sse.append(f.addForm(F1040sse(person)))
        wages=inputs['wages'] if joint else [inputs['wages']]
        earned=[w+p-row['13'] for w,p,row in zip(wages,se_profits,sse)]
        care=f.addForm(F2441(inputs,earned))
        hsas=[f.addForm(F8889(inputs,i)) for i in range(2 if joint else 1)]
        if inputs.get('F1040',{}).get('1a') and 'wages_medicare' not in original:
            raise ValueError('Wage override requires explicit Medicare wages')
        f.comment.update({'2a':'Tax-exempt interest','2b':'Taxable interest','3a':'Qualified dividends',
                          '3b':'Ordinary dividends','7a':'Capital gain or loss','8':'Additional income',
                          '12e':'Standard or itemized deduction','13a':'QBI deduction',
                          '19':'Child and other dependent credit','23':'Other taxes'})
        f['1a']=f.spouseSum(inputs,'wages'); f.comment['1a']='Wages'
        f['1e']=care['26']
        f['1z']=f.rowsum(['1[a-h]'])
        for line,key in [('2a','tax_exempt_interest'),('2b','taxable_interest'),('3a','qualified_dividends'),('3b','dividends')]:
            f[line]=inputs.get(key,f.get(line))
        sd=f.addForm(F1040sd(inputs))
        # Register the named transaction form in the same flat printing graph.
        for child in sd.forms: f.addForm(child)
        f['7a']=sd['21'] if sd['16']<0 else sd['16']
        f.capital_loss_carryforward=max(0,f['7a']-sd['16'])
        f['s1_1']=inputs.get('state_refund_taxable')
        f['s1_3']=sum(profits)
        f['s1_5']=se['41']
        f['s1_7']=inputs.get('unemployment')
        f['s1_8f']=sum(h['16'] for h in hsas)
        f['s1_10']=f.rowsum(['s1_1','s1_3','s1_5','s1_7','s1_8f'])
        f['8']=f['s1_10']
        f['s1_13']=sum(h['13'] for h in hsas)
        f['s1_15']=sum(row['13'] for row in sse)
        if inputs.get('reviewed_adjustments') and (f['s1_13'] or f['s1_15']): checked(inputs,'reviewed_adjustments_excludes_calculated')
        f['s1_26']=f['s1_13']+f['s1_15']+inputs.get('reviewed_adjustments',0)
        f['9']=f.rowsum(['1z','2b','3b','7a','8'])
        f['10']=f['s1_26']
        f['11a']=f['9']-f['10']; f.comment['11a']='AGI'
        f['11b']=f['11a']
        standard=f.STD_DED[idx]
        if inputs.get('can_be_dependent'):
            standard=min(standard,max(1350,f.earned_income()+450))
            if f['2b']+f['3b']+max(0,sd['16'])>2700: checked(inputs,'kiddie_tax_exempt')
        standard+=inputs.get('age_blind_boxes',0)*f.AGE_BLIND[idx]
        if inputs.get('spouse_itemizes'): standard=0
        sa=f.addForm(F1040sa(inputs,f))
        sa.must_file=inputs.get('itemize_deductions',sa['17']>standard or inputs.get('spouse_itemizes',False))
        f.props['itemized']=sa.mustFile()
        f['12e']=sa['17'] if sa.mustFile() else standard
        f['13b']=inputs.get('reviewed_additional_deductions',0)
        f.nonitemizer_charity=0 if sa.mustFile() else min(inputs.get('nonitemizer_cash_charity',0),2000 if joint else 1000)
        if sa.mustFile() and inputs.get('nonitemizer_cash_charity'): raise ValueError('Nonitemizer charity cannot also be on Schedule A')
        f['13b']+=f.nonitemizer_charity
        if data['qbi_owner_allocation_required'] and 'reviewed_qbi_deduction' not in inputs: raise ValueError('Different partnership SE/QBI amounts need reviewed owner deduction allocation')
        if (inputs.get('reviewed_adjustments') or inputs.get('reviewed_additional_deductions')) and (any(profits) or inputs.get('pass_throughs')) and 'reviewed_qbi_deduction' not in inputs:
            raise ValueError('Owner adjustments require reviewed QBI deduction')
        qbi=f.addForm(F8995(inputs,f,sd,sum(profits)+data['qbi']-f['s1_15'],sum(profits)+data['active_qbi']-f['s1_15']))
        f['13a']=qbi['15']
        f.itemized_reduction=0
        if sa.mustFile():
            f.itemized_reduction=float(dollars(Decimal(2)/37*number(min(sa['17'],max(0,f['11b']-f['13b']-f['13a']-BRACKETS[idx][-1])))))
            adjusted=sa['17']-f.itemized_reduction
            if adjusted<standard and 'itemize_deductions' not in inputs and not inputs.get('spouse_itemizes'):
                sa.must_file=False; f.props['itemized']=False; f.itemized_reduction=0
                adjusted=standard
            f['12e']=adjusted
        f['14']=f['12e']+f['13a']+f['13b']
        f['15']=max(0,f['11b']-f['14']); f.comment['15']='Taxable income'
        f['16']=f.div_cap_gain_tax_worksheet(inputs,sd,True)['25']; f.comment['16']='Regular tax'
        amt=f.addForm(F6251(inputs,f,sa,sd))
        f['s2_2']=amt['11']
        f['17']=f['s2_2']
        f['18']=f['16']+f['17']
        f['s3_2']=care.part2(f)
        # 8812 credit-limit worksheet gives dependent-care credit priority.
        child=f.addForm(F8812(inputs,f,max(0,f['18']-f['s3_2']),sum(earned)+care['26']))
        f['19']=child['14']
        personal=f['19']+f['s3_2']+inputs.get('reviewed_nonrefundable_credits',0)
        business=f.addForm(F3800(inputs,f,se,amt,personal))
        if inputs.get('pass_throughs') and inputs.get('reviewed_general_business_credit',0)>data['credits']:
            raise ValueError('Reviewed business credit exceeds supplied pass-through credits')
        f['s3_6a']=business['38']
        f['s3_6z']=inputs.get('reviewed_nonrefundable_credits',0)
        f['s3_8']=f.rowsum(['s3_1','s3_2','s3_6a','s3_6z'])
        f['20']=f['s3_8']
        f['21']=f['19']+f['20']
        f['22']=max(0,f['18']-f['21'])
        medicare=f.addForm(F8959(inputs,sse if joint else sse[0]))
        niit=f.addForm(F8960(inputs,f,se))
        f['s2_4']=sum(row['12'] for row in sse)
        f['s2_11']=medicare['18']; f['s2_12']=niit['17']
        f['s2_17c']=sum(h['17b'] for h in hsas)
        f['s2_21']=f.rowsum(['s2_4','s2_11','s2_12','s2_17c'])+inputs.get('reviewed_other_taxes',0)
        f['23']=f['s2_21']
        f['24']=f['22']+f['23']; f.comment['24']='Total tax'
        f['25a']=inputs.get('withholding',0)
        f['25c']=medicare['24']
        f['25d']=f.rowsum(['25a','25b','25c'])
        f['26']=sum(inputs['estimated_payments'])
        f['27a']=inputs.get('reviewed_eitc',0)
        f['28']=child['27']
        if inputs.get('ss_withheld'):
            withheld=inputs['ss_withheld'] if joint else [inputs['ss_withheld']]
            f['s3_11']=sum(max(0,x-f.SS_MAX) for x in withheld)
        f['s3_15']=f['s3_11']+inputs.get('reviewed_refundable_credits',0)
        f['31']=f['s3_15']
        f['32']=f.rowsum(['27a','28','31'])
        f['33']=f.rowsum(['25d','26','32']); f.comment['33']='Total payments'
        f['34']=max(0,f['33']-f['24']); f.comment['34']='Refund'
        f['37']=max(0,f['24']-f['33']); f.comment['37']='Amount owed'
        # Convenience summaries are derived from the active numbered-line graph.
        f.agi,f.taxable_income,f.deduction=f['11a'],f['15'],f['12e']
        f.regular_tax,f.total_tax,f.payments=f['16'],f['24'],f['33']
        f.refund,f.amount_due=f['34'],f['37']
        f.itemizes=sa.mustFile(); f.schedule_a=sa.details if f.itemizes else None
        f.se=[dict(net=row['6'],tax=row['12'],deduction=row['13']) for row in sse]
        f.se_tax=f['s2_4']; f.hsa=[dict(deduction=h['13'],taxable=h['16'],tax=h['17b']) for h in hsas]
        f.care=care.details; f.child_credit=child.details; f.qbi=qbi.details
        f.amt=amt.details; f.amt_tax=f['s2_2']; f.business_credit=business.details
        f.additional_medicare=f['s2_11']; f.additional_medicare_withholding=f['25c']; f.niit=f['s2_12']; f.eitc=f['27a']
        f.required_forms=[]
        if f.itemizes and sa.details['form8283_required']: f.required_forms.append('8283: external substantiation/appraisal review')
        if data['form7203_reviewed']: f.required_forms.append('7203: basis reviewed externally; attach when required')
        f.warnings=['Planning rate schedules, not filing tax tables.','Eligibility, basis and special worksheets require external review.']
        if 'medicare_withheld' not in original and any(x>200000 for x in (inputs['wages_medicare'] if joint else [inputs['wages_medicare']])):
            f.warnings.append('Additional Medicare withholding omitted; supply explicit W-2 Box 6.')

    def tax_due(f):
        """Return the tax due on the return (negative for refund, positive for
        balance due.
        """
        return f['24'] - f['33']

    def earned_income(f):
        """Earned income for the purposes of computing the standard deduction.
        """
        return (f.rowsum(['1z', 's1_(3|6|8r|8t|8u)']) or 0) - f['s1_15']

    def unearned_income(f):
        """Unearned income for the purposes of Kiddie Tax. Note that we don't
        simply subtract earned income (above) from the AGI because certain
        income like scholarships is considered "earned" in the case of the
        standard deduction, but "unearned" in the case of Kiddie Tax
        (lines s1_8r and s1_8t).
        """
        return f['9'] + f['s1_24j'] - (f.rowsum(['1z', 's1_(3|6|8a|8d|8u|18)']) or 0)

    def div_cap_gain_tax_worksheet(f, inputs, sched_d, update_props=False):
        w = {}
        w['1'] = f['15']
        w['2'] = f['3a']
        if sched_d.mustFile():
            w['3'] = max(0, min(sched_d['15'], sched_d['16']))
        else:
            w['3'] = f['7a']
        w['4'] = w['2'] + w['3'] # dividends and cap gains
        w['5'] = max(0, w['1'] - w['4']) # ordinary income
        w['6'] = f.CAPGAIN15_LIMITS[inputs['status']]
        w['7'] = min(w['1'], w['6'])
        w['8'] = min(w['5'], w['7'])
        w['9'] = w['7'] - w['8'] # amount taxed at 0%
        w['10'] = min(w['1'], w['4'])
        w['11'] = w['9']
        w['12'] = w['10'] - w['11']
        w['13'] = f.CAPGAIN20_LIMITS[inputs['status']]
        w['14'] = min(w['1'], w['13'])
        w['15'] = w['5'] + w['9']
        w['16'] = max(0, w['14'] - w['15'])
        w['17'] = min(w['12'], w['16']) # amount taxed at 15%
        w['18'] = w['17'] * .15
        w['19'] = w['9'] + w['17']
        w['20'] = w['10'] - w['19'] # amount taxed at 20%
        w['21'] = w['20'] * .20
        w['22'], rate1 = f.tax_worksheet(inputs['status'], w['5'])
        w['23'] = w['18'] + w['21'] + w['22']
        w['24'], rate2 = f.tax_worksheet(inputs['status'], w['1'])
        w['25'] = min(w['23'], w['24'])
        if update_props:
            f.props['bracket'] = rate1 if w['23'] < w['24'] else rate2
            if w['1'] > w['13']:
                f.props['lt_gain_bracket'] = .20
                f.props['lt_gain_bump'] = (w['17'] > 0)
            elif w['1'] > w['6']:
                f.props['lt_gain_bracket'] = .15
                f.props['lt_gain_bump'] = (w['9'] > 0)
            else:
                f.props['lt_gain_bracket'] = 0
                f.props['lt_gain_bump'] = False
        return w

    def tax_worksheet(f, status, val):
        # TODO: rounding of amounts less than 100000 to match tax table
        tax = 0
        prev = 0
        i = 0
        for lim in f.BRACKET_LIMITS[status]:
            if val <= lim:
                break
            tax += f.BRACKET_RATES[i] * (lim - prev)
            prev = lim
            i += 1
        tax += f.BRACKET_RATES[i] * (val - prev)
        return tax, f.BRACKET_RATES[i]

    def social_security_taxable(f, inputs):
        w = {}
        if not f['6a']:
            return None
        w['1'] = f['6a']
        w['2'] = w['1'] * 0.5
        w['3'] = f.rowsum(['1z', '[2-5]b', '7a', '8']) or 0
        w['4'] = f['2a']
        w['5'] = w['2'] + w['3'] + w['4']
        w['6'] = f.rowsum(['s1_1[1-9]', 's1_2[035]']) or 0
        w['7'] = w['5'] - w['6']
        if w['7'] < 0:
            return 0
        w['8'] = 32000 if (inputs['status'] == FilingStatus.JOINT) else 25000
        assert(inputs['status'] != FilingStatus.SEPARATE)
        w['9'] = w['7'] - w['8']
        if w['9'] < 0:
            return 0
        w['10'] = 12000 if (inputs['status'] == FilingStatus.JOINT) else 9000
        w['11'] = max(0, w['9'] - w['10'])
        w['12'] = min(w['9'], w['10'])
        w['13'] = w['12'] / 2
        w['14'] = min(w['2'], w['13'])
        w['15'] = w['11'] * 0.85
        w['16'] = w['14'] + w['15']
        w['17'] = w['1'] * 0.85
        w['18'] = min(w['16'], w['17'])
        return w['18']

    def title(f):
        return 'Form 1040'
