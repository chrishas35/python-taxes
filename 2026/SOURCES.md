# Official rule ledger — checked 2026-12-27

Official IRS, OTC and enacted United States Code references only. Mutable URLs
must be rechecked before use beyond planning. No draft worksheet is presented
as final 2026 instructions.

| Rule | Source | Status/application |
|---|---|---|
| Rates, deductions, AMT, CTC amounts, QBI thresholds | [Rev. Proc. 2025-32 section 4](https://www.irs.gov/irb/2025-45_IRB) | Final 2026 amounts; sections .01–.05, .10, .14, .26 |
| SALT, charitable/nonitemizer deduction and planning worksheets | [Publication 505 (2026)](https://www.irs.gov/publications/p505) | Final estimated-tax guidance; no filing tax-table substitution |
| SALT phase-down/MFS | [IRC 164](https://uscode.house.gov/us/usc/119-124/t26/s164/), [Schedule A instructions](https://www.irs.gov/instructions/i1040sca) | Continuing statutory formula with published 2026 values; current instructions identify 2025 |
| Overall itemized limitation | [IRC 68](https://uscode.house.gov/us/usc/119-124/t26/s68/) | Exact 2/37 fraction; Pub. 505's rounded 5.4% description is not an exact rate |
| Charitable limits/floor | [IRC 170](https://uscode.house.gov/us/usc/119-124/t26/s170/) | Unmixed current-year ordinary 50%-property or 60%-cash gifts only; mixed/above-cap cases rejected |
| Noncash documentation | [8283 instructions](https://www.irs.gov/instructions/i8283) | Flags only; no appraisal/substantiation determination |
| Transaction transfers | [8949 instructions](https://www.irs.gov/instructions/i8949) | Current instructions identify 2025; continuing proceeds/basis/adjustment mechanics only |
| Social Security taxable maximum | [SSA 2026 fact sheet](https://www.ssa.gov/cola/factsheets/2026.html) | Final $184,500 annual base; annual Schedule SE port |
| SE factor, rates, cap | [IRS SE guidance](https://www.irs.gov/businesses/small-businesses-self-employed/self-employment-tax-social-security-and-medicare-taxes), [2026 SE](https://www.irs.gov/pub/irs-pdf/f1040sse.pdf) | Published 2026 normal-method rules |
| Additional Medicare | [8959 instructions (2026)](https://www.irs.gov/instructions/i8959) | Final 2026 instructions |
| NIIT | [8960 instructions](https://www.irs.gov/instructions/i8960) | Current publication identifies 2025; continuing normal income/rate/threshold rules |
| AMT | [2026 Form 6251](https://www.irs.gov/pub/irs-pdf/f6251.pdf), [IRC 55](https://uscode.house.gov/us/usc/119-124/t26/s55/), [IRC 56](https://uscode.house.gov/us/usc/119-124/t26/s56/) | Final form, law and Rev. Proc.; 50% phaseout/MFS adjustment, no section 68 for AMT. Current instruction PDF remains 2025 |
| QBI | [IRC 199A](https://uscode.house.gov/us/usc/119-124/t26/s199A/), [8995 instructions](https://www.irs.gov/instructions/i8995) | Enacted active minimum plus published thresholds; current instructions/form remain 2025; 8995-A phase-in not inferred |
| Basis/loss safeguards | [7203 instructions](https://www.irs.gov/instructions/i7203) | Basis/at-risk/passive/other limitations externally reviewed before transfer |
| Business credit limits | [2026 Form 3800 Part II](https://www.irs.gov/pub/irs-pdf/f3800.pdf), [instructions](https://www.irs.gov/instructions/i3800) | Final form arithmetic; current instructions identify 2025. Classification/passive limits external |
| Child/dependent credit | [2026 Schedule 8812](https://www.irs.gov/pub/irs-pdf/f1040s8.pdf) | Final form mechanics, published amounts; eligibility external |
| Dependent care | [2026 2441 instructions](https://www.irs.gov/pub/irs-pdf/i2441.pdf) | Final credit schedule, exclusion/earned-income/tax limits |
| HSA | [2026 8889 instructions](https://www.irs.gov/pub/irs-pdf/i8889.pdf), [Rev. Proc. 2025-19](https://www.irs.gov/pub/irs-drop/rp-25-19.pdf) | Final limits and separate-spouse/shared-base rules; full-year normal cases |
| Oklahoma 511 | [2026 resident packet](https://oklahoma.gov/content/dam/ok/en/tax/documents/forms/individuals/current/511-Pkt.pdf) | Current final packet; deductions/credits/proration and complete table/worksheet |
| Oklahoma schedule line mechanics | [Final 2026 Form 511](https://oklahoma.gov/content/dam/ok/en/tax/documents/forms/individuals/current/511.pdf) | D/F/G arithmetic; 511-EIC base uses 2020 eligibility rules, not automatically 2026 federal EITC |

Oklahoma packet SHA-256:
`bb72d165c5781db1118a027978c214a22426abd2551901fe3154a50422764f23`.
Its 1,826 CSV rows come from pages 25–35. `check_ok_table.py` verifies the
packet hash, year, every value, row count and continuity.

The current [1040 instruction PDF](https://www.irs.gov/pub/irs-pdf/i1040gi.pdf)
identifies 2025. The [2026 form](https://www.irs.gov/pub/irs-pdf/f1040.pdf) is
available, but does not establish that all instructions are final. Draft 2026
6251/8995-A/1040 guidance was distinguished during research and was not used as
a substitute for enacted law or final published values. No old filing tax table
has been relabeled 2026; federal outputs remain planning estimates.

The current Schedule A PDF still identifies 2025. The annual Schedule A
subtotal interface follows that template with the enacted 2026 charitable
floor and SALT values; it is not represented as final 2026 form completion.
State 511/D/F/G numbered transfers were checked against the final 2026 Form
511. State amounts use OTC half-up rounding; federal annual compatibility uses
upstream ties-to-even `round()` at line assignment, with a precision toggle.
