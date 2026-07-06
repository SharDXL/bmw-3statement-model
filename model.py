"""
BMW Group 3-Statement Financial Model
======================================
P3 of BMW Equity Research Series

Data source: BMW Annual Reports FY2022-FY2023 (estimated); FY2024-FY2025 ACTUAL figures
sourced from BMW Group press release "Stable Group earnings thanks to consistent strategy:
BMW Group on track" (press.bmwgroup.com, 12 March 2026), which reports FY2025 with the
FY2024 comparative column. FY2026-2028 forecast assumptions are grounded in BMW's own
FY2026 guidance issued in the same release (Automotive EBIT margin 4-6%, RoCE 6-10%,
Automotive FCF >EUR 4.5bn).

Revision note: FY2025 was previously an estimate. Real FY2025 Automotive EBIT margin
came in at 5.3% (vs 8.5% originally assumed for FY2026E) and real Automotive FCF was
EUR 3.24bn (vs an estimated EUR 11.6bn). FY2026-2028E revised down accordingly.
Also fixed: forecast EBIT previously applied Automotive-segment margin to GROUP revenue
(overstating EBIT); now applies to Automotive revenue only. Also fixed: forecast
Industrial FCF previously built off GROUP net income (includes FinServ profit not part
of Automotive cash generation); now builds unlevered FCF off Automotive EBIT directly.
"""

import pandas as pd
import numpy as np
from pathlib import Path

DATA_DIR   = Path("data")
BASE_YEAR  = 2025
HIST_YEARS = [2022, 2023, 2024, 2025]
FCST_YEARS = [2026, 2027, 2028]
ALL_YEARS  = HIST_YEARS + FCST_YEARS

DATA_AS_OF = "BMW Annual Reports FY2022-FY2023 (Estimated) | FY2024-FY2025 (Actual, BMW press release 12-Mar-2026) | FY2026-2028E (Analyst Forecast, grounded in BMW FY2026 guidance)"
SCENARIO   = "Neue Klasse Base Case (revised, post-FY2025A)"


def load_income_statement() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "bmw_income_statement.csv", index_col="Year")

def load_balance_sheet() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "bmw_balance_sheet.csv", index_col="Year")

def load_cashflow() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "bmw_cashflow.csv", index_col="Year")

def load_assumptions() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "bmw_assumptions.csv", index_col="Year")


def build_forecast_is(hist_is, assumptions):
    """
    Group Revenue      = prior year x (1 + growth%)
    Automotive Revenue = Group Revenue x (Automotive/Group ratio, held at FY2025A level)
    EBIT                = AUTOMOTIVE Revenue x EBIT Margin%  (fixed: was Group revenue)
    """
    rows = {}
    prev_rev = hist_is.loc[BASE_YEAR, "Revenue_Bn"]
    auto_ratio = hist_is.loc[BASE_YEAR, "Automotive_Revenue_Bn"] / hist_is.loc[BASE_YEAR, "Revenue_Bn"]

    for yr in FCST_YEARS:
        a = assumptions.loc[yr]

        rev   = prev_rev * (1 + a["Revenue_Growth_Pct"] / 100)
        auto_rev = rev * auto_ratio
        cogs  = rev * (1 - a["Gross_Margin_Pct"] / 100)
        gp    = rev - cogs
        gm    = a["Gross_Margin_Pct"]
        ebit  = auto_rev * a["EBIT_Margin_Pct"] / 100
        dda   = a["DDA_Bn"]
        ebitda = ebit + dda
        ebitda_m = ebitda / rev * 100

        fin_result = a["Financial_Result_Bn"]
        ebt   = ebit + fin_result
        tax   = ebt * a["Tax_Rate_Pct"] / 100

        nci   = 0.9
        net_profit = ebt - tax - nci

        shares = a["Shares_Outstanding_M"]
        eps   = (net_profit * 1_000) / shares
        dps   = a["DPS"]

        scale = rev / prev_rev
        dist  = round(hist_is.loc[BASE_YEAR, "Distribution_Costs_Bn"] * scale, 2)
        rnd   = round(hist_is.loc[BASE_YEAR, "RD_Costs_Bn"] * scale, 2)

        rows[yr] = {
            "Revenue_Bn"             : round(rev,      2),
            "Automotive_Revenue_Bn"  : round(auto_rev, 2),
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
            "Notes"                  : f"Forecast - {SCENARIO}",
        }
        prev_rev = rev

    return pd.DataFrame(rows).T.astype({
        "Revenue_Bn": float, "EBIT_Bn": float, "Net_Profit_Attributable_Bn": float,
        "EPS_Basic": float, "DPS": float,
    })


