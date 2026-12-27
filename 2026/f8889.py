from common import annual_calculation
from form import Form
from supporting import hsa_forms

class F8889(Form):
    """One spouse per form; full-year eligibility and shared allocation reviewed."""
    @annual_calculation
    def __init__(f, inputs, idx=0):
        super().__init__(inputs, idx if isinstance(inputs.get('F8889'), list) else None)
        rows = inputs.get('hsa', [])
        values = hsa_forms(rows, len(rows)==2)[idx] if rows else dict(deduction=0,taxable=0,tax=0)
        f['13'], f['16'], f['17b'] = values['deduction'], values['taxable'], values['tax']
        f.must_file = bool(rows)

    def title(f):
        return 'Form 8889 (separate spouse)'
