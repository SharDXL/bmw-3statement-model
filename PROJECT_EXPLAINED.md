# BMW 3-Statement Model — Project Explained

**Study guide for interviews, portfolio walkthroughs, and technical questions.**

---

## What This Project Is

A linked three-statement financial model for BMW Group: Income Statement → Cash Flow Statement → Balance Sheet, covering FY2022–FY2025 as historical actuals and FY2026E–FY2028E as analyst forecasts. The primary output is **Industrial Free Cash Flow**, which feeds directly into the P4 DCF valuation.

This is not a yfinance script. The data was sourced from BMW's published annual reports and the assumptions are grounded in the Neue Klasse investment thesis.

---

## The Investment Thesis in One Paragraph

BMW's EBIT margin collapsed from 11.0% (FY2023) to 6.0% (FY2024) because of the IBS brake recall — a one-time supplier fault (Continental AG) that cost ~€1.5bn in provisions. The recall is over. BMW is simultaneously launching the Neue Klasse platform (first vehicle: BMW iX3 from Debrecen, Hungary, H2 2026), which is expected to cut BEV manufacturing costs by 25–30% and close the margin gap between electric and combustion vehicles. **The thesis is: trough year was FY2024, and by FY2028E EBIT margins recover to 10.5% as Neue Klasse scales.** EPS CAGR from the trough is ~20.6%. The model quantifies this trajectory so it can be stress-tested in the DCF (P4).

---

## Concepts You Must Know Cold

### 1. Why Three Statements? Why Linked?

A standalone P&L tells you profitability. It doesn't tell you how much cash the business actually generated, or whether the balance sheet is deteriorating. The three statements together answer:

- **IS**: Is the business profitable? At what margin?
- **CF**: Does profit convert to cash? Where is cash going (capex, working capital)?
- **BS**: What does the company own and owe? Is leverage rising or falling?

**Linking** means changes in one statement flow automatically into the others:
- Net Income (IS bottom line) → starts the Cash Flow Statement (indirect method)
- D&A (IS cost) → added back in Operating CF (non-cash charge)
- Capex (Cash Flow investing) → increases PP&E on Balance Sheet
- Net profit → retained earnings → Equity on Balance Sheet

In this model the link is built in Python: the forecast IS feeds the forecast CF, and both inform the BS trend metrics.

### 2. Industrial FCF vs. Group FCF

This is the most important concept in the model and the question you're most likely to get in an interview.

BMW Financial Services — the leasing and banking arm — has a loan book of ~€140bn. These are financial receivables (car loans, lease contracts). They're funded by ~€130bn of financial liabilities. From an industrial perspective, this is a matched book: it's BMW acting as a bank for its customers, and the assets and liabilities roughly net out.

**The problem**: if you use Group Operating CF or Group Net Debt for a DCF, you're mixing industrial and financial business cash flows. Group "net debt" looks enormous because it includes €130bn of financial liabilities. Group operating CF includes FinServ funding flows that are irrelevant to the car-making business's intrinsic value.

**The solution**:
```
Industrial FCF = Industrial Operating Cash Flow − Automotive Capex
```

This strips out Financial Services and gives you the cash generation of the actual automobile business. This is what goes into the P4 DCF — not Group FCF.

**Practical check**: BMW Industrial FCF was ~€11.6bn in FY2025A. If you used Group figures naively, the numbers would look very different and the valuation would be wrong.

### 3. FCF Conversion Ratio

```
FCF Conversion = Industrial FCF / Net Income (attributable)
```

FY2022A: 108% | FY2023A: 127% | FY2024A: 157% | FY2025A: 157%

FCF conversion >100% means the business is generating more cash than its reported net profit — the opposite of a cash-burning company. This happens because D&A (a non-cash charge) runs higher than maintenance capex (real cash cost). For BMW, D&A is ~€9bn annually while growth capex is declining post-Neue Klasse buildout.

**Interview framing**: "BMW is a high-quality cash converter — reported earnings understate actual cash generation. FCF conversion of 150%+ means the DCF should trade at a premium to P/E multiples." 

### 4. FY2022 Normalization

FY2022 reported net profit: €18.6bn.

Includes: ~€6bn one-time gain from disposal of a stake in Mercedes-Benz AG.

Reported EPS was €28.50 but the normalized figure is closer to ~€19.50. For trend analysis and EPS CAGR calculations, always note this distortion. The model flags it with `*` in every table.

EBIT (€18.6bn, 13.1% margin) was genuinely strong — BMW benefited from supply constraints in FY2022 that gave pricing power across its premium lineup. The EBIT figure is real; the net profit figure needs the footnote.

