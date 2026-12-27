"""Limited 2026 resident Form 511, high-income worksheet only."""
from decimal import Decimal
from f1040 import STATUSES, dollars


def resident_511(federal, *, exemptions, reviewed_subtractions=0,
                 reviewed_additions=0, reviewed_adjustments=0,
                 reviewed_ok_itemized=None, reviewed_credits=0, payments=0):
    """No out-of-state allocation, special taxes, use tax or refundable credits.

    Exemptions must be the eligibility-reviewed count from the return header.
    Federal and state itemizing choices must agree. Below $95,000 taxable,
    reject rather than invent a replacement for the published tax table.
    """
    values = (exemptions, reviewed_subtractions, reviewed_additions,
              reviewed_adjustments, reviewed_credits, payments)
    if any(dollars(v) < 0 for v in values) or int(exemptions) != exemptions:
        raise ValueError('Nonnegative amounts and integral exemptions required')
    idx = STATUSES.index(federal.status)
    if federal.itemizes != (reviewed_ok_itemized is not None):
        raise ValueError('Supply reviewed Oklahoma Schedule 511-D when federal itemizes')
    deduction = ((6350, 12700, 6350, 9350, 12700)[idx]
                 if reviewed_ok_itemized is None else dollars(reviewed_ok_itemized))
    if deduction < 0:
        raise ValueError('Deduction must be nonnegative')
    agi = federal.agi - dollars(reviewed_subtractions) + dollars(reviewed_additions)
    taxable = max(0, agi - dollars(reviewed_adjustments) - deduction - 1000 * exemptions)
    if taxable < 95000:
        raise NotImplementedError('2026 Oklahoma tax table required below $95,000')
    tax = dollars((4060 if idx in (0, 2) else 3845) +
                  (taxable - 95000) * Decimal('0.045'))
    net = max(0, tax - dollars(reviewed_credits))
    return {'1': federal.agi, '7': agi, '10': deduction, '11': 1000 * exemptions,
            '13': taxable, '14': tax, 'partial_tax_after_reviewed_credits': net,
            'partial_balance': net - dollars(payments), 'filing_ready': False}
