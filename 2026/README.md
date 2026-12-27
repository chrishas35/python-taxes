# 2026 federal and Oklahoma planning calculations

Run from the repository root:

```sh
python3 -m unittest discover -s 2026 -v
python3 2026/example_returns.py
python3 -m venv .venv
.venv/bin/python -m pip install -r 2026/requirements-dev.txt
.venv/bin/python 2026/check_legacy_examples.py
.venv/bin/python 2026/check_ok_table.py
```

Production calculations use only Python's standard library. Plotly and pypdf
are optional development dependencies installed in the local `.venv`.
Import `F1040` from this directory and pass a dictionary; see
`example_returns.py` and `test_integration.py` for synthetic examples.
The active `F1040` inherits the annual `Form` class and builds named supporting
forms before transferring their lines. Earlier years are unchanged.
`filing_ready` remains **False**: rates are planning schedules, not the IRS
tax table, and several forms require external review. No submission, PDF filling,
or electronic filing is implemented.

## Coverage by form

| Form | Calculated | Manual or unsupported |
|---|---|---|
| 1040 | Five statuses; income, deductions, tax, payments and balance | Retirement/Social Security income, foreign exclusions, special elections unsupported |
| Schedule A | Medical floor; 2026 SALT phase-down/MFS cap; cash-public-charity 60% / ordinary-property-public-charity 50% limit checks; charitable floor; exact section 68 reduction | Mortgage interest already limited externally. Mixed charity categories, above-cap gifts/carryovers, capital-gain property, conservation gifts, investment interest, casualty/gambling worksheets unavailable |
| Nonitemizer charity | Eligible cash-gift cap | Recipient eligibility external; exclude DAF/supporting-organization gifts |
| 8283 | Noncash form/appraisal-review flags | Substantiation, appraisal exceptions/grouping and form completion external |
| 8949 / D | Reviewed proceeds minus basis plus adjustments; short/long netting, annual loss limit, qualified-dividend stacking | Holding term/basis/wash sales reviewed externally. Special-rate gains, section 1250, investment-interest elections and carryover-character worksheets unsupported |
| Schedule C / SE | Net-profit transfer; per-spouse SE taxes/wage caps and half-SE deduction | Profit already computed. Optional methods, farm/church/railroad/foreign coverage unsupported |
| Schedule E / K-1 | Reviewed allowed ordinary income, QBI, passive NIIT allocation and partnership SE earnings | Raw K-1 parsing, basis, distributions, at-risk/passive/excess-loss worksheets external. Separately stated items go to their respective inputs once |
| 7203 | Mandatory review safeguard for every S-corporation entry | Basis, distributions, suspended losses, debt restoration external; flag is an assertion, not basis calculation |
| 8995 | Below-threshold simplified QBI, negative QBI balance, REIT dividends, active-business minimum | Above-threshold 8995-A phase-in requires reviewed deduction. Prior REIT losses/PTP/cooperatives/tip exclusions and owner adjustments external |
| 8959 | Wage/SE Additional Medicare Tax; withholding reconciliation from explicit Medicare withholding | No railroad compensation; income-tax withholding input excludes Medicare withholding |
| 8960 | Interest/dividends, capital income, reviewed passive income and NIIT | Expense allocation external; no inferred SALT allocation or foreign MAGI modifications |
| 6251 | Standard/SALT addbacks, 2026 exemptions/phaseout, MFS adjustment, ordinary/capital computation, ISO/preference transfer | AMT basis/foreign credit/NOL/depreciation adjustments external; no minimum-tax-credit carryovers |
| 8812 | Reviewed child/other-dependent counts, phaseout, nonrefundable/earned-income ACTC | Eligibility external; three-child payroll/EITC alternative supplied externally when relevant |
| 2441 | 2026 credit schedule, earned-income limits, benefit exclusion, taxable-benefit integration | Explicit plan limit/prior taxable-benefit inclusion required. MFS/deemed-income/prior-year/self-employed-benefit/multiple-benefit-owner cases unsupported |
| 8889 | Separate full-year spouse records, shared family base, individual catch-up, deduction/distributions/20% tax | Eligibility/expenses external. Partial-year/testing/Archer MSA/funding/rollover/excess/5329 cases unsupported |
| 3800 | Part II general/specified credit tax limits on classified, already passive-limited pass-through credits | Generation/classification/passive limits external. MFS/carryover/back/transfer/elective-payment/special categories need reviewed total |
| EITC / other credits | Reviewed transfers | No eligibility worksheets; unclassified reviewed pools cannot mix with calculated care/dependent credits |
| Oklahoma 511 | Full tax table and high-income worksheet; AGI bridge; standard deduction; reviewed exemptions; F child/care credit; G percentage/proration of reviewed 511-EIC base; withholding/estimates | 511-NR/574/511-E out-of-state allocation/511-TX/recapture/penalties and automatic use tax unsupported; taxable HSA withdrawals need explicit state additional tax |
| Oklahoma A/B/C/D | A/B/C reviewed totals; D cap and medical/charity exceptions from calculated federal A plus reviewed state-tax allocation | Eligibility and capped-SALT income/sales-tax allocation external; alternatively provide reviewed D total; itemizing choices must agree |