### 5. EBITDA Waterfall (Chart 2)

The waterfall chart shows how EBITDA moves from the FY2024 trough (€17.4bn) to the FY2028E forecast (€26.8bn), decomposed into:

- Revenue growth contribution
- Gross margin improvement
- Operating leverage (distribution/R&D costs growing slower than revenue)
- D&A step-up (Neue Klasse assets hitting the books)

Why EBITDA? It's the standard starting point for enterprise value multiples (EV/EBITDA) and the bridge to unlevered FCF in a DCF. Showing the EBITDA waterfall is how you explain margin recovery to an investor or a recruiter.

### 6. Neue Klasse Assumptions (Why These Numbers?)

| Metric | FY2026E | FY2027E | FY2028E |
|--------|---------|---------|---------|
| Revenue Growth | +1.6% | +4.2% | +4.7% |
| EBIT Margin | 8.5% | 9.5% | 10.5% |
| Capex | €7.5bn | €7.0bn | €6.0bn |
| D&A | €9.5bn | €10.0bn | €10.5bn |

**Revenue growth is conservative** because China (currently ~19% of automotive revenue) is assumed to be flat — it's the key downside risk given local EV competition from BYD, NIO, Li Auto. North America and Europe provide modest recovery.

**EBIT margin recovery** is driven by Neue Klasse: BMW's internal target is BEV manufacturing cost parity with combustion by 2028. The platform reduces complexity (fewer parts per vehicle) and enables software-defined vehicle revenue. 10.5% is in line with BMW's own medium-term target.

**Capex peaks in FY2026** (Debrecen plant ramp, Neue Klasse tooling) then declines. This is the "peak investment, improving FCF" story that is typical for automotive platform cycles.

---

## Code Walkthrough

### `model.py` — The Engine

**`load_income_statement()`**: Reads `bmw_income_statement.csv`. Historical data from BMW Annual Reports. FY2025 is estimated — noted in the data vintage check.

**`build_forecast_is(hist_is, assumptions)`**: Projects FY2026–FY2028:
```python
revenue = prior_revenue * (1 + growth_rate)
ebit = revenue * ebit_margin
ebitda = ebit + da
net_income = (ebt - tax) - nci  # NCI = minority interests (~€0.9bn stable)
eps = (net_income * 1000) / shares_outstanding
```
The model doesn't build a full P&L line by line — it drives from the two critical margin assumptions (EBIT% and Gross%) plus a tax rate, which is standard for a top-down analyst forecast.

**`build_forecast_cf(forecast_is, hist_cf, assumptions)`**:
```python
operating_cf = net_income + da - wc_change
industrial_fcf = operating_cf - capex
fcf_conversion = industrial_fcf / net_income
```
Working capital change is modeled as a percentage of revenue (assumption: 0.3% in FY2026, declining to 0.1% by FY2028 as growth slows).

**`compute_key_metrics()`**: Joins IS and CF on year index to produce a single summary DataFrame — the thing that gets displayed in the terminal and passed to the chart functions.

**`build_full_model()`**: Orchestrates all of the above, returns a `dict` with keys: `income_statement`, `balance_sheet`, `cash_flow`, `assumptions`, `key_metrics`.

### `charts.py` — The Visuals

Four Plotly charts, all saved as interactive HTML:

**Chart 1 — Revenue & EBIT Margin** (`01_revenue_ebit_margin.html`):
Dual-axis chart. Bars for revenue (€bn), line for EBIT margin (%). Uses `make_subplots(secondary_y=True)`. Forecast bars have a blue border to visually separate actuals from estimates. The visual tells the entire story: revenue dip → recovery, margin collapse → expansion.

**Chart 2 — EBITDA Waterfall** (`02_ebitda_waterfall.html`):
Shows EBITDA level for each year as a waterfall. Grey bars = historical, blue bars = forecast. Used to communicate the margin expansion thesis. EBITDA goes from €17.4bn (FY2024 trough) to €26.8bn (FY2028E).

**Chart 3 — Industrial FCF & Conversion** (`03_industrial_fcf.html`):
Dual-axis: bars for Industrial FCF (€bn), line for FCF conversion (%). Shows the cash quality story alongside absolute cash generation. These are the direct DCF inputs for P4.

**Chart 4 — EPS & DPS** (`04_eps_dps.html`):
Grouped bars for EPS and DPS. Shows the shareholder return trajectory. Note the FY2022 normalization annotation — always flag one-time items on a chart.

**Technical note on `go.Bar` vs `go.Scatter`**: The `dash` property for line style is only valid on `go.Scatter` marker lines, not `go.Bar`. Bar borders use `marker=dict(line=dict(color=..., width=...))` without a `dash` parameter.

