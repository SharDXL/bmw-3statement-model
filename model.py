"""
BMW Group 3-Statement Financial Model
======================================
P3 of BMW Equity Research Series

Covers:
  - Income Statement  : FY2022A – FY2025A (actual) + FY2026E–FY2028E (forecast)
  - Balance Sheet     : FY2022A – FY2025A (historical)
  - Cash Flow         : FY2022A – FY2025A (actual) + FY2026E–FY2028E (forecast)

Key design decisions:
  1. Financial Services (BMW Bank + leasing) is included in group figures but flagged.
     Industrial FCF strips out FinServ and is the primary input for P4 DCF.
  2. FY2022 net profit includes ~EUR 6bn one-time gain (Mercedes stake disposal).
     Use EBIT or normalized earnings for trend analysis.
  3. FY2024 EBIT was severely impacted by the Integrated Braking System recall (~EUR 1.5bn).
     The recovery trajectory is the core of the investment thesis.
  4. Forecast assumptions are Neue Klasse base case. Upside / downside scenarios
     will be modelled in P4 (DCF sensitivity tables).

Data source: BMW Annual Reports FY2022–FY2025; FY2025 figures are estimated.
"""

import pandas as pd
import numpy as np
from pathlib import Path

# ─── Configuration ────────────────────────────────────────────────────────────
DATA_DIR   = Path("data")
BASE_YEAR  = 2025
HIST_YEARS = [2022, 2023, 2024, 2025]
FCST_YEARS = [2026, 2027, 2028]
ALL_YEARS  = HIST_YEARS + FCST_YEARS

DATA_AS_OF = "BMW Annual Reports FY2022–FY2024 (Actual) | FY2025 (Estimated) | FY2026–2028E (Analyst Forecast)"
SCENARIO   = "Neue Klasse Base Case"


# ─── Data Loaders ─────────────────────────────────────────────────────────────

def load_income_statement() -> pd.DataFrame:
    """Load historical income statement (FY2022–FY2025)."""
    df = pd.read_csv(DATA_DIR / "bmw_income_statement.csv", index_col="Year")
    return df


def load_balance_sheet() -> pd.DataFrame:
    """Load historical balance sheet (FY2022–FY2025)."""
    df = pd.read_csv(DATA_DIR / "bmw_balance_sheet.csv", index_col="Year")
    return df


def load_cashflow() -> pd.DataFrame:
    """Load historical cash flow statement (FY2022–FY2025)."""
    df = pd.read_csv(DATA_DIR / "bmw_cashflow.csv", index_col="Year")
    return df


def load_assumptions() -> pd.DataFrame:
    """Load forecast assumptions (FY2026E–FY2028E)."""
    df = pd.read_csv(DATA_DIR / "bmw_assumptions.csv", index_col="Year")
    return df


# ─── Forecast: Income Statement ───────────────────────────────────────────────

