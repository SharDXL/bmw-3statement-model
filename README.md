# BMW Group — 3-Statement Financial Model

**Project 3 of BMW Equity Research Series**

A linked Income Statement, Balance Sheet, and Cash Flow model for BMW Group covering FY2022A–FY2025A (historical) and FY2026E–FY2028E (forecasts). The primary output — Industrial FCF — feeds directly into P4 (DCF Valuation).

---

## What This Project Does

Most Python finance projects pull a P/E ratio from yfinance and call it a model. This is different. It builds BMW's three financial statements from annual report data, applies analyst assumptions to project forward three years, and outputs the specific cash flow figures that go into a DCF.

**The core question this model answers:** If the Neue Klasse platform delivers the margin recovery BMW management is guiding for, what does the earnings and cash flow trajectory look like — and does the current stock price reflect that?

---

## Setup

```bash
pip install pandas plotly
python analysis.py
```

---

## Project Structure

```
P3_BMW_3Statement_Model/
├── data/
│   ├── bmw_income_statement.csv    # IS: FY2022–FY2025 (actuals + estimated)
│   ├── bmw_balance_sheet.csv       # BS: FY2022–FY2025
│   ├── bmw_cashflow.csv            # CF: FY2022–FY2025
│   └── bmw_assumptions.csv         # Forecast drivers: FY2026E–FY2028E
├── model.py                         # 3-statement model + forecast engine
├── charts.py                        # 4 Plotly visualisations
├── analysis.py                      # Runner — prints summary + saves charts
└── output_charts/                   # Generated HTML charts (after running)
```

---

## Data Sources

| Year | Source | Status |
|------|--------|--------|
| FY2022 | BMW Annual Report 2022 | Actual — includes ~€6bn one-time gain (Mercedes stake) |
| FY2023 | BMW Annual Report 2023 | Actual |
| FY2024 | BMW Annual Report 2024 | Actual — IBS recall-impacted |
| FY2025 | BMW Annual Report 2025 (pub. March 2026) | Actual — model figures are estimates; see note below |
| FY2026–2028E | Analyst assumptions | Neue Klasse Base Case (see assumptions.csv) |

> **FY2025 Actuals vs Model Estimates:** BMW AR2025 (published March 12, 2026) shows FY2025 Group revenue of €133.5bn (model estimated ~€138bn) and EBIT margin of 7.6% (vs model assumption). China revenue came in at €24.8bn (18.6% of group), down sharply from €40.8bn in FY2023. BEV deliveries reached 442,059 units (17.9% mix), below the model's more aggressive BEV ramp assumption. The model income statement data files should be updated with AR2025 figures before using this model for P4 DCF inputs.

---

## Key Design Decisions

**1. Industrial vs. Group Financials**

BMW Financial Services (BMW Bank, leasing arm) has a loan book of ~€140bn. This creates ~€130bn of financial liabilities that are matched assets — not industrial leverage. The balance sheet looks like a bank because BMW *is* partly a bank.

In this model:
- Group figures = as reported (including FinServ)
- **Industrial FCF = Operating CF − Capex** (the automotive business cash generation, ex-FinServ funding flows)
- Industrial FCF is what gets discounted in P4. Group net debt is not used for DCF EV bridge.

**2. FY2022 Normalization**

FY2022 reported net profit of €18.6bn includes ~€6bn in one-time gains from the disposal of a stake in Mercedes-Benz AG. EBIT (€18.6bn, 13.1% margin) was genuinely strong due to supply constraints and pricing power, and is the right metric to use for that year's operational performance. EPS for trend analysis should use normalized ~€19.50 figure.

**3. FY2024 Context**

BMW's EBIT margin collapsed from 11.0% (FY2023) to 6.0% (FY2024) — the largest single-year margin drop in the company's modern history. The cause was the Integrated Braking System recall affecting ~1.5M vehicles globally, which cost approximately €1.5bn in provisions charged to H2 2024 EBIT. The recall was a supplier fault (Continental AG). This is a non-recurring event — the investment thesis is that margins normalize and then expand through Neue Klasse.

**4. Forecast Assumptions (Neue Klasse Base Case)**

| Metric | FY2026E | FY2027E | FY2028E | Rationale |
|--------|---------|---------|---------|-----------|
| Revenue Growth | +1.6% | +4.2% | +4.7% | China stable; N. America + Europe recovery |
| EBIT Margin | 8.5% | 9.5% | 10.5% | NK platform reduces BEV manufacturing cost ~25-30% |
| D&A | €9.5bn | €10.0bn | €10.5bn | NK assets coming online (Debrecen plant) |
| Capex | €7.5bn | €7.0bn | €6.0bn | Peak NK investment FY2026-27, then declining |
| Tax Rate | 33% | 33% | 33% | Consistent with FY2023 effective rate |

---

## Output Charts

| Chart | File | What It Shows |
|-------|------|---------------|
| Revenue & EBIT Margin | `01_revenue_ebit_margin.html` | The recovery trajectory from FY2024 trough |
| EBITDA Waterfall | `02_ebitda_waterfall.html` | How EBITDA expands from €17.4bn to €35.8bn |
| Industrial FCF | `03_industrial_fcf.html` | Cash generation quality + P4 DCF inputs |
| EPS & DPS | `04_eps_dps.html` | Shareholder return story FY2022–FY2028E |

---

## Key Findings (corrected 06 July 2026 — see note below on why these numbers changed)

**FY2025A actuals (real, not modelled):** Automotive EBIT margin came in at 5.3% and Automotive segment free cash flow at EUR 3.24bn — both sourced directly from BMW's FY2025 results press release (12 March 2026). An earlier version of this model had FY2026E Automotive margin at 8.5% and had never checked that assumption against what actually happened in FY2025; once the real FY2025A figures came in, the FY2026-28E forecast was rebuilt from BMW's own stated guidance (Automotive EBIT margin 4-6% for FY2026) rather than the original, more optimistic assumption.

**Corrected forecast trajectory:** Automotive EBIT margin now modelled at 5.0% (FY2026E) → 6.5% (FY2027E) → 8.0% (FY2028E) — the FY2028E figure is deliberately set *above* BMW's own 5-7% through-cycle target band as an explicit bull-case assumption (full Neue Klasse cost efficiencies), not an extrapolation error. FY2025A Industrial FCF of EUR 3.24bn is the real base the forecast builds from — a large correction from this model's original EUR 11.6bn estimate, which is exactly the kind of error that would have propagated straight into P4's DCF valuation if it hadn't been caught.

**Why this matters more than the specific numbers:** the original bug wasn't a typo — it was applying an Automotive-margin assumption to Group revenue instead of Automotive revenue, and building forecast FCF off Group net income (which includes ~EUR 2.4bn/year of Financial Services profit that isn't part of Automotive cash generation). Both are the kind of structural modelling errors that look fine until you check them against what the company actually reported.

---

## What Comes Next

**BMW DCF Valuation (P4):** The corrected Industrial FCF figures from this model (EUR 3.24bn FY2025A, growing under the revised forecast above) are the direct inputs to the discounted cash flow valuation in P4. WACC is derived from BMW's beta, the German 10-year Bund as risk-free rate, and a European equity risk premium (~5.5%). See P4's README for the resulting valuation and an important caveat about how far the explicit forecast still sits above FY2025A's actual base.
