from decimal import ROUND_HALF_UP
from form import Form
from common import number

class OKForm(Form):
    """OTC requires half-up whole-dollar lines; precision mode skips rounding."""
    def __setitem__(f, key, value):
        if value is not None and getattr(f, '_calculating', False):
            value = f.overrides.get(key,value)
        if value is None:
            f.data.pop(key,None)
        else:
            f.data[key] = float(value) if f.disable_rounding else int(number(value).quantize(number(1),rounding=ROUND_HALF_UP))
