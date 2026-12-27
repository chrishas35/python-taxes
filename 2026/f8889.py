from common import annual_calculation
from form import Form, FilingStatus
from supporting import hsa_forms

class F8889(Form):
    """One spouse per form; full-year eligibility and shared allocation reviewed."""
    @annual_calculation
    def __init__(f, inputs, idx=0):
        joint = inputs['status'] == FilingStatus.JOINT
        expected = 2 if joint else 1
        rows = inputs.get('hsa')
        if 'hsa' in inputs and (not isinstance(rows, (list, tuple)) or len(rows) != expected):
            raise ValueError('Provide one HSA record per spouse, including zero records')
        if type(idx) is not int or not 0 <= idx < expected:
            raise ValueError('Invalid HSA spouse index')
        overrides = inputs.get('F8889')
        if joint and overrides is not None and not isinstance(overrides, list):
            raise ValueError('Joint HSA overrides require separate spouse records')
        if isinstance(overrides, list) and len(overrides) != expected:
            raise ValueError('Provide one HSA override record per spouse')
        super().__init__(inputs, idx if isinstance(overrides, list) else None)
        values = hsa_forms(rows, joint)[idx] if rows is not None else dict(deduction=0,taxable=0,tax=0)
        f['13'], f['16'], f['17b'] = values['deduction'], values['taxable'], values['tax']
        f.must_file = bool(rows)

    def title(f):
        return 'Form 8889 (separate spouse)'