def build_forecast_cf(forecast_is, hist_cf, assumptions):
    """
    Unlevered FCF bridge off AUTOMOTIVE EBIT (fixed: was Group net income, which
    wrongly included ~EUR 2.4bn/yr of Financial Services profit):

        Automotive NOPAT = Automotive EBIT x (1 - tax rate)
        Industrial FCF   = NOPAT + D&A - Capex - Change in Working Capital
    """
    rows = {}
    prev_rev = None

    for yr in FCST_YEARS:
        a  = assumptions.loc[yr]
        fs = forecast_is.loc[yr]

        ebit       = fs["EBIT_Bn"]
        tax_rate   = a["Tax_Rate_Pct"] / 100
        nopat      = ebit * (1 - tax_rate)
        dda        = fs["DDA_Bn"]
        net_income = fs["Net_Profit_Attributable_Bn"]

        rev = fs["Revenue_Bn"]
        if prev_rev is None:
            prev_rev = forecast_is.loc[yr - 1, "Revenue_Bn"] if (yr - 1) in forecast_is.index else 133.453
        wc_change = -(a["WC_Change_Pct_Rev"] / 100) * (rev - prev_rev)

        op_cf    = nopat + dda + wc_change

        capex    = a["Capex_Bn"]
        other_inv = -2.0

        inv_cf   = -capex + other_inv

        industrial_fcf = op_cf - capex

        fcf_conv = industrial_fcf / net_income * 100 if net_income > 0 else 0.0

        shares      = a["Shares_Outstanding_M"]
        dividends   = a["DPS"] * shares / 1_000

        net_debt_chg = -1.0

        fin_cf = -dividends + net_debt_chg

        net_cash_chg = op_cf + inv_cf + fin_cf

        rows[yr] = {
            "Net_Income_Bn"      : round(net_income,     2),
            "Automotive_NOPAT_Bn": round(nopat,          2),
            "DDA_Bn"             : round(dda,            2),
            "WC_Change_Bn"       : round(wc_change,      2),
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
            "Source"             : f"Forecast - {SCENARIO}",
        }
        prev_rev = rev

    return pd.DataFrame(rows).T


def compute_key_metrics(full_is, full_cf):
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


def build_full_model():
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


def print_model_summary(model: dict) -> None:
    is_  = model["income_statement"]
    cf_  = model["cash_flow"]

    SEP = "=" * 72
    print(f"\n{SEP}")
    print(f"  BMW GROUP - 3-STATEMENT FINANCIAL MODEL")
    print(f"  Data    : {DATA_AS_OF}")
    print(f"  Scenario: {SCENARIO}")
    print(SEP)

    print("\n  INCOME STATEMENT  (EUR bn unless stated)\n")
    print(f"  {'Year':<8} {'Revenue':>9} {'Gross%':>8} {'EBIT':>8} {'EBIT%':>7} "
          f"{'EBITDA':>9} {'EBITDA%':>9} {'Net Profit':>11} {'EPS(EUR)':>9}")
    print(f"  {'-'*8} {'-'*9} {'-'*8} {'-'*8} {'-'*7} {'-'*9} {'-'*9} {'-'*11} {'-'*9}")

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
            f"  {row['EPS_Basic']:>8.2f}"
        )
    print("  * FY2022 net profit includes ~EUR 6bn one-time Mercedes stake disposal gain")

    print(f"\n  CASH FLOW - INDUSTRIAL FCF  (EUR bn)\n")
    print(f"  {'Year':<8} {'Op CF':>8} {'Capex':>8} {'Ind. FCF':>10} {'FCF Conv%':>11} {'DPS(EUR)':>9}")
    print(f"  {'-'*8} {'-'*8} {'-'*8} {'-'*10} {'-'*11} {'-'*9}")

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
            f"  {float(dps):>8.2f}"
        )

    ebit_2024   = float(is_.loc[2024, "EBIT_Margin_Pct"])
    ebit_2028e  = float(is_.loc[2028, "EBIT_Margin_Pct"])
    eps_2024    = float(is_.loc[2024, "EPS_Basic"])
    eps_2028e   = float(is_.loc[2028, "EPS_Basic"])
    eps_cagr    = ((eps_2028e / eps_2024) ** (1/4) - 1) * 100
    fcf_2025    = float(cf_.loc[2025, "Industrial_FCF_Bn"])
    fcf_2028e   = float(cf_.loc[2028, "Industrial_FCF_Bn"])
    fcf_cagr    = ((fcf_2028e / fcf_2025) ** (1/3) - 1) * 100

    print(f"\n  INVESTMENT THESIS - NEUE KLASSE BASE CASE\n")
    print(f"  EBIT Margin:   {ebit_2024:.1f}% (FY2024A, recall-depressed)  ->  {ebit_2028e:.1f}% (FY2028E, post-NK ramp)")
    print(f"  Margin delta:  +{ebit_2028e - ebit_2024:.1f}pp over 4 years")
    print(f"  EPS CAGR:      FY2024A -> FY2028E  =  {eps_cagr:.1f}%  (EUR {eps_2024:.2f} -> EUR {eps_2028e:.2f})")
    print(f"  FCF CAGR:      FY2025A -> FY2028E  =  {fcf_cagr:.1f}%  (EUR {fcf_2025:.1f}bn -> EUR {fcf_2028e:.1f}bn)")
    print(f"\n  -> These FCF figures are the direct inputs to the P4 DCF model.")
    print(f"\n{SEP}\n")
