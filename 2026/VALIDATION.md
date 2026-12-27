# Validation

Run from the repository root:

```sh
python3 -B -m unittest discover -s 2026 -v
python3 -B 2026/example_returns.py
.venv/bin/python -B 2026/check_legacy_examples.py
.venv/bin/python -B 2026/check_ok_table.py
```

The optional example/table checks need the dependencies in
`requirements-dev.txt`. Production calculations use the standard library.

## Reproducible checks

* 55 synthetic tests cover the active federal/state Form graphs, registration,
  comments/default reads, nested line overrides and downstream recalculation,
  printing, status enums, precision, `tax_due`, and marginal planning.
* Three actual 2025 example input dictionaries run against the active 2026
  entry point. The intentional adaptations are an explicit business-QBI review
  assertion and omission of the California-only schedule. Single/joint business
  income, distributions, child credits and the ISO AMT override are exercised.
* All five annual example scripts in both 2025 and 2026 run. Plotly display is
  intercepted; both finite traces have 700 single-filer or 890 joint-filer
  points. The complete sweeps test precision across deduction/tax phaseouts.
* Every endpoint of all 1,826 Oklahoma table intervals is checked. The separate
  official-PDF check verifies the publication hash and all extracted values.
* Existing independent examples retain AGI/tax results: single business and
  investments 114,646 / 16,260; joint with one eligible child 214,646 / 27,230;
  joint with a 100,000 ISO adjustment 214,646 / 44,866. The combined K-1/HSA/
  8949/care/child/3800 example retains AGI 103,200 and tax 3,794.
* Boundary checks cover SALT/MFS and charity floors/limits; section 68 and AMT;
  SE wage caps; Medicare/NIIT; child/care credits; spouse HSA allocations; QBI
  thresholds/minimum/loss; business-credit limits; state D/F/G and withholding;
  duplicate inputs; missing review assertions; and unsupported lines/forms.

## Accounted numerical changes

The annual API uses upstream line rounding and dependency ordering. Synthetic
comparisons against the earlier scoped implementation demonstrate these changes:

| Synthetic case | Earlier scoped result | Annual result | Explanation |
|---|---:|---:|---|
| Joint wages 100,000.50 each: AGI | 200,002 | 200,001 | Sum source cents before rounding the joint line |
| Same case: withholding 30,000.50 | 30,001 | 30,000 | Upstream `round()` ties to even |
| Wages 200,055 plus SE profit 500: half-SE deduction | 7 | 6 | Round 13 / 2 at the deduction line |
| Same case: Additional Medicare Tax | 5 | 4 | Round wage and SE tax lines separately; 0 + 4 |
| Same case: total federal tax | 36,860 | 36,859 | The Medicare difference; regular tax stays 36,842 |
| QBI 932 and REIT dividends 1,001: deduction | 387 | 386 | Round separate 20% components before adding |

Each case is independently accounted for in test comments, rather than accepting
an unexplained baseline update. Oklahoma keeps OTC half-up line rounding.
`disable_rounding=True` preserves source precision; tax-table lookups still have
discrete intervals. Assignment after construction is not reactive: change the
inputs and rebuild for recalculation, as in the annual planning workflow.

## Coverage limits and annual differences

The active F1040 is a Form subclass that computes its graph, not a wrapper around
a completed standalone result. Schedule SE, D and the qualified-dividend/tax and
planning methods retain the 2025 template flow. Named A/E/8949/8889/2441/8995/
6251/8812/8960/3800 forms integrate the verified scoped 2026 rules. Some scoped
worksheets remain pure helper functions; their Form classes expose the supported
transfers. Oklahoma follows the federal-first state convention, with reviewed
A/B/C transfers and calculated D/F/G children.

This is a supported subset of the annual filing implementation. General 1040,
Schedule A and 8995 instructions/forms still have publication gaps described in
[SOURCES.md](SOURCES.md). Subtotal line conventions follow the annual template
where final 2026 material is unavailable. Federal tax tables, full Schedule 1-A,
8606/1116/2210/8801 and 8995-A calculations, foreign/retirement/Social Security
worksheets, complex capital/charitable carryovers and special AMT cases remain
unsupported or require explicit reviewed totals. Unsupported keys/lines fail.
External credit and deduction transfers are not represented as calculated forms.

Additional deliberate differences from older callers are explicit payroll boxes,
QBI/eligibility/basis review gates, separate spouse HSA records, dominant nested
computed-line overrides during construction, and strict supported-line validation.
The 2025 state CA/IL implementations are not copied into 2026. Oklahoma residency,
A/B/C eligibility, capped-SALT allocation, 511-EIC base and special credits/taxes
remain external. Out-of-state allocation is rejected. All outputs remain planning
estimates with `filing_ready=False`; no filing, PDF filling or account operations
are implemented. See [README.md](README.md) for the form coverage matrix.

Review regressions cover deferred 2441 overrides, Oklahoma D/F/G overrides,
nested calculation-context restoration, HSA filing-status record counts and
separate spouse override records. Invalid counts raise ValueError before indexing.
