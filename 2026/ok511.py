"""Scoped 2026 resident Form 511 using the official tax table and worksheet."""
from decimal import Decimal
import csv
from functools import lru_cache
from pathlib import Path
from f1040 import STATUSES, dollars
from common import number


@lru_cache(maxsize=1)
def tax_table():
    with Path(__file__).with_name('ok_tax_table.csv').open() as stream:
        return tuple(tuple(int(row[k]) for k in ('at_least', 'less_than', 'single_separate', 'joint_head_widow'))
                     for row in csv.DictReader(stream))


def oklahoma_tax(taxable, status):
    taxable = dollars(taxable)
    if taxable < 0:
        raise ValueError('Taxable income cannot be negative')
    idx = STATUSES.index(status)
    if taxable < 95000:
        for low, high, single, joint in tax_table():
            if low <= taxable < high:
                return single if idx in (0, 2) else joint
        raise ValueError('Incomplete Oklahoma tax table')
    return dollars((4060 if idx in (0, 2) else 3845) + (taxable - 95000) * Decimal('0.045'))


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


def resident_511(federal, *, exemptions, reviewed_subtractions=0,
                 reviewed_additions=0, reviewed_adjustments=0,
                 reviewed_ok_itemized=None, reviewed_credits=0, payments=0,
                 withholding=0, estimated_payments=0, use_tax=0,
                 reviewed_ok_eic_base=None, reviewed_refundable_credits=0,
                 reviewed_credits_excludes_calculated=False,
                 reviewed_refundable_credits_excludes_eitc=False,
                 reviewed_hsa_additional_tax=None,
                 reviewed_state_income_tax_in_salt=None):
    """No out-of-state allocation or automatic use-tax/special-tax worksheets.

    Exemptions must be the eligibility-reviewed count from the return header.
    Federal and state itemizing choices must agree. State schedule totals are
    independently reviewed inputs; out-of-state allocation is not supported.
    """
    values = (exemptions, reviewed_subtractions, reviewed_additions,
              reviewed_adjustments, reviewed_credits, payments, withholding,
              estimated_payments, use_tax, reviewed_refundable_credits)
    if any(number(v) < 0 for v in values) or int(exemptions) != exemptions:
        raise ValueError('Nonnegative amounts and integral exemptions required')
    if payments and (withholding or estimated_payments):
        raise ValueError('Use either combined payments or separate withholding/estimates')
    idx = STATUSES.index(federal.status)
    if reviewed_state_income_tax_in_salt is not None:
        if reviewed_ok_itemized is not None:
            raise ValueError('Use calculated 511-D allocation or reviewed total, not both')
        reviewed_ok_itemized = schedule_511_d(federal, reviewed_state_income_tax_in_salt)
    if federal.itemizes != (reviewed_ok_itemized is not None):
        raise ValueError('Supply reviewed Oklahoma Schedule 511-D when federal itemizes')
    deduction = ((6350, 12700, 6350, 9350, 12700)[idx]
                 if reviewed_ok_itemized is None else dollars(reviewed_ok_itemized))
    if deduction < 0:
        raise ValueError('Deduction must be nonnegative')
    agi = federal.agi - dollars(reviewed_subtractions) + dollars(reviewed_additions)
    taxable = max(0, agi - dollars(reviewed_adjustments) - deduction - 1000 * exemptions)
    tax = oklahoma_tax(taxable, federal.status)
    if any(row['taxable'] for row in federal.hsa) and reviewed_hsa_additional_tax is None:
        raise NotImplementedError('Taxable HSA distributions require reviewed Oklahoma additional-tax amount')
    if reviewed_hsa_additional_tax is not None:
        if number(reviewed_hsa_additional_tax) < 0:
            raise ValueError('HSA additional tax must be nonnegative')
        tax += dollars(reviewed_hsa_additional_tax)
    child_care = 0
    if federal.agi <= 100000:
        child_care = dollars(max(federal.care['allowed_credit'] * Decimal('0.20'),
                                (federal.child_credit['nonrefundable'] + federal.child_credit['refundable']) * Decimal('0.05')))
        if agi < federal.agi and federal.agi > 0:
            child_care = dollars(child_care * Decimal(max(0, agi)) / federal.agi)
    eitc = 0
    if reviewed_ok_eic_base is None and federal.eitc:
        raise NotImplementedError('Oklahoma 511-EIC uses 2020 eligibility rules; provide reviewed_ok_eic_base')
    if reviewed_ok_eic_base is not None:
        if number(reviewed_ok_eic_base) < 0:
            raise ValueError('EITC cannot be negative')
        if number(reviewed_ok_eic_base) > 0 and federal.agi <= 0:
            raise NotImplementedError('511-G ratio with nonpositive federal AGI requires external review')
        eitc = dollars(number(reviewed_ok_eic_base) * Decimal('0.05'))
        if agi < federal.agi and federal.agi > 0:
            eitc = dollars(eitc * Decimal(max(0, agi)) / federal.agi)
    if reviewed_credits and child_care and reviewed_credits_excludes_calculated is not True:
        raise ValueError('Reviewed credits must explicitly exclude calculated 511-F credit')
    if reviewed_refundable_credits and eitc and reviewed_refundable_credits_excludes_eitc is not True:
        raise ValueError('Reviewed refundable credits must explicitly exclude calculated 511-G credit')
    net = max(0, tax - dollars(reviewed_credits) - child_care) + dollars(use_tax)
    paid = dollars(payments) + dollars(withholding) + dollars(estimated_payments) + eitc + dollars(reviewed_refundable_credits)
    return {'1': federal.agi, '7': agi, '10': deduction, '11': 1000 * exemptions,
            '13': taxable, '14': tax, '15': child_care, '19': dollars(use_tax),
            '28': eitc,
            'partial_tax_after_reviewed_credits': net, 'payments': paid,
            'partial_balance': net - paid, 'filing_ready': False,
            'warnings': ['State schedule eligibility and omitted credits require review.',
                         'Oklahoma EITC base must be computed using the 511-EIC rules.']}
