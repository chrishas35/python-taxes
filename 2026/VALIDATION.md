# Implementation and validation report

Project: `/Users/chris/Development/github.com/chrishas35/python-taxes`.
Local branch: `tax-year-2026`. No pushes, PRs or publication.

The continuation expands the earlier scoped calculator into integrated federal
planning support. The single/joint business and ISO examples cover the federal
income categories in the existing 2025 examples. The API remains deliberately
strict rather than pretending all older per-line overrides are implemented.

## Results

* 32 standard-library synthetic tests pass on Python 3.15.3, including every
  Oklahoma table interval's endpoints (7,304 lookup assertions).
* All five existing 2025 examples pass in `.venv`. Plotly charts each have two
  finite traces, with 700 single-filer and 890 joint-filer points; display calls
  are intercepted, with no browser launch.
* The 1,826 Oklahoma table records match every value extracted from the
  hash-pinned official 2026 PDF; no inferred lower-income tax formula is used.
* Independently worked new examples produce:

| Synthetic scenario | Federal AGI | Regular tax | AMT | SE tax | Total federal tax |
|---|---:|---:|---:|---:|---:|
| Single business/investment | 114,646 | 15,553 | 0 | 707 | 16,260 |
| Joint business/investment, one eligible child | 214,646 | 28,723 | 0 | 707 | 27,230 |
| Joint business/investment, 100,000 ISO adjustment | 214,646 | 28,723 | 15,436 | 707 | 44,866 |

The expected values are worked from rate schedules in test comments, not copied
from another year's code. A separate K-1/HSA/8949/care/child/Form-3800 integration
case yields AGI 103,200, regular tax 7,544, and total tax 3,794.

Boundary tests cover SALT phase-down including MFS; exact 2/37 itemized reduction;
charitable floor/percentage restrictions and 8283 thresholds; per-spouse SE caps;
Medicare and NIIT thresholds; AMT phaseouts/capital stacking/MFS adjustment;
dependent-care rate changes; child credit phaseout and refund limits; HSA shared
limits; simplified QBI thresholds/minimum/loss; general/specified business credit
tax limits; state D/F/G rules; and duplicate/missing-review errors.

## Remaining limits and concrete blockers

* Current final general 1040 instructions still identify 2025. Federal tax-table
  lookup and final 2026 line-by-line output are not represented as complete.
  Estimates use final published rates and enacted law.
* Form 7203 basis, at-risk/passive/excess-loss worksheets and underlying K-1
  preparation remain external. Reviewed S-corporation basis is mandatory;
  unreviewed entries fail. Unequal partnership SE/QBI amounts require reviewed
  owner-level deduction allocation.
* Above-threshold Form 8995-A wage/UBIA/SSTB calculations require reviewed QBI.
  Mixed/above-cap charitable gifts, special capital gains, carryover-character
  worksheets and special AMT adjustments are explicitly outside coverage.
* Form 3800 classification/passive limits remain reviewed inputs; carryovers,
  carrybacks, transferred/elective-payment and special credits are not computed.
* Credit eligibility, EITC and other credit worksheets, partial-year/testing-rule
  HSA cases, special dependent-care cases and 8283 appraisal completion remain
  external. These are not claimed as calculated merely because transfers exist.
* Oklahoma A/B/C eligibility and income/sales-tax allocation within capped SALT
  remain external. Oklahoma EITC needs a reviewed 511-EIC base using its 2020
  eligibility reference; current federal EITC is not copied automatically.
  Taxable HSA distributions need an explicit reviewed state additional tax.
  Nonresident/out-of-state allocation, recapture, use-tax worksheets and penalties
  remain unsupported.

The detailed calculated/manual/unsupported matrix and input safeguards are in
[README.md](README.md); official references/publication status are in
[SOURCES.md](SOURCES.md). Every result remains `filing_ready=False`.