`capital_loss_carryforward` is only the unabsorbed aggregate after the annual
loss cap, **not** a completed carryover worksheet. Income absorption and short/
long character need external computation.

## Input contract

* `status`: `FilingStatus.SINGLE`, `JOINT`, `SEPARATE`, `HEAD`, or `WIDOW`,
  imported from `form`. Strings remain accepted as a compatibility convenience.
* Wages/payroll/business amounts are per person, with two-element lists for
  joint business/care work. Simple returns can use combined joint wages.
  Explicit W-2 Medicare wages are mandatory with wages; SE requires explicit
  Social Security wages, including zero. `withholding` is income tax only;
  `medicare_withheld` supplies a separate Additional Medicare credit.
* `business_income` minus `business_expenses` is net profit; this code does not
  prepare Schedule C business books.
  `business_qbi_reviewed=True` affirms QBI eligibility before the automatic SE
  deduction. Other owner deductions require reviewed QBI computation.
* Each `pass_throughs` record requires `kind` (`s_corp`/`partnership`), `owner`
  (0/1), `allowed_income`, `qbi`, `passive`, `se_profit`, and
  `limitations_reviewed=True`; S corporations need `basis_7203_reviewed=True`.
  QBI is after loss limits but before owner SE deduction. `business_credit`
  is after passive limits; `credit_category` is `general`/`specified` for auto
  tax limits, or requires a reviewed allowed Form 3800 total.
* `schedule_a` requires `eligibility_reviewed=True`. Alternative
  `reviewed_itemized` is **before section 68**, with an allowable
  `reviewed_amt_itemized` counterpart. Section 68 is applied once by this code.
* `transactions`: reviewed `term` (`short`/`long`), `proceeds`, `basis`, optional
  signed `adjustment`, and `adjustments_reviewed=True`. Aggregate capital inputs
  cannot coexist with transaction records.
* `hsa`: one record per spouse including zero records; `coverage` is `self`,
  `family`, or `none`. `full_year_eligible=True` affirms unchanged coverage/
  eligibility for contributed amounts. Family `base_allocation` is explicit for
  both spouses; catch-up cannot transfer. Cafeteria contributions are `employer`,
  not `personal`. `qualified_expenses` is only the eligible portion of reported
  distributions; `penalty_exception` affirms a valid age/disability exception.
* `care`: `persons`, `expenses`, `eligibility_reviewed=True`. With benefits,
  explicit `plan_limit`, `benefit_owner`, `taxable_benefits_in_wages` prevent
  employer-plan assumptions and income double counting.
* `dependents` supplies eligible `children` and/or `other_dependents` with
  `eligibility_reviewed=True`. `reviewed_eitc` is separate from ACTC.
* `reviewed_*` means externally completed calculations. Reviewed Schedule E
  requires NIIT allocation and QBI deduction. Other deductions need allowable
  AMT counterparts. Tax/adjustment totals need exclusion-of-calculated-items
  flags when relevant. Reviewed Form 3800 replaces, not adds to, its calculation.
* Oklahoma combined `payments` cannot coexist with `withholding`/estimates.
  Provide reviewed eligible exemptions, state schedule totals and use tax.
  `reviewed_ok_eic_base` comes from Form 511-EIC, whose eligibility rules refer
  to 2020; it is not automatically the current federal EITC. Taxable HSA
  distributions require `reviewed_hsa_additional_tax`. Reviewed credit pools
  must explicitly exclude calculated F/G credits when both are present.
  For calculated 511-D, supply `reviewed_state_income_tax_in_salt`; it is the
  income/sales-tax portion actually included after the federal SALT cap. It
  cannot be combined with `reviewed_ok_itemized`.

