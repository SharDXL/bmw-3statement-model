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

## What Comes Next

**BMW DCF Valuation:** The Industrial FCF figures from this model (€11.6bn in FY2025A, growing to €16.5bn in FY2028E) are the direct inputs to a discounted cash flow valuation. WACC is derived from BMW's beta, the ECB deposit rate as risk-free rate, and a European equity risk premium (~5.5%). Output: a price target with upside/downside scenarios tied to Neue Klasse execution and China revenue trajectory.
