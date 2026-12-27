"""Shared validation and whole-dollar rounding."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def number(value):
    if isinstance(value, bool):
        raise ValueError('Boolean is not an amount')
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError('Invalid amount') from error
    if not result.is_finite():
        raise ValueError('Amounts must be finite')
    return result


def dollars(value):
    return int(number(value).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def amount(data, key, default=0, signed=False):
    value = number(data.get(key, default))
    if not signed and value < 0:
        raise ValueError(key + ' must be nonnegative')
    return dollars(value)


def count(data, key, default=0):
    value = number(data.get(key, default))
    if value < 0 or int(value) != value:
        raise ValueError(key + ' must be a nonnegative integer')
    return int(value)


def schema(data, keys, required=()):
    if not isinstance(data, dict):
        raise ValueError('Expected a dictionary')
    unknown = set(data) - set(keys)
    missing = set(required) - set(data)
    if unknown or missing:
        raise ValueError('Unsupported keys %s; missing keys %s' % (sorted(unknown), sorted(missing)))


def checked(data, key):
    if data.get(key) is not True:
        raise ValueError(key + ' must explicitly be True after eligibility review')
