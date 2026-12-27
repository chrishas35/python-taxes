from common import annual_calculation
from form import Form, FilingStatus
from supporting import passthroughs

class F1040se(Form):
    """Allowed K-1 income after external basis, at-risk and passive-loss review."""
    @annual_calculation
    def __init__(f, inputs):
        super().__init__(inputs)
        f.allocations = passthroughs(inputs.get('pass_throughs', []), inputs['status'] == FilingStatus.JOINT)
        # Form lines and upstream planning arithmetic use float precision.
        for key,value in f.allocations.items():
            if isinstance(value,list):
                f.allocations[key] = [float(x) for x in value]
            elif not isinstance(value,bool):
                f.allocations[key] = float(value)
        f['32'] = f.allocations['income'] + inputs.get('reviewed_schedule_e', 0)
        f['41'] = f['32']
        f.must_file = bool(inputs.get('pass_throughs') or inputs.get('reviewed_schedule_e') or f['41'])

    def title(f):
        return 'Schedule E (reviewed pass-through income)'
