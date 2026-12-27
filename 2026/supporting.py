"""Scoped supporting calculations; source ledger and exclusions in SOURCES.md."""
from decimal import Decimal as D
from common import amount, count, dollars, schema, checked


def schedule_se(profit, ss_wages):
    net = dollars(max(0, profit) * D('0.9235'))
    if net < 400:
        return {'net': 0, 'tax': 0, 'deduction': 0}
    tax = dollars(min(net, max(0, 184500 - ss_wages)) * D('0.124')) + dollars(net * D('0.029'))
    return {'net': net, 'tax': tax, 'deduction': dollars(tax * D('0.5'))}


def schedule_a(data, agi, separate=False):
    schema(data, ('medical', 'income_or_sales_tax', 'property_tax', 'mortgage_interest_allowed',
                  'cash_public_charity', 'noncash_public_charity_50', 'eligibility_reviewed'))
    checked(data, 'eligibility_reviewed')
    values = {k: amount(data, k) for k in data if k != 'eligibility_reviewed'}
    get = lambda k: values.get(k, 0)
    cap = max(5000 if separate else 10000,
              (20200 if separate else 40400) -
              dollars(max(0, agi - (252500 if separate else 505000)) * D('0.30')))
    salt = min(get('income_or_sales_tax') + get('property_tax'), cap)
    medical = max(0, get('medical') - dollars(max(0, agi) * D('0.075')))
    cash = get('cash_public_charity')
    noncash = get('noncash_public_charity_50')
    # Mixed percentage-limit gifts/carryovers require ordering worksheets.
    if cash and noncash:
        raise NotImplementedError('Mixed cash/noncash charitable percentage-limit ordering')
    limit = dollars(max(0, agi) * (D('0.60') if cash else D('0.50')))
    gift = cash or noncash
    if gift > limit:
        raise NotImplementedError('Charitable gifts above AGI percentage limit need carryover worksheets')
    charity = max(0, gift - dollars(max(0, agi) * D('0.005')))
    return {'salt': salt, 'salt_cap': cap, 'medical': medical, 'charity': charity,
            'total': salt + medical + charity + get('mortgage_interest_allowed'),
            'form8283_required': bool(noncash) and charity > 500,
            'form8283_section_b_review': bool(noncash) and charity > 5000}


def transactions_8949(rows):
    result = {'short': 0, 'long': 0}
    for row in rows:
        schema(row, ('term', 'proceeds', 'basis', 'adjustment', 'adjustments_reviewed'),
               ('term', 'proceeds', 'basis', 'adjustments_reviewed'))
        checked(row, 'adjustments_reviewed')
        if row['term'] not in result:
            raise ValueError('8949 term must be short or long')
        result[row['term']] += (amount(row, 'proceeds') - amount(row, 'basis') +
                                amount(row, 'adjustment', signed=True))
    return result


def passthroughs(rows, joint):
    result = {'income': 0, 'qbi': 0, 'active_qbi': 0, 'passive': 0,
              'se_profit': [0, 0], 'credits': 0, 'general_credits': 0,
              'specified_credits': 0, 'unclassified_credits': 0, 'form7203_reviewed': False,
              'qbi_owner_allocation_required': False}
    for row in rows:
        schema(row, ('kind', 'owner', 'allowed_income', 'qbi', 'passive', 'se_profit',
                     'limitations_reviewed', 'basis_7203_reviewed', 'business_credit', 'credit_category'),
               ('kind', 'owner', 'allowed_income', 'qbi', 'passive', 'se_profit', 'limitations_reviewed'))
        checked(row, 'limitations_reviewed')
        if row['kind'] not in ('s_corp', 'partnership') or type(row['passive']) is not bool:
            raise ValueError('Unsupported entity or invalid passive flag')
        owner = count(row, 'owner')
        if owner > (1 if joint else 0):
            raise ValueError('Invalid pass-through owner')
        income = amount(row, 'allowed_income', signed=True)
        qbi = amount(row, 'qbi', signed=True)
        se = amount(row, 'se_profit', signed=True)
        if row['passive'] and se:
            raise NotImplementedError('Passive income with SE earnings needs independent NIIT allocation')
        if se and se != qbi:
            result['qbi_owner_allocation_required'] = True
        if row['kind'] == 's_corp':
            checked(row, 'basis_7203_reviewed')
            result['form7203_reviewed'] = True
            if se:
                raise ValueError('S corporation pass-through income is not SE earnings')
        result['income'] += income
        result['qbi'] += qbi
        result['active_qbi'] += 0 if row['passive'] else qbi
        result['passive'] += income if row['passive'] else 0
        result['se_profit'][owner] += se
        credit = amount(row, 'business_credit')
        category = row.get('credit_category', 'unclassified')
        if category not in ('general', 'specified', 'unclassified'):
            raise ValueError('Credit category must be general, specified or unclassified')
        result['credits'] += credit
        result[category + '_credits'] += credit
    return result


