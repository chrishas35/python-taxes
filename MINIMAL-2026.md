# Minimal 2026 annual port

This branch starts with a tracked byte-for-byte copy of the 2025 annual tree,
including file modes. Its baseline commit is `98445b6`; both annual tree IDs
are `ae73b1a36675b30a37bc7a2f6a34f2ac013f1229`. Oklahoma and the earlier scoped
implementation remain intact on `tax-year-2026` at `a57d308`.

The annual Form interface, rounding, comments, graph, examples, planning,
schedule aggregation and automatic 8606, Social Security, senior deduction,
8995-A, 1116, 8801 and 2210 paths are retained. Tests and validation tooling
are outside the annual directory. No schemas or replacement calculator are added.

## Necessary annual changes and sources

| Changed module / hunks | Reason and authority |
|---|---|
| f1040 constants and QBI selection | 2026 standard/age deductions, ordinary/capital brackets and distinct QBI thresholds in [Rev. Proc. 2025-32](https://www.irs.gov/irb/2025-45_IRB); threshold includes equality. Surviving spouse QBI uses the all-other threshold, not the joint income-tax bracket. |
| f1040 nonitemizer cash deduction and section 68 | [2026 Pub. 505](https://www.irs.gov/publications/p505), [IRC 68](https://uscode.house.gov/us/usc/119-124/t26/s68/); eligible cash input is capped and itemized reduction uses 2/37 after QBI. |
| f1040sse and f1040 SS maximum | [SSA 2026 fact sheet](https://www.ssa.gov/cola/factsheets/2026.html): wage base 184500 and maximum employee withholding 11439. |
| f1040sa SALT and charitable floor | Pub. 505, [IRC 164](https://uscode.house.gov/us/usc/119-124/t26/s164/), [IRC 170](https://uscode.house.gov/us/usc/119-124/t26/s170/): cap/phaseout amounts, full MFS reduction rate, 0.5% AGI charitable floor. |
| f6251 constants, phaseout/MFS and section-68 reversal | [2026 Form 6251](https://www.irs.gov/pub/irs-pdf/f6251.pdf), Rev. Proc. 2025-32 and [IRC 55](https://uscode.house.gov/us/usc/119-124/t26/s55/): 50% phaseout, revised MFS endpoints and associated class-qualified constants; section 68 does not reduce AMT deductions. The existing capital-gain 25% component stays unchanged. |
| f2441 benefit cap and rate schedule | [Final 2026 instructions](https://www.irs.gov/pub/irs-pdf/i2441.pdf): 7500 benefit cap and 50%-to-20% credit with separate joint thresholds. Status retained only to apply that annual rate change. |
| f8995/f8995a | [IRC 199A](https://uscode.house.gov/us/usc/119-124/t26/s199A/) and Rev. Proc.: thresholds, 75000/150000 phase-in widths, new eligible 400 minimum and new cash deduction's income-limit effect. |
| f8801 labels | Filing year becomes 2026 and carryforward year 2027; computation untouched. |
| ca540 brackets/credits and ca540sca standard deduction | [FTB 2026 rate schedules](https://www.ftb.ca.gov/forms/2026/2026-540-tax-rate-schedules.pdf), [FTB October indexing bulletin](https://www.ftb.ca.gov/about-ftb/newsroom/tax-news/2026/10.html). Only explicitly published values changed. |
| il1040 exemption | [Official 2026 IL withholding guide](https://tax.illinois.gov/forms/withholding/2026/il-700-t-withholding-guide-tables.html) publishes 2925 and unchanged 4.95% rate; final return implementation is not fully verified. |

`nonitemizer_cash_charity` is an externally eligibility-checked eligible cash
amount, not a second Schedule A gift. `qbi_minimum_eligible=True` explicitly
affirms the statutory active-business/material-participation and aggregate 1000
QBI conditions; the existing inputs cannot determine material participation.
Default false does not imply ineligibility. No raw business facts are inferred.

## Provisional rules and inherited limitations

This is not a completed, verified 2026 return implementation. Current general
1040, Schedule A, 8995 and 8995-A final instructions/forms have publication gaps;
working line conventions remain inherited where final material is unavailable.
Full final-form reconciliation remains for independent review. No unavailable
worksheet is represented as verified merely because the copied code executes.

California final 2026 540 instructions and Schedule P URLs were unavailable
when checked. CA exemption-credit/itemized phaseout thresholds and Schedule P
AMT parameters remain copied 2025 values, **not verified 2026 values**. The federal charitable floor is reversed for California using
[FTB analysis of PL 119-21 section 70425](https://www.ftb.ca.gov/about-ftb/data-reports-plans/summary-of-federal-income-tax-changes/).
Other state conformity adjustments remain unresolved. Do not rely on the CA totals as verified 2026
results. Illinois final return schedules/conformity/credits have not all been
verified; only its published exemption/rate were checked. These state gaps are
explicit rather than guessed from inflation. Neither state is claimed complete.

The copied framework still has its existing limitations: tax-table rounding
TODOs, unsupported SSTB/multiple-business 8995-A cases, externally supplied HSA
limits/eligibility, 2210 penalty TODO, incomplete charitable percentage-limit/
carryover worksheets, and restricted foreign-credit/AMT cases. New charitable
floor carryover ordering and mixed-limit exceptions need final worksheets;
this minimal change applies the floor to the existing gift subtotal only.
Do not infer support for those exceptions. No existing automatic coverage was
removed to conceal these gaps. Existing MFS care rejection and other upstream
bugs are retained unless a necessary annual change touches the calculation.
The new QBI cash deduction adjustment does not repair older unrelated owner-
deduction issues. In particular, the prior senior/QBI interactions require review.

## Reproduce checks

```sh
.venv/bin/python -B -m unittest discover -s tests -p test_2026_minimal.py
.venv/bin/python -B tests/check_annual_examples.py
```

The second check uses optional Plotly, intercepts display, and validates all five
2025 and five 2026 examples, including the complete marginal sweeps. Synthetic
checks independently exercise annual rate tax, graph retention, 8606/SS/senior/
foreign-credit paths, care boundaries, MFS AMT, SE cap, SALT, charitable floor,
section 68/AMT, QBI threshold equality and eligible minimum. Their passing status
establishes regression coverage for these cases, not certification of inherited
or provisional rules. Earlier annual trees and the original branch remain intact.


Automatic deduction selection compares the final line 14 totals of both
permitted elections, including QBI, eligible cash charity and section 68.
A private deduction-only constructor pass preserves the existing calculation
ordering and rounding; only the selected graph proceeds to tax and credits.
Explicit itemize_deductions choices remain authoritative; ties use standard.
California restores only the amount removed by the new federal floor, in
addition to separate Schedule CA adjustments. Those manual adjustments should
exclude this automatically restored floor; percentage ceilings and other
state differences still require their existing manual inputs.
