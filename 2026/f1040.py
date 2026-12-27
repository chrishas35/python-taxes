"""2026 federal planning calculations. See README.md for coverage and sources.

This deliberately does not import older years' forms. All results are partial
planning estimates, not completed returns. Amounts are aggregate whole dollars.
"""
from decimal import Decimal, ROUND_HALF_UP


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


def dollars(value):
    value = Decimal(str(value))
    if not value.is_finite():
        raise ValueError('Amounts must be finite')
    return int(value.quantize(Decimal('1'), rounding=ROUND_HALF_UP))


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
    not calculations of the named supporting forms. Wages are combined spouses.
    """
    KEYS = {'status', 'wages', 'taxable_interest', 'dividends', 'qualified_dividends',
            'short_gain', 'long_gain', 'dependent', 'age_blind_count',
            'spouse_itemizes', 'reviewed_schedule_e', 'reviewed_adjustments',
            'reviewed_itemized', 'reviewed_qbi_deduction',
            'reviewed_additional_deductions', 'reviewed_nonrefundable_credits',
            'reviewed_refundable_credits', 'reviewed_other_taxes',
            'withholding', 'estimated_payments'}

    def __init__(self, inputs):
        unknown = set(inputs) - self.KEYS
        if unknown:
            raise ValueError('Unsupported inputs: ' + ', '.join(sorted(unknown)))
        self.status = inputs.get('status', 'single')
        idx = STATUSES.index(self.status)
        for key in ('dependent', 'spouse_itemizes'):
            if key in inputs and not isinstance(inputs[key], bool):
                raise ValueError(key + ' must be boolean')
        amounts = {k: dollars(v) for k, v in inputs.items()
                   if k not in ('status', 'dependent', 'spouse_itemizes')}
        for key, value in amounts.items():
            if value < 0 and key not in ('short_gain', 'long_gain', 'reviewed_schedule_e'):
                raise ValueError(key + ' must be nonnegative')
        def get(key):
            return amounts.get(key, 0)
        count = get('age_blind_count')
        if inputs.get('age_blind_count', 0) != count or count > (4 if idx == 1 else 2):
            raise ValueError('Invalid age/blind count')
        if get('qualified_dividends') > get('dividends'):
            raise ValueError('Qualified dividends must be included in dividends')
        gains = get('short_gain') + get('long_gain')
        gain_income = max(gains, -1500 if idx == 2 else -3000)
        self.capital_loss_carryforward = max(0, gain_income - gains)
        self.agi = (get('wages') + get('taxable_interest') + get('dividends') +
                    gain_income + get('reviewed_schedule_e') - get('reviewed_adjustments'))
        standard = STANDARD[idx]
        if inputs.get('dependent'):
            standard = min(standard, max(1350, get('wages') + 450))
        standard += count * (2050 if idx in (0, 3) else 1650)
        if inputs.get('spouse_itemizes'):
            if idx != 2:
                raise ValueError('spouse_itemizes requires separate status')
            standard = 0
        self.itemizes = get('reviewed_itemized') > standard
        self.deduction = max(standard, get('reviewed_itemized'))
        self.taxable_income = max(0, self.agi - self.deduction -
                                  get('reviewed_qbi_deduction') -
                                  get('reviewed_additional_deductions'))
        preferred = min(self.taxable_income,
                        get('qualified_dividends') + max(0, min(get('long_gain'), gains)))
        ordinary = self.taxable_income - preferred
        zero, fifteen = CAPITAL[idx]
        zero_part = min(preferred, max(0, zero - ordinary))
        fifteen_part = min(preferred - zero_part, max(0, fifteen - max(ordinary, zero)))
        preferential_tax = (ordinary_tax(ordinary, self.status) +
                            Decimal('0.15') * fifteen_part +
                            Decimal('0.20') * (preferred - zero_part - fifteen_part))
        self.regular_tax = dollars(min(ordinary_tax(self.taxable_income, self.status),
                                      preferential_tax))
        self.total_tax = (max(0, self.regular_tax - get('reviewed_nonrefundable_credits')) +
                          get('reviewed_other_taxes'))
        self.payments = (get('withholding') + get('estimated_payments') +
                         get('reviewed_refundable_credits'))
        self.refund = max(0, self.payments - self.total_tax)
        self.amount_due = max(0, self.total_tax - self.payments)
        self.warnings = [
            'Partial planning estimate; supporting-form eligibility is not determined.',
            'Rate schedules used; IRS tax-table rounding is not implemented.',
            'AMT, NIIT, Additional Medicare, SE tax and credits require external review.',
            'K-1 basis, at-risk, passive losses and QBI require external review.',
        ]
        self.filing_ready = False

    def __getitem__(self, key):
        return {'11a': self.agi, '11b': self.agi, '15': self.taxable_income,
                '16': self.regular_tax, '24': self.total_tax, '33': self.payments,
                '34': self.refund, '37': self.amount_due}[key]
