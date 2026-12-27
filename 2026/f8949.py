from common import annual_calculation
from form import Form
from supporting import transactions_8949

class F8949(Form):
    """Reviewed transaction totals; basis/term/adjustment determinations external."""
    @annual_calculation
    def __init__(f, inputs):
        super().__init__(inputs)
        rows = inputs.get('transactions', [])
        values = transactions_8949(rows)
        f['short'], f['long'] = values['short'], values['long']
        f.must_file = bool(rows)

    def title(f):
        return 'Form 8949 (reviewed transaction totals)'