Unknown keys, missing review assertions and unsafe combinations raise errors.
Warnings/`required_forms` expose remaining work. Omitted amounts mean zero,
not reviewed. Federal line writes use upstream `round()` (ties to even); `disable_rounding=True`
keeps floating precision throughout the graph. Oklahoma lines follow OTC half-up
rounding, also disabled in precision mode. Tax-table lookup remains discrete.
See [SOURCES.md](SOURCES.md) for rules and publication status.

## Annual API and planning

```python
from form import FilingStatus
from f1040 import F1040
from ok511 import OK511
import plan

inputs = dict(status=FilingStatus.SINGLE, exemptions=1,
              wages=100000, wages_ss=100000, wages_medicare=100000,
              medicare_withheld=1450, withholding=20000,
              state_withholding=5000)
federal = F1040(inputs)
state = OK511(inputs, federal)
federal.printAllForms()
state.printAllForms()
print(federal['11a'], federal.get('2a'), federal.tax_due())
rate, before, after = plan.marginal_tax_rate(F1040, inputs, 'wages')
```

Annual inputs include `capital_gain_short`, `capital_loss_short`,
`capital_gain_long`, `capital_loss_long`, `capital_gain_dist`,
`capital_gain_carryover_short/long` (signed losses), `can_be_dependent`,
`age_blind_boxes`, `business_income/expenses`, `qualifying_children`,
`other_dependents`, `state_withholding`, `extra_state_tax_payments`,
`itemize_deductions`, and a list of federal `estimated_payments`.
Eligible child/dependent counts and mortgage amounts are externally reviewed
facts, including when supplied using annual names. Business QBI still requires
`business_qbi_reviewed=True`. Explicit Medicare wages and SE Social Security
wages remain required; unknown inputs fail rather than silently omitting forms.

Nested dictionaries such as `F1040={'1a': 110000}` and
`F1040sa={'11': 5000}` override supported lines before downstream calculations.
`F6251={'2i': 50000}` transfers an externally determined ISO adjustment.
Separate spouse `F1040sse` overrides may use two dictionaries. Joint `F8889`
overrides require two dictionaries, including an empty record for a spouse
without an override; a shared dictionary is rejected to prevent double counting.
The accepted line sets are explicit in `f1040.FORM_LINES`; unsupported lines
raise errors. Overrides of computed lines are manual amounts; they do not
substantiate eligibility or recalculate independent source facts. Rebuild the
return after changing inputs; assignment after construction is not reactive.
Comments, props, registration, zero-default indexing, nullable `get`, printing,
`tax_due`, and `plan` follow the annual interface.

Oklahoma follows `OK511(inputs, federal)` and uses `state_withholding` by
default. Put reviewed state-only amounts in `inputs['ok']`, using the names
listed above, or use numbered reviewed `OK511A/B/C` dictionaries. Their totals
are transferred to 511; their eligibility is not calculated. `OK511D/F/G`
children expose the supported deduction/credit calculations. Numeric `OK511`
overrides recalculate downstream lines. Out-of-state line 4 and unsupported
schedules are rejected. Generic reviewed credit pools remain planning transfers,
not completed credit forms. For combined federal/state marginal planning,
construct both inside the callable supplied to `plan` and sum `tax_due()`.

Earlier scoped aliases (`business_profit`, `short_gain`, `long_gain`,
`dependent`, `age_blind_count`) remain accepted; duplicate aliases fail.
`resident_511` remains a compatibility summary of the active `OK511` graph.
The named forms use the 2025 annual dependency conventions and 2026 rules.
Where final 2026 instructions/forms are unavailable, supported subtotal line
conventions remain provisional; printed output is not a completed filing form.

## Verification

Tests include actual 2025 example dictionaries run against 2026; printing,
line overrides and dependent recalculation; precision and marginal planning;
single/joint/business/ISO cases; K-1/HSA/8949/care/child/Form-3800 integration;
credit/tax boundaries; review safeguards; and every Oklahoma row boundary.
The example runner executes both years' five annual examples and validates
chart data without opening a browser. The official table check pins the PDF
hash and compares every value. See [VALIDATION.md](VALIDATION.md).