### `analysis.py` — The Runner

Calls everything in sequence:
1. `check_data_vintage()` — prints a reminder that FY2025 is estimated
2. `build_full_model()` — builds all three statements
3. `print_model_summary()` — terminal output with IS table, CF table, thesis check
4. `run_all_charts()` — generates all 4 HTML charts

---

## Interview Scripts

### "Walk me through this project."

"I built a three-statement financial model for BMW Group covering FY2022 through FY2028, with FY2022–FY2025 as actuals and FY2026–2028 as analyst forecasts. The core thesis is margin recovery: BMW's EBIT margin hit a trough of 6.0% in FY2024 because of the IBS brake recall — a one-time event — and the model projects recovery to 10.5% by FY2028 as the Neue Klasse platform scales. The key output is Industrial Free Cash Flow, which strips out BMW Financial Services to isolate the automotive business cash generation. That FCF flows directly into a DCF valuation in my next project. I built it in Python with Plotly visualizations."

### "What's the difference between FCF and EBITDA?"

"EBITDA is an operating profitability metric — it adds D&A back to EBIT to approximate cash operating profit, but it ignores capex, working capital changes, and taxes. FCF is what's actually left after the business has paid for its capital expenditures and funded working capital. For BMW specifically, I use Industrial FCF — Operating CF minus Automotive Capex — rather than Group FCF, because BMW Financial Services creates ~€140bn of matched balance sheet items that would distort any Group-level FCF calculation."

### "Why did BMW's margins collapse in FY2024?"

"The IBS integrated braking system recall. BMW had to provision approximately €1.5bn in EBIT charges in H2 2024 to cover recall costs for around 1.5 million vehicles. The fault was with the supplier — Continental AG — not BMW's design. EBIT margin went from 11.0% in FY2023 to 6.0% in FY2024. The key investment question is whether this is a structural shift or a non-recurring event. My model treats it as non-recurring: FY2024 is the trough and FY2026 onwards shows normalized margins recovering toward the company's own medium-term target of 8–10%."

### "What's Neue Klasse and why does it matter for the model?"

"Neue Klasse is BMW's next-generation EV platform — essentially the same bet Mercedes made with MMA and Volkswagen made with MEB, but with BMW's specific execution. The first vehicle is the iX3, launching from the Debrecen plant in Hungary in H2 2026. The financial significance is two-fold: first, it's expected to reduce BEV manufacturing costs by 25–30% versus current generation, which closes the margin gap between electric and combustion vehicles. Second, it enables software-defined vehicle features and over-the-air revenue. In my model, the EBIT margin expansion from 7.5% in FY2025 to 10.5% in FY2028 is directly tied to Neue Klasse scaling. If the launch slips or volumes disappoint, the FY2028E is too optimistic — that's the key model risk."

### "How did you get the data?"

"Historical figures — FY2022, FY2023, FY2024 — come directly from BMW's published annual reports, specifically from the consolidated income statement, cash flow statement, and balance sheet. FY2025 is estimated based on BMW's preliminary results and analyst consensus at the time of building. Forecast assumptions for FY2026–2028 are my own analyst assumptions, grounded in BMW's medium-term guidance, Neue Klasse capex disclosure, and consensus margin recovery expectations. Everything is documented in the `data/` folder CSV files with notes columns."

---

## What This Connects To

**P4 — BMW DCF**: The Industrial FCF figures (€11.1bn FY2026E, €13.5bn FY2027E, €16.5bn FY2028E) are the direct inputs to the discounted cash flow. WACC will be derived from BMW's beta (~1.05), ECB deposit rate as the risk-free rate (~2.5–3.0%), and a European equity risk premium (~5.5%). The DCF produces a price target and margin of safety.

**P5 — Equity Research Report**: The 3-statement model provides the financial tables, the waterfall charts, and the earnings trajectory that forms the core of the research report's financial analysis section.

---

## Numbers to Know by Heart

| Metric | Value |
|--------|-------|
| FY2024A EBIT margin (trough) | 6.0% |
| FY2028E EBIT margin (forecast) | 10.5% |
| Margin recovery | +4.5pp |
| EPS CAGR (FY2024A → FY2028E) | 20.6% |
| Industrial FCF FY2025A | €11.6bn |
| Industrial FCF FY2028E | €16.5bn |
| FCF CAGR (FY2025A → FY2028E) | 12.5% |
| FCF Conversion (FY2024A) | ~157% |
| BMW FinServ receivables | ~€140bn |
| IBS recall EBIT charge (FY2024) | ~€1.5bn |
| Neue Klasse cost reduction (BEV) | ~25–30% |
