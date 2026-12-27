"""Run the five annual examples in both 2025 and 2026 without chart windows.

Use ../.venv/bin/python check_legacy_examples.py from this directory, or invoke
from the repository root. Each example runs in a fresh interpreter.
"""
from pathlib import Path
import subprocess
import sys


root = Path(__file__).resolve().parent.parent
runner = '''
import contextlib, io, math, runpy, sys
from pathlib import Path
path = Path(sys.argv[1])
sys.path.insert(0, str(path.parent))
if 'marginal_rates' in path.name:
    import plotly.graph_objects as go
    def check_chart(figure):
        assert len(figure.data) == 2
        expected = 700 if 'single' in path.name else 890
        for trace in figure.data:
            assert len(trace.x) == len(trace.y) == expected
            assert all(math.isfinite(value) for value in trace.y)
    go.Figure.show = check_chart
with contextlib.redirect_stdout(io.StringIO()):
    runpy.run_path(str(path), run_name='__main__')
'''
for year in ('2025','2026'):
 for path in sorted((root / year).glob('example_*.py')):
    if path.name == 'example_returns.py': continue
    subprocess.run([sys.executable, '-B', '-c', runner, str(path)], check=True)
    print('PASS', year, path.name)