def build_forecast_is(hist_is: pd.DataFrame, assumptions: pd.DataFrame) -> pd.DataFrame:
    """
    Project income statement for FY2026E–FY2028E.

    Logic:
      Revenue  = prior year × (1 + growth%)
      COGS     = Revenue × (1 - Gross Margin%)
      EBIT     = Revenue × EBIT Margin%
      D&A      = assumption (grows with asset base)
      EBITDA   = EBIT + D&A
      EBT      = EBIT + Financial Result (net interest income on BMW Bank spread)
      Tax      = EBT × effective tax rate
      Net Profit (attributable) = EBT − Tax − est. minority (approx flat)
      EPS      = Net Profit / Shares Outstanding
    """
    rows = {}
    prev_rev = hist_is.loc[BASE_YEAR, "Revenue_Bn"]

    for yr in FCST_YEARS:
        a = assumptions.loc[yr]

        rev   = prev_rev * (1 + a["Revenue_Growth_Pct"] / 100)
        cogs  = rev * (1 - a["Gross_Margin_Pct"] / 100)
        gp    = rev - cogs
        gm    = a["Gross_Margin_Pct"]
        ebit  = rev * a["EBIT_Margin_Pct"] / 100
        dda   = a["DDA_Bn"]
        ebitda = ebit + dda
        ebitda_m = ebitda / rev * 100

        fin_result = a["Financial_Result_Bn"]
        ebt   = ebit + fin_result
        tax   = ebt * a["Tax_Rate_Pct"] / 100

        # NCI roughly stable at ~EUR 0.9bn
        nci   = 0.9
        net_profit = ebt - tax - nci

        shares = a["Shares_Outstanding_M"]
        eps   = (net_profit * 1_000) / shares   # bn→M EUR, divide by M shares = EUR
        dps   = a["DPS"]

        # Distribution and R&D: scale with revenue vs 2025
        scale = rev / prev_rev
        dist  = round(hist_is.loc[BASE_YEAR, "Distribution_Costs_Bn"] * scale, 2)
        rnd   = round(hist_is.loc[BASE_YEAR, "RD_Costs_Bn"] * scale, 2)

        rows[yr] = {
            "Revenue_Bn"             : round(rev,      2),
            "Cost_of_Sales_Bn"       : round(cogs,     2),
            "Gross_Profit_Bn"        : round(gp,       2),
            "Gross_Margin_Pct"       : round(gm,       1),
            "Distribution_Costs_Bn"  : dist,
            "RD_Costs_Bn"            : rnd,
            "EBIT_Bn"                : round(ebit,     2),
            "EBIT_Margin_Pct"        : round(a["EBIT_Margin_Pct"], 1),
            "DDA_Bn"                 : round(dda,      2),
            "EBITDA_Bn"              : round(ebitda,   2),
            "EBITDA_Margin_Pct"      : round(ebitda_m, 1),
            "Financial_Result_Bn"    : round(fin_result,2),
            "EBT_Bn"                 : round(ebt,      2),
            "Income_Tax_Bn"          : round(tax,      2),
            "Effective_Tax_Rate_Pct" : a["Tax_Rate_Pct"],
            "Net_Profit_Attributable_Bn": round(net_profit, 2),
            "EPS_Basic"              : round(eps,      2),
            "DPS"                    : round(dps,      2),
            "Shares_Outstanding_M"   : shares,
            "Notes"                  : f"Forecast — {SCENARIO}",
        }
        prev_rev = rev

    return pd.DataFrame(rows).T.astype({
        "Revenue_Bn": float, "EBIT_Bn": float, "Net_Profit_Attributable_Bn": float,
        "EPS_Basic": float, "DPS": float,
    })


# ─── Forecast: Cash Flow ──────────────────────────────────────────────────────

def build_forecast_cf(
    forecast_is: pd.DataFrame,
    hist_cf: pd.DataFrame,
    assumptions: pd.DataFrame,
) -> pd.DataFrame:
    """
    Project cash flow statement for FY2026E–FY2028E.

    Industrial FCF is the critical output — it strips out BMW Financial Services
    (the banking book cash flows) and reflects the cash generation of the
    automotive + motorcycles business only. This is what gets discounted in P4.

    Working capital change is modelled as a % of revenue change (WC_Change_Pct_Rev
    assumption). A positive WC_Change means cash outflow (WC build).
    """
    rows = {}
    prev_rev = None

    for yr in FCST_YEARS:
        a  = assumptions.loc[yr]
        fs = forecast_is.loc[yr]

        net_income = fs["Net_Profit_Attributable_Bn"]
        dda        = fs["DDA_Bn"]

        # Working capital: revenue change × WC intensity
        rev = fs["Revenue_Bn"]
        if prev_rev is None:
            prev_rev = forecast_is.loc[yr - 1, "Revenue_Bn"] if (yr - 1) in forecast_is.index \
                       else 139.8  # FY2025 base
        wc_change = -(a["WC_Change_Pct_Rev"] / 100) * (rev - prev_rev)

        # Other operating items (provisions, equity income — assume flat)
        other_op = 1.5

        op_cf    = net_income + dda + wc_change + other_op

        capex    = a["Capex_Bn"]
        other_inv = -2.0   # bolt-on investments, roughly flat

        inv_cf   = -capex + other_inv

        # Industrial FCF = Operating CF - Capex (excludes FinServ funding flows)
        # Note: This is an approximation. BMW reports Industrial FCF directly
        # by stripping out Financial Services loan disbursements/repayments.
        industrial_fcf = op_cf - capex

        fcf_conv = industrial_fcf / net_income * 100 if net_income > 0 else 0.0

        shares      = a["Shares_Outstanding_M"]
        dividends   = a["DPS"] * shares / 1_000  # M shares × EUR/share → bn EUR

        # Net debt change: assume BMW maintains roughly flat industrial net cash,
        # issuing FinServ bonds to fund growing loan book
        net_debt_chg = -1.0   # slight deleveraging on industrial basis

        fin_cf = -dividends + net_debt_chg

        net_cash_chg = op_cf + inv_cf + fin_cf

        rows[yr] = {
            "Net_Income_Bn"      : round(net_income,     2),
            "DDA_Bn"             : round(dda,            2),
            "WC_Change_Bn"       : round(wc_change,      2),
            "Other_Operating_Bn" : round(other_op,       2),
            "Operating_CF_Bn"    : round(op_cf,          2),
            "Capex_Bn"           : round(capex,          2),
            "Other_Investing_Bn" : round(other_inv,      2),
            "Investing_CF_Bn"    : round(inv_cf,         2),
            "Industrial_FCF_Bn"  : round(industrial_fcf, 2),
            "FCF_Conversion_Pct" : round(fcf_conv,       1),
            "Dividends_Paid_Bn"  : round(-dividends,     2),
            "Net_Debt_Change_Bn" : round(net_debt_chg,   2),
            "Other_Financing_Bn" : 0.1,
            "Financing_CF_Bn"    : round(fin_cf,         2),
            "Net_Cash_Change_Bn" : round(net_cash_chg,   2),
            "Source"             : f"Forecast — {SCENARIO}",
        }
        prev_rev = rev

    return pd.DataFrame(rows).T


