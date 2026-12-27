"""Reproduce the committed OTC table from its official PDF and compare all rows.

Requires pypdf only for this development check, not for the tax calculator.
The PDF's full hash is recorded to identify the exact publication checked.
"""
import csv
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from urllib.request import urlopen
from pypdf import PdfReader

URL = 'https://oklahoma.gov/content/dam/ok/en/tax/documents/forms/individuals/current/511-Pkt.pdf'
SHA256 = 'bb72d165c5781db1118a027978c214a22426abd2551901fe3154a50422764f23'

data = urlopen(URL).read()
assert sha256(data).hexdigest() == SHA256, 'Official packet changed; review the new edition before updating data'
reader = PdfReader(BytesIO(data))
assert '2026' in reader.pages[0].extract_text()
text = '\n'.join(page.extract_text() for page in reader.pages[24:35])
matches = re.findall(r'^\s*([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s*$', text, re.M)
rows = sorted(set(tuple(int(value.replace(',', '')) for value in match) for match in matches))
rows = [row for row in rows if row[0] < row[1] <= 95000 and (row[1]-row[0] == 50 or row[0] == 0)]
assert len(rows) == 1826
assert rows[0][0] == 0 and rows[-1][1] == 95000
assert all(a[1] == b[0] for a,b in zip(rows, rows[1:]))
with Path(__file__).with_name('ok_tax_table.csv').open() as stream:
    committed = [tuple(map(int,row)) for row in list(csv.reader(stream))[1:]]
assert committed == rows
print('PASS: all 1,826 Oklahoma table rows match the official 2026 packet')