def business_credit_limit(general, specified, regular_tax, amt, tentative, personal_credits):
    """2026 Form 3800 Part II A/C; no carryovers, transfers or special categories."""
    net_income = max(0, regular_tax + amt - personal_credits)
    net_regular = max(0, regular_tax - personal_credits)
    quarter = dollars(max(0, net_regular - 25000) * D('0.25'))
    allowed_general = min(general, max(0, net_income - max(quarter, tentative)))
    allowed_specified = min(specified, max(0, net_income - quarter - allowed_general))
    return {'allowed': allowed_general + allowed_specified,
            'unused': general + specified - allowed_general - allowed_specified}


def hsa_forms(rows, joint):
    if len(rows) != (2 if joint else 1):
        raise ValueError('Provide one HSA record per spouse, including zero records')
    results = []
    family = any(row.get('coverage') == 'family' for row in rows)
    family_allocations = 0
    for row in rows:
        schema(row, ('coverage', 'full_year_eligible', 'base_allocation', 'age55',
                     'personal', 'employer', 'distributions', 'qualified_expenses',
                     'penalty_exception'), ('coverage', 'full_year_eligible'))
        checked(row, 'full_year_eligible')
        if row['coverage'] not in ('self', 'family', 'none'):
            raise ValueError('Unsupported HSA coverage')
        for flag in ('age55', 'penalty_exception'):
            if flag in row and type(row[flag]) is not bool:
                raise ValueError(flag + ' must be boolean')
        base = 0 if row['coverage'] == 'none' else 4400
        if family:
            if 'base_allocation' not in row:
                raise ValueError('Explicit shared family HSA allocation required for each spouse')
            base = amount(row, 'base_allocation')
            if row['coverage'] == 'none' and base:
                raise ValueError('Ineligible spouse cannot receive an HSA allocation')
            family_allocations += base
        elif 'base_allocation' in row:
            raise ValueError('base_allocation is only for family coverage')
        limit = base + (1000 if row.get('age55') and row['coverage'] != 'none' else 0)
        personal, employer = amount(row, 'personal'), amount(row, 'employer')
        if personal + employer > limit:
            raise NotImplementedError('HSA excess contributions require Form 5329')
        if amount(row, 'qualified_expenses') > amount(row, 'distributions'):
            raise ValueError('Qualified expenses must be the portion paid from reported HSA distributions')
        taxable = max(0, amount(row, 'distributions') - amount(row, 'qualified_expenses'))
        results.append({'deduction': personal, 'taxable': taxable,
                        'tax': 0 if row.get('penalty_exception') else dollars(taxable * D('0.20'))})
    if family_allocations > 8750:
        raise ValueError('Spouses share the $8,750 family HSA base limit')
    return results


