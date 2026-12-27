# 2026 planning support — partial, not filing ready

Run `python3 -m unittest discover -s 2026 -v` from the repository root.
No dependencies. Import `F1040` from this directory, pass a dictionary, and
inspect `.agi`, `.deduction`, `.taxable_income`, `.regular_tax`, `.total_tax`,
`.refund`, `.amount_due`, and `.warnings`. Status is one of `single`, `joint`,
`separate`, `head`, `widow`; wages are combined, not a spouse array.
The older annual APIs remain unchanged; this is a deliberately smaller API.

## Coverage

| Form/calculation | Implemented | Limits |
|---|---|---|
| 1040 | Income aggregation, deductions, ordinary rates, payments and balance | Partial planning only; no IRS tax-table lookup |
| Standard deduction | All five statuses, dependent wage-only earned income, aged/blind | Caller determines eligibility; no kiddie tax |
| Schedule D / qualified dividends | Aggregate short/long netting, capital-loss limit, 0/15/20% stacking | No transactions, carryover character worksheets, collectibles, section 1250 or investment-interest elections |
| Schedule A | Reviewed total can replace standard deduction | No expense eligibility, SALT phaseout, charitable floor or high-bracket benefit limitation calculation |
| Schedule E / K-1 | Reviewed allowed taxable income total | No basis, at-risk, passive-loss, SE, foreign, PTE or QBI determination |
| 8995 / Schedule 1-A | Externally reviewed deduction totals only | No automatic computation |
| Credits / 8812 | Reviewed nonrefundable/refundable totals only | No child, dependent-care, EITC, education, foreign or other eligibility calculation |
| 6251 / 8959 / 8960 / SE | Reviewed other-tax total only | Not automatically assessed; omission can materially understate tax |
| Oklahoma 511 | Resident AGI bridge, deduction selection, exemption count and worksheet at taxable income >= $95,000 | No table below $95,000; no 511-NR, out-of-state allocation, use tax, penalties or credits computation |

Every result has `filing_ready=False`; zero omitted supporting amounts do not
mean those forms were checked. Unknown federal inputs raise an error. The
`reviewed_*` fields must already include all applicable limitations and be
independently computed. They are not evidence that a supporting form is covered.
For Oklahoma, supply the reviewed eligible exemption count and, when federal
itemizes, a reviewed Schedule 511-D total. The returned state balance is partial.
Do not use this API to prepare or file a return without completing these gaps.

## Official sources checked 2026-12-27

* [IRS Rev. Proc. 2025-32, section 4](https://www.irs.gov/irb/2025-45_IRB): final 2026 rate schedules, preferential-gain thresholds and standard deductions.
* [IRS 2026 Form 1040](https://www.irs.gov/pub/irs-pdf/f1040.pdf): current form labels; this is not proof that all instructions are final.
* [IRS current instructions](https://www.irs.gov/pub/irs-pdf/i1040gi.pdf): retrieved document identifies tax year **2025**, so not treated as final 2026 instructions. No speculative 2026 tax table or new deduction worksheets were generated.
* [OTC 2026 Form 511 packet](https://oklahoma.gov/content/dam/ok/en/tax/documents/forms/individuals/current/511-Pkt.pdf): current 2026 packet, pages 9–10 and 35 support the resident bridge and high-income worksheet. Software-developer proofs are not used as final instructions.

Mutable official URLs must be checked again before filing. Draft provisions are
not used to generate tax calculations. No household information is used.

## Repository and verification

The existing fork was cloned without overwriting files. Its master was
`0a6e260`; upstream master `da09e64` was three commits ahead with no fork-only
master commits. Only local branch `tax-year-2026` was fast-forwarded; fork master
and the remote `chrishas35/python313` branch were preserved. No pushes or PRs.

Synthetic tests cover bracket boundaries, joint returns, dependent deductions,
investments, losses, reviewed itemizing/K-1/credits and Oklahoma worksheet/gates.
These verify the scoped arithmetic, not comprehensive tax-law compliance.

Validation result: all 11 new tests pass on Python 3.15.3. The existing 2025
single, joint, and joint-AMT examples run successfully. Both marginal-rate
plotting examples require Plotly, which is absent in this environment; their
execution remains unverified. Historical source files match upstream exactly.
