"""
BMW 3-Statement Model — Runner
================================
Builds the full model, prints the terminal summary, and generates all charts.

Usage:
  python analysis.py

Output:
  Terminal: Full model summary with IS, CF, and thesis validation
  Files:    output_charts/ directory with 4 interactive HTML charts
"""

import sys
from pathlib import Path

# Allow running from parent directory
sys.path.insert(0, str(Path(__file__).parent))

from model import build_full_model, print_model_summary, DATA_AS_OF, SCENARIO
from charts import run_all_charts


def check_data_vintage():
    """Remind analyst to verify estimated FY2025 figures."""
    print("\n" + "─" * 72)
    print("  DATA VINTAGE CHECK")
    print("─" * 72)
    print(f"  Source  : {DATA_AS_OF}")
    print(f"  Scenario: {SCENARIO}")
    print()
    print("  FY2022–2024 : Verified actuals from published BMW Annual Reports")
    print("  FY2025      : ESTIMATED — verify against BMW AR2025 (publish ~March 2026)")
    print("  FY2026–2028 : Analyst forecast — Neue Klasse Base Case assumptions")
    print()
    print("  Key risk to assumptions:")
    print("   - China revenue (currently ~19% of Automotive) — further erosion = downside")
    print("   - Neue Klasse launch timing — delay pushes margin recovery into FY2028-2029")
    print("   - BEV subsidy environment in EU/US — incentive cuts = volume headwind")
    print("   - ECB rate environment affects BMW Financial Services funding costs")
    print("─" * 72)


def main():
    print("\n  Building BMW 3-Statement Model...")

    # ── Data vintage reminder ─────────────────────────────────────────────────
    check_data_vintage()

    # ── Build full model ──────────────────────────────────────────────────────
    model = build_full_model()

    # ── Print terminal summary ────────────────────────────────────────────────
    print_model_summary(model)

    # ── Key metrics preview ───────────────────────────────────────────────────
    km = model["key_metrics"]
    print("  KEY METRICS TABLE\n")
    display_cols = [
        "Revenue_Bn", "EBIT_Margin_Pct", "EBITDA_Margin_Pct",
        "Net_Profit_Bn", "EPS_Basic", "Industrial_FCF_Bn",
    ]
    km_display = km[display_cols].copy()
    km_display.columns = [
        "Revenue(€bn)", "EBIT%", "EBITDA%",
        "Net Profit(€bn)", "EPS(€)", "Ind. FCF(€bn)",
    ]
    km_display.index = [
        ("FY" + str(int(y)) + ("E" if int(y) > 2025 else "A"))
        for y in km_display.index
    ]
    print(km_display.round(2).to_string())

    # ── Generate charts ───────────────────────────────────────────────────────
    print("\n\n  Generating charts...")
    run_all_charts(model, output_dir="output_charts")

    print("  Done. Open output_charts/ to view all visualisations.")
    print("\n  Next step: P4 — BMW DCF valuation")
    print("  The Industrial FCF figures above are your primary DCF inputs.")
    print("  WACC will be derived from: BMW beta, ECB deposit rate (risk-free),")
    print("  equity risk premium (European market ~5.5%), BMW credit spread.\n")


if __name__ == "__main__":
    main()
