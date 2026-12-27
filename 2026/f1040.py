"""2026 federal planning calculations. See README.md for coverage and sources.

This deliberately does not import older years' forms. All results are partial
planning estimates, not completed returns. Amounts are aggregate whole dollars.
"""
from decimal import Decimal
from common import dollars, amount, count, schema, checked
from supporting import (schedule_se, schedule_a, transactions_8949, passthroughs,
                        hsa_forms, care_credit, child_credits, qbi_deduction, minimum_tax,
                        business_credit_limit)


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
    for ceiling, rate in zip((*BRACKETS[STATUSES.index(status)], float('inf')),
                             ('0.10', '0.12', '0.22', '0.24', '0.32', '0.35', '0.37')):
        result += Decimal(max(0, min(income, ceiling) - previous)) * Decimal(rate)
        if income <= ceiling:
            break
        previous = ceiling
    return result


class F1040:
    """Accept only documented inputs; unknown inputs raise ValueError.

    `reviewed_*` amounts are externally calculated, eligibility-checked totals,
    not calculations of the named supporting forms. Joint business/care inputs
    require separate spouse wage amounts.
    """
    KEYS = {'status', 'wages', 'taxable_interest', 'dividends', 'qualified_dividends',
            'short_gain', 'long_gain', 'dependent', 'age_blind_count',
            'spouse_itemizes', 'reviewed_schedule_e', 'reviewed_adjustments',
            'reviewed_itemized', 'reviewed_qbi_deduction',
            'reviewed_additional_deductions', 'reviewed_nonrefundable_credits',
            'reviewed_refundable_credits', 'reviewed_other_taxes',
            'withholding', 'estimated_payments', 'wages_ss', 'wages_medicare',
            'business_profit', 'business_qbi_reviewed', 'pass_throughs',
            'schedule_a', 'transactions', 'hsa', 'care', 'dependents',
            'reit_dividends', 'qbi_loss_carryforward', 'reviewed_amt_adjustments',
            'reviewed_amt_itemized', 'reviewed_amt_additional_deductions',
            'reviewed_niit_schedule_e', 'reviewed_niit_deductions',
            'reviewed_general_business_credit', 'private_activity_bond_interest',
            'nonitemizer_cash_charity', 'reviewed_other_taxes_excludes_calculated',
            'kiddie_tax_exempt', 'tax_exempt_interest', 'reviewed_adjustments_excludes_calculated',
            'medicare_withheld', 'reviewed_eitc'}

    def __init__(self, inputs):
        schema(inputs, self.KEYS)
        self.status = inputs.get('status', 'single')
        idx = STATUSES.index(self.status)
        joint = idx == 1
        for key in ('dependent', 'spouse_itemizes', 'business_qbi_reviewed',
                    'reviewed_other_taxes_excludes_calculated', 'kiddie_tax_exempt',
                    'reviewed_adjustments_excludes_calculated'):
            if key in inputs and not isinstance(inputs[key], bool):
                raise ValueError(key + ' must be boolean')
        structured = {'status', 'dependent', 'spouse_itemizes', 'wages', 'wages_ss',
                      'wages_medicare', 'business_profit', 'pass_throughs', 'schedule_a',
                      'transactions', 'hsa', 'care', 'dependents', 'business_qbi_reviewed',
                      'reviewed_other_taxes_excludes_calculated', 'kiddie_tax_exempt',
                      'reviewed_adjustments_excludes_calculated', 'medicare_withheld'}
        signed = {'short_gain', 'long_gain', 'reviewed_schedule_e', 'reviewed_amt_adjustments',
                  'reviewed_niit_schedule_e', 'qbi_loss_carryforward'}
        amounts = {k: amount(inputs, k, signed=k in signed)
                   for k in inputs if k not in structured}
        def get(key):
            return amounts.get(key, 0)
        def per_person(key, signed=False):
            values = inputs.get(key, [0, 0] if joint else 0)
            if joint:
                if not isinstance(values, (list, tuple)) or len(values) != 2:
                    raise ValueError(key + ' requires separate amounts for both spouses')
            else:
                values = [values]
            return [amount({'value': value}, 'value', signed=signed) for value in values]
        # Combined joint wages remain supported only when no per-spouse SE/care/HSA computation is needed.
        if joint and not isinstance(inputs.get('wages', 0), (list, tuple)):
            if any(key in inputs for key in ('business_profit', 'pass_throughs', 'care')):
                raise ValueError('Separate spouse wages required for business/pass-through/care calculations')
            wages = [amount(inputs, 'wages'), 0]
        else:
            wages = per_person('wages')
        if any(wages) and 'wages_medicare' not in inputs:
            raise ValueError('Explicit W-2 Medicare wages required; box 1 cannot substitute for box 5')
        if joint and not isinstance(inputs.get('wages_medicare', [0, 0]), (list, tuple)):
            medicare = [amount(inputs, 'wages_medicare'), 0]
        else:
            medicare = per_person('wages_medicare')
        age_count = count(inputs, 'age_blind_count')
        if age_count > (4 if joint else 2):
            raise ValueError('Invalid age/blind count')
        if get('qualified_dividends') > get('dividends'):
            raise ValueError('Qualified dividends must be included in dividends')
        if get('reit_dividends') > get('dividends') - get('qualified_dividends'):
            raise ValueError('REIT section 199A dividends must be included in nonqualified dividends')
        pass_data = passthroughs(inputs.get('pass_throughs', []), joint)
        if inputs.get('pass_throughs') and 'reviewed_schedule_e' in inputs:
            raise ValueError('Cannot mix pass-through records and reviewed Schedule E total')
        if pass_data['unclassified_credits'] and 'reviewed_general_business_credit' not in inputs:
            raise NotImplementedError('Unclassified pass-through business credits need reviewed Form 3800 allowed credit')
        if get('reviewed_general_business_credit') > pass_data['credits'] and inputs.get('pass_throughs'):
            raise ValueError('Allowed Form 3800 credit exceeds supplied pass-through credits')
        profits = per_person('business_profit', signed=True)
        if any(profits):
            checked(inputs, 'business_qbi_reviewed')
        se_profits = [profits[i] + pass_data['se_profit'][i] for i in range(len(profits))]
        if any(se_profits) and 'wages_ss' not in inputs:
            raise ValueError('Explicit per-person Social Security wages required for Schedule SE')
        ss_wages = per_person('wages_ss')
        self.se = [schedule_se(p, w) for p, w in zip(se_profits, ss_wages)]
        self.se_tax = sum(row['tax'] for row in self.se)
        se_deduction = sum(row['deduction'] for row in self.se)
        earned = [w + p - row['deduction'] for w, p, row in zip(wages, se_profits, self.se)]
        self.hsa = hsa_forms(inputs['hsa'], joint) if 'hsa' in inputs else []
        hsa_deduction = sum(row['deduction'] for row in self.hsa)
        hsa_income = sum(row['taxable'] for row in self.hsa)
        if get('reviewed_adjustments') and (se_deduction or hsa_deduction):
            checked(inputs, 'reviewed_adjustments_excludes_calculated')
        if get('qbi_loss_carryforward') > 0:
            raise ValueError('QBI loss carryforward must be negative')
        tx = transactions_8949(inputs.get('transactions', []))
        if 'transactions' in inputs and ('short_gain' in inputs or 'long_gain' in inputs):
            raise ValueError('Transactions and aggregate capital gains would double count')
        short_gain, long_gain = get('short_gain') + tx['short'], get('long_gain') + tx['long']
        gains = short_gain + long_gain
        gain_income = max(gains, -1500 if idx == 2 else -3000)
        self.capital_loss_carryforward = max(0, gain_income - gains)
        if inputs.get('dependent') and get('taxable_interest') + get('dividends') + max(0, gains) > 2700:
            checked(inputs, 'kiddie_tax_exempt')
        self.agi = (sum(wages) + get('taxable_interest') + get('dividends') + gain_income +
                    sum(profits) + pass_data['income'] + get('reviewed_schedule_e') + hsa_income -
                    get('reviewed_adjustments') - se_deduction - hsa_deduction)
        self.care = care_credit(inputs['care'], self.agi, earned, joint, idx == 2) if 'care' in inputs else {'taxable': 0, 'credit': 0}
        self.agi += self.care['taxable']
        if 'care' in inputs:
            self.care = care_credit(inputs['care'], self.agi, earned, joint, idx == 2)
            earned[count(inputs['care'], 'benefit_owner')] += self.care['taxable']
        standard = STANDARD[idx]
        if inputs.get('dependent'):
            standard = min(standard, max(1350, sum(earned) + 450))
        standard += age_count * (2050 if idx in (0, 3) else 1650)
        if inputs.get('spouse_itemizes'):
            if idx != 2:
                raise ValueError('spouse_itemizes requires separate status')
            standard = 0
        if 'schedule_a' in inputs and 'reviewed_itemized' in inputs:
            raise ValueError('Cannot mix calculated and reviewed itemized deductions')
        self.schedule_a = schedule_a(inputs['schedule_a'], self.agi, idx == 2) if 'schedule_a' in inputs else None
        itemized = self.schedule_a['total'] if self.schedule_a else get('reviewed_itemized')
        raw_deduction = max(standard, itemized)
        self.itemizes = itemized > standard or (idx == 2 and inputs.get('spouse_itemizes', False))
        preferred_total = get('qualified_dividends') + max(0, min(long_gain, gains))
        anticipated_charity = 0 if self.itemizes else min(get('nonitemizer_cash_charity'),2000 if joint else 1000)
        before_qbi = max(0, self.agi - raw_deduction - get('reviewed_additional_deductions') - anticipated_charity)
        business_qbi = sum(profits) + pass_data['qbi'] - se_deduction
        if pass_data['qbi_owner_allocation_required'] and 'reviewed_qbi_deduction' not in inputs:
            raise ValueError('Different partnership SE/QBI amounts require reviewed owner-deduction allocation')
        if (get('reviewed_adjustments') or get('reviewed_additional_deductions')) and (any(profits) or inputs.get('pass_throughs')) and 'reviewed_qbi_deduction' not in inputs:
            raise ValueError('Other owner-level adjustments require reviewed QBI deduction to allocate them correctly')
        self.qbi = {'deduction': get('reviewed_qbi_deduction'), 'loss_carryforward': 0}
        if any(profits) or inputs.get('pass_throughs') or get('reit_dividends') or get('qbi_loss_carryforward'):
            if 'reviewed_qbi_deduction' not in inputs:
                self.qbi = qbi_deduction(business_qbi, sum(profits) + pass_data['active_qbi'] - se_deduction,
                                         get('reit_dividends'), get('qbi_loss_carryforward'),
                                         before_qbi, preferred_total, idx)
        if get('reviewed_schedule_e') and ('reviewed_niit_schedule_e' not in inputs or 'reviewed_qbi_deduction' not in inputs):
            raise ValueError('Reviewed Schedule E requires explicit NIIT allocation and reviewed QBI deduction')
        # Section 68 uses 2/37 exactly and taxable income increased by itemized deductions.
        reduction = dollars(Decimal(2) / 37 * min(itemized, max(0, self.agi -
                            get('reviewed_additional_deductions') - self.qbi['deduction'] - BRACKETS[idx][-1]))) if self.itemizes else 0
        self.deduction = itemized - reduction if self.itemizes else standard
        if self.itemizes and self.deduction < standard and not inputs.get('spouse_itemizes'):
            self.itemizes = False
            self.deduction = standard
            reduction = 0
        self.itemized_reduction = reduction
        self.nonitemizer_charity = 0 if self.itemizes else min(get('nonitemizer_cash_charity'), 2000 if joint else 1000)
        if self.itemizes and get('nonitemizer_cash_charity'):
            raise ValueError('Nonitemizer charity cannot also be deducted on Schedule A')
        self.taxable_income = max(0, self.agi - self.deduction - self.qbi['deduction'] -
                                  get('reviewed_additional_deductions') - self.nonitemizer_charity)
        preferred = min(self.taxable_income,
                        preferred_total)
        ordinary = self.taxable_income - preferred
        zero, fifteen = CAPITAL[idx]
        zero_part = min(preferred, max(0, zero - ordinary))
        fifteen_part = min(preferred - zero_part, max(0, fifteen - max(ordinary, zero)))
        preferential_tax = (ordinary_tax(ordinary, self.status) +
                            Decimal('0.15') * fifteen_part +
                            Decimal('0.20') * (preferred - zero_part - fifteen_part))
        self.regular_tax = dollars(min(ordinary_tax(self.taxable_income, self.status),
                                      preferential_tax))
        # External itemized/additional deductions must provide their AMT counterpart.
        if self.itemizes and itemized and not self.schedule_a and 'reviewed_amt_itemized' not in inputs:
            raise ValueError('Reviewed itemized deductions require reviewed_amt_itemized allowable for AMT')
        if get('reviewed_additional_deductions') and 'reviewed_amt_additional_deductions' not in inputs:
            raise ValueError('Additional deductions need explicit allowable AMT counterpart')
        amt_itemized = (itemized - self.schedule_a['salt'] if self.schedule_a else get('reviewed_amt_itemized')) if self.itemizes else 0
        # Section 68 does not apply for AMT (section 56(b)(1)(E)).
        amti = (self.agi - amt_itemized - self.qbi['deduction'] - self.nonitemizer_charity -
                get('reviewed_amt_additional_deductions') + get('reviewed_amt_adjustments') +
                get('private_activity_bond_interest'))
        self.amt = minimum_tax(amti, idx, preferred_total, ordinary, CAPITAL[idx])
        self.amt_tax = max(0, self.amt['tentative'] - self.regular_tax)
        threshold = (200000, 250000, 125000, 200000, 200000)[idx]
        self.additional_medicare = dollars(max(0, sum(medicare) + sum(row['net'] for row in self.se) - threshold) * Decimal('0.009'))
        self.additional_medicare_withholding = 0
        if 'medicare_withheld' in inputs:
            withheld = sum(per_person('medicare_withheld'))
            self.additional_medicare_withholding = max(0, withheld - dollars(sum(medicare) * Decimal('0.0145')))
        if get('reviewed_niit_deductions') > 0 and not self.itemizes:
            raise ValueError('NIIT expense deductions require itemizing and independent allocation review')
        if get('reviewed_niit_deductions') > self.deduction:
            raise ValueError('NIIT expense allocation exceeds total allowed itemized deductions')
        nii = max(0, get('taxable_interest') + get('dividends') + gain_income + pass_data['passive'] +
                  get('reviewed_niit_schedule_e') - get('reviewed_niit_deductions'))
        niit_threshold = (200000, 250000, 125000, 200000, 250000)[idx]
        self.niit = dollars(min(nii, max(0, self.agi - niit_threshold)) * Decimal('0.038'))
        tax_before_credits = self.regular_tax + self.amt_tax
        if ('dependents' in inputs or 'care' in inputs) and ('reviewed_nonrefundable_credits' in inputs or 'reviewed_refundable_credits' in inputs):
            raise ValueError('Calculated credits cannot mix with unclassified reviewed credits')
        self.care['allowed_credit'] = min(tax_before_credits, self.care['credit'])
        available = tax_before_credits - self.care['allowed_credit']
        self.child_credit = child_credits(inputs['dependents'], (self.agi, 400000 if joint else 200000), available, sum(earned)) if 'dependents' in inputs else {'nonrefundable': 0, 'refundable': 0}
        personal_credits = self.care['allowed_credit'] + self.child_credit['nonrefundable'] + get('reviewed_nonrefundable_credits')
        self.business_credit = {'allowed': get('reviewed_general_business_credit'), 'unused': None}
        if pass_data['credits'] and 'reviewed_general_business_credit' not in inputs:
            if idx == 2 or get('reviewed_nonrefundable_credits'):
                raise NotImplementedError('Form 3800 MFS/unclassified personal credits require reviewed allowed credit')
            self.business_credit = business_credit_limit(pass_data['general_credits'],pass_data['specified_credits'],
                self.regular_tax,self.amt_tax,self.amt['tentative'],personal_credits)
        if self.business_credit['allowed'] > max(0,tax_before_credits-personal_credits):
            raise ValueError('Reviewed business credit exceeds remaining income tax')
        if self.business_credit['allowed'] and get('reviewed_nonrefundable_credits'):
            raise ValueError('Business credit cannot mix with an unclassified reviewed credit pool')
        nonrefundable = personal_credits + self.business_credit['allowed']
        if get('reviewed_other_taxes'):
            checked(inputs, 'reviewed_other_taxes_excludes_calculated')
        self.total_tax = (max(0, tax_before_credits - nonrefundable) + self.se_tax + self.niit +
                          self.additional_medicare + sum(row['tax'] for row in self.hsa) + get('reviewed_other_taxes'))
        self.payments = (get('withholding') + get('estimated_payments') +
                         get('reviewed_refundable_credits') + self.child_credit['refundable'] +
                         self.additional_medicare_withholding + get('reviewed_eitc'))
        self.eitc = get('reviewed_eitc')
        self.required_forms = []
        if self.itemizes and self.schedule_a and self.schedule_a['form8283_required']:
            self.required_forms.append('8283: complete substantiation/appraisal review externally')
        if pass_data['form7203_reviewed']:
            self.required_forms.append('7203: reviewed externally; attach when required')
        self.refund = max(0, self.payments - self.total_tax)
        self.amount_due = max(0, self.total_tax - self.payments)
        self.warnings = [
            'Partial planning estimate; supporting-form eligibility is not determined.',
            'Rate schedules used; IRS tax-table rounding is not implemented.',
            'AMT special adjustments, NIIT expense allocation and credit eligibility need review.',
            'K-1 basis, at-risk, passive losses and QBI require external review.',
            'EITC, foreign tax, retirement and education credits are not calculated.',
            'Form 3800 categories/passive limits and 7203 basis require external review.',
        ]
        if 'medicare_withheld' not in inputs and any(value > 200000 for value in medicare):
            self.warnings.append('Medicare withholding not supplied; any Additional Medicare withholding credit is omitted.')
        self.filing_ready = False

    def __getitem__(self, key):
        return {'11a': self.agi, '11b': self.agi, '15': self.taxable_income,
                '16': self.regular_tax, '19': self.child_credit['nonrefundable'],
                '28': self.child_credit['refundable'], '24': self.total_tax, '33': self.payments,
                '34': self.refund, '37': self.amount_due}[key]