def care_credit(data, agi, earned, joint, separate):
    schema(data, ('persons', 'expenses', 'benefits', 'eligibility_reviewed',
                  'plan_limit', 'taxable_benefits_in_wages', 'benefit_owner'),
           ('persons', 'expenses', 'eligibility_reviewed'))
    checked(data, 'eligibility_reviewed')
    if separate:
        raise NotImplementedError('Separate-filer dependent-care exceptions')
    persons = count(data, 'persons')
    expenses, benefits = amount(data, 'expenses'), amount(data, 'benefits')
    earned = list(earned)
    already_taxable = amount(data, 'taxable_benefits_in_wages')
    if benefits and not {'plan_limit', 'taxable_benefits_in_wages', 'benefit_owner'} <= set(data):
        raise ValueError('Benefits require plan_limit, taxable_benefits_in_wages and benefit_owner')
    owner = count(data, 'benefit_owner')
    if owner >= len(earned) or already_taxable > max(0, earned[owner]):
        raise ValueError('Invalid benefit owner or previously included wages')
    benefit_earned = list(earned)
    benefit_earned[owner] -= already_taxable
    earned_limit = max(0, min(benefit_earned) if joint else benefit_earned[0])
    exclusion = min(benefits, expenses, earned_limit, amount(data, 'plan_limit', 7500), 7500)
    taxable = benefits - exclusion
    if already_taxable > taxable:
        raise ValueError('Included taxable benefits exceed calculated taxable benefits')
    earned[owner] += taxable - already_taxable
    credit_earned_limit = max(0, min(earned) if joint else earned[0])
    eligible = max(0, min(3000 * min(persons, 2) - exclusion,
                         expenses - exclusion, credit_earned_limit))
    first_drop = min(15, (max(0, agi - 15000) + 1999) // 2000)
    step = 4000 if joint else 2000
    second_drop = (max(0, agi - (150000 if joint else 75000)) + step - 1) // step
    rate = max(20, 50 - first_drop - second_drop)
    return {'excluded': exclusion, 'taxable': taxable - already_taxable,
            'credit': dollars(eligible * D(rate) / 100), 'rate': rate}


def child_credits(data, agi, tax_available, earned):
    schema(data, ('children', 'other_dependents', 'eligibility_reviewed',
                  'reviewed_payroll_alternative'), ('eligibility_reviewed',))
    checked(data, 'eligibility_reviewed')
    children, other = count(data, 'children'), count(data, 'other_dependents')
    # Filing-status threshold supplied in agi tuple to keep this helper pure.
    agi, threshold = agi
    phaseout = ((max(0, agi - threshold) + 999) // 1000) * 50
    available = max(0, children * 2200 + other * 500 - phaseout)
    nonrefundable = min(available, max(0, tax_available))
    remainder = min(available - nonrefundable, children * 1700)
    earned_method = dollars(max(0, earned - 2500) * D('0.15'))
    if children >= 3 and remainder > earned_method and 'reviewed_payroll_alternative' not in data:
        raise NotImplementedError('8812 Part II-B payroll/EITC alternative must be reviewed')
    refundable = min(remainder, max(earned_method, amount(data, 'reviewed_payroll_alternative')))
    return {'nonrefundable': nonrefundable, 'refundable': refundable}


def qbi_deduction(qbi, active_qbi, reit, carry, taxable_before, preferred, idx):
    threshold = 403500 if idx == 1 else 201775 if idx == 2 else 201750
    if taxable_before > threshold:
        raise NotImplementedError('8995-A wage/UBIA/SSTB phase-in needs reviewed QBI deduction')
    net = qbi + carry
    deduction = min(dollars((max(0, net) + reit) * D('0.20')),
                    dollars(max(0, taxable_before - preferred) * D('0.20')))
    if active_qbi >= 1000:
        deduction = max(400, deduction)
    return {'deduction': deduction, 'loss_carryforward': min(0, net)}


def minimum_tax(amti, idx, preferred, regular_ordinary, capital_limits):
    exemption = (90100, 140200, 70100, 90100, 140200)[idx]
    phaseout = 1000000 if idx in (1, 4) else 500000
    # MFS AMTI surtax uses the substituted 50% phaseout rate under section 55(d)(4).
    if idx == 2:
        amti += min(exemption, max(0, amti - (phaseout + 2 * exemption)) * D('0.50'))
    allowed = max(0, exemption - dollars(max(0, amti - phaseout) * D('0.50')))
    excess = max(0, amti - allowed)
    switch = 122250 if idx == 2 else 244500
    def tax(value):
        return min(value, switch) * D('0.26') + max(0, value - switch) * D('0.28')
    preferred = min(excess, preferred)
    ordinary = excess - preferred
    zero = min(preferred, max(0, capital_limits[0] - regular_ordinary))
    fifteen = min(preferred - zero, max(0, capital_limits[1] - max(regular_ordinary, capital_limits[0])))
    tentative = min(tax(excess), tax(ordinary) + fifteen * D('0.15') + (preferred - zero - fifteen) * D('0.20'))
    return {'amti': dollars(amti), 'exemption': allowed, 'tentative': dollars(tentative)}