# ─── Key Metrics ──────────────────────────────────────────────────────────────

def compute_key_metrics(full_is: pd.DataFrame, full_cf: pd.DataFrame) -> pd.DataFrame:
    """
    Compute the metrics an equity analyst would use to value BMW:

      EBITDA          → used for EV/EBITDA comp (P4 trading comps cross-check)
      Industrial FCF  → primary P4 DCF input
      EPS             → P/E valuation cross-check
      FCF Conversion  → quality check (is BMW converting earnings to cash?)
      DPS / Payout    → shareholder return story
      EBIT Margin     → the Neue Klasse thesis in numbers
    """
    metrics = pd.DataFrame(index=ALL_YEARS)

    for yr in ALL_YEARS:
        if yr in full_is.index:
            row = full_is.loc[yr]
            metrics.loc[yr, "Revenue_Bn"]        = row["Revenue_Bn"]
            metrics.loc[yr, "EBIT_Bn"]           = row["EBIT_Bn"]
            metrics.loc[yr, "EBIT_Margin_Pct"]   = row["EBIT_Margin_Pct"]
            metrics.loc[yr, "EBITDA_Bn"]         = row["EBITDA_Bn"]
            metrics.loc[yr, "EBITDA_Margin_Pct"] = row["EBITDA_Margin_Pct"]
            metrics.loc[yr, "Net_Profit_Bn"]     = row["Net_Profit_Attributable_Bn"]
            metrics.loc[yr, "EPS_Basic"]         = row["EPS_Basic"]
            metrics.loc[yr, "DPS"]               = row["DPS"]

        if yr in full_cf.index:
            cf_row = full_cf.loc[yr]
            metrics.loc[yr, "Industrial_FCF_Bn"]  = cf_row["Industrial_FCF_Bn"]
            metrics.loc[yr, "FCF_Conversion_Pct"] = cf_row["FCF_Conversion_Pct"]
            metrics.loc[yr, "Capex_Bn"]           = cf_row["Capex_Bn"]

    return metrics


# ─── Master Builder ───────────────────────────────────────────────────────────

def build_full_model() -> dict:
    """
    Assemble the complete 3-statement model.

    Returns a dict:
      {
        "income_statement" : full IS (hist + forecast),
        "balance_sheet"    : hist BS (FY2022–2025),
        "cash_flow"        : full CF (hist + forecast),
        "assumptions"      : forecast assumption table,
        "key_metrics"      : summary metrics across all years,
      }
    """
    hist_is   = load_income_statement()
    hist_bs   = load_balance_sheet()
    hist_cf   = load_cashflow()
    assumptions = load_assumptions()

    fcst_is = build_forecast_is(hist_is, assumptions)
    fcst_cf = build_forecast_cf(fcst_is, hist_cf, assumptions)

    full_is = pd.concat([hist_is, fcst_is])
    full_cf = pd.concat([hist_cf, fcst_cf])
    metrics = compute_key_metrics(full_is, full_cf)

    return {
        "income_statement" : full_is,
        "balance_sheet"    : hist_bs,
        "cash_flow"        : full_cf,
        "assumptions"      : assumptions,
        "key_metrics"      : metrics,
    }


# ─── Terminal Summary ─────────────────────────────────────────────────────────

def print_model_summary(model: dict) -> None:
    """Formatted terminal output — readable without opening charts."""
    is_  = model["income_statement"]
    cf_  = model["cash_flow"]
    km   = model["key_metrics"]

    SEP = "=" * 72

    print(f"\n{SEP}")
    print(f"  BMW GROUP — 3-STATEMENT FINANCIAL MODEL")
    print(f"  Data    : {DATA_AS_OF}")
    print(f"  Scenario: {SCENARIO}")
    print(SEP)

    # ── Income Statement ──────────────────────────────────────────────────────
    print("\n  INCOME STATEMENT  (EUR bn unless stated)\n")
    print(f"  {'Year':<8} {'Revenue':>9} {'Gross%':>8} {'EBIT':>8} {'EBIT%':>7} "
          f"{'EBITDA':>9} {'EBITDA%':>9} {'Net Profit':>11} {'EPS(€)':>8}")
    print(f"  {'-'*8} {'-'*9} {'-'*8} {'-'*8} {'-'*7} {'-'*9} {'-'*9} {'-'*11} {'-'*8}")

    for yr in ALL_YEARS:
        row  = is_.loc[yr]
        tag  = "E" if yr > BASE_YEAR else "A"
        yr22_note = " *" if yr == 2022 else "  "
        print(
            f"  FY{yr}{tag}{yr22_note}"
            f"  {row['Revenue_Bn']:>9.1f}"
            f"  {row['Gross_Margin_Pct']:>7.1f}%"
            f"  {row['EBIT_Bn']:>7.1f}"
            f"  {row['EBIT_Margin_Pct']:>6.1f}%"
            f"  {row['EBITDA_Bn']:>8.1f}"
            f"  {row['EBITDA_Margin_Pct']:>8.1f}%"
            f"  {row['Net_Profit_Attributable_Bn']:>10.1f}"
            f"  {row['EPS_Basic']:>7.2f}"
        )
    print("  * FY2022 net profit includes ~EUR 6bn one-time Mercedes stake disposal gain")

    # ── Cash Flow ─────────────────────────────────────────────────────────────
    print(f"\n  CASH FLOW — INDUSTRIAL FCF  (EUR bn)\n")
    print(f"  {'Year':<8} {'Op CF':>8} {'Capex':>8} {'Ind. FCF':>10} {'FCF Conv%':>11} {'DPS(€)':>8}")
    print(f"  {'-'*8} {'-'*8} {'-'*8} {'-'*10} {'-'*11} {'-'*8}")

    for yr in ALL_YEARS:
        if yr not in cf_.index:
            continue
        cf_row = cf_.loc[yr]
        is_row = is_.loc[yr]
        tag    = "E" if yr > BASE_YEAR else "A"
        op_cf  = cf_row.get("Operating_CF_Bn", 0.0)
        cap    = cf_row.get("Capex_Bn", 0.0)
        fcf    = cf_row.get("Industrial_FCF_Bn", 0.0)
        conv   = cf_row.get("FCF_Conversion_Pct", 0.0)
        dps    = is_row.get("DPS", 0.0)
        print(
            f"  FY{yr}{tag}  "
            f"  {float(op_cf):>7.1f}"
            f"  {float(cap):>7.1f}"
            f"  {float(fcf):>9.1f}"
            f"  {float(conv):>10.1f}%"
            f"  {float(dps):>7.2f}"
        )

    # ── Thesis Check ──────────────────────────────────────────────────────────
    ebit_2024   = float(is_.loc[2024, "EBIT_Margin_Pct"])
    ebit_2028e  = float(is_.loc[2028, "EBIT_Margin_Pct"])
    eps_2024    = float(is_.loc[2024, "EPS_Basic"])
    eps_2028e   = float(is_.loc[2028, "EPS_Basic"])
    eps_cagr    = ((eps_2028e / eps_2024) ** (1/4) - 1) * 100
    fcf_2025    = float(cf_.loc[2025, "Industrial_FCF_Bn"])
    fcf_2028e   = float(cf_.loc[2028, "Industrial_FCF_Bn"])
    fcf_cagr    = ((fcf_2028e / fcf_2025) ** (1/3) - 1) * 100

    print(f"\n  INVESTMENT THESIS — NEUE KLASSE BASE CASE\n")
    print(f"  EBIT Margin:   {ebit_2024:.1f}% (FY2024A, recall-depressed)"
          f"  →  {ebit_2028e:.1f}% (FY2028E, post-NK ramp)")
    print(f"  Margin delta:  +{ebit_2028e - ebit_2024:.1f}pp over 4 years "
          f"(Neue Klasse platform efficiencies + BEV margin convergence)")
    print(f"  EPS CAGR:      FY2024A → FY2028E  =  {eps_cagr:.1f}%  "
          f"(EUR {eps_2024:.2f} → EUR {eps_2028e:.2f})")
    print(f"  FCF CAGR:      FY2025A → FY2028E  =  {fcf_cagr:.1f}%  "
          f"(EUR {fcf_2025:.1f}bn → EUR {fcf_2028e:.1f}bn)")
    print(f"\n  → These FCF figures are the direct inputs to the P4 DCF model.")
    print(f"  → EPS trajectory underpins the P/E cross-check valuation.")

    print(f"\n{SEP}\n")
