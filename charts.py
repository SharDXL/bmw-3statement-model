"""
BMW 3-Statement Model — Visualisations
========================================
Four charts that tell the financial story:

  Chart 1: Revenue & EBIT Margin     — the recovery trajectory
  Chart 2: EBITDA Waterfall          — margin expansion decomposed
  Chart 3: Industrial FCF            — cash generation and conversion quality
  Chart 4: EPS & DPS                 — shareholder return story

Visual convention (matches P1 / P2):
  - Historical bars:  solid BMW blue (#1C69D4)
  - Forecast bars:    lighter blue (#A8C8F0) with dashed border
  - EBIT margin line: BMW black (#000000)
  - Forecast line:    dashed (#666666)
  - Accent / recall:  BMW red (#E63946)
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd

from model import build_full_model, ALL_YEARS, BASE_YEAR, FCST_YEARS, HIST_YEARS

# ── Colour palette ────────────────────────────────────────────────────────────
BMW_BLUE     = "#1C69D4"
BMW_BLUE_LT  = "#A8C8F0"
BMW_BLACK    = "#1A1A1A"
BMW_GREY     = "#888888"
BMW_RED      = "#E63946"
BMW_GREEN    = "#2ECC71"
FCST_BORDER_COLOR = "#1C69D4"
FCST_BORDER_WIDTH = 1.5

HIST_MASK = [yr for yr in ALL_YEARS if yr <= BASE_YEAR]
FCST_MASK = [yr for yr in ALL_YEARS if yr > BASE_YEAR]

CHART_FONT   = dict(family="Arial, sans-serif", size=12, color=BMW_BLACK)
CHART_BG     = "white"
PAPER_BG     = "white"


def _layout_defaults(title: str, height: int = 520) -> dict:
    return dict(
        title=dict(text=title, font=dict(size=15, color=BMW_BLACK), x=0.01),
        font=CHART_FONT,
        plot_bgcolor=CHART_BG,
        paper_bgcolor=PAPER_BG,
        height=height,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=60, r=40, t=80, b=60),
        xaxis=dict(showgrid=False, tickfont=dict(size=11)),
        yaxis=dict(gridcolor="#E8E8E8", tickfont=dict(size=11)),
    )


def label_yr(yr: int) -> str:
    return f"FY{yr}E" if yr > BASE_YEAR else f"FY{yr}"


# ─── Chart 1: Revenue Bars + EBIT Margin Line ─────────────────────────────────
def plot_revenue_and_margin(model: dict) -> go.Figure:
    """
    Combo chart: grouped revenue bars (split historical vs forecast)
    with EBIT margin % overlay on secondary axis.

    Story: Revenue dipped in 2024 (recall) and recovers to FY2023 record
    levels by FY2028E, while EBIT margin expands through the Neue Klasse cycle.
    """
    is_  = model["income_statement"]
    labels = [label_yr(y) for y in ALL_YEARS]
    revs   = [float(is_.loc[y, "Revenue_Bn"]) for y in ALL_YEARS]
    margins = [float(is_.loc[y, "EBIT_Margin_Pct"]) for y in ALL_YEARS]

    hist_revs  = [r if y <= BASE_YEAR else None for y, r in zip(ALL_YEARS, revs)]
    fcst_revs  = [r if y > BASE_YEAR  else None for y, r in zip(ALL_YEARS, revs)]
    hist_m     = [m if y <= BASE_YEAR else None for y, m in zip(ALL_YEARS, margins)]
    fcst_m     = [m if y > BASE_YEAR  else None for y, m in zip(ALL_YEARS, margins)]

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(go.Bar(
        x=labels, y=hist_revs, name="Revenue (Actual)",
        marker_color=BMW_BLUE, opacity=0.9,
    ), secondary_y=False)

    fig.add_trace(go.Bar(
        x=labels, y=fcst_revs, name="Revenue (Forecast)",
        marker_color=BMW_BLUE_LT, opacity=0.85,
        marker_line=dict(color=FCST_BORDER_COLOR, width=FCST_BORDER_WIDTH),
    ), secondary_y=False)

    fig.add_trace(go.Scatter(
        x=labels, y=hist_m, name="EBIT Margin % (Actual)",
        mode="lines+markers", line=dict(color=BMW_BLACK, width=2.5),
        marker=dict(size=7),
    ), secondary_y=True)

    fig.add_trace(go.Scatter(
        x=labels, y=fcst_m, name="EBIT Margin % (Forecast)",
        mode="lines+markers", line=dict(color=BMW_BLACK, width=2, dash="dash"),
        marker=dict(size=7, symbol="circle-open"),
    ), secondary_y=True)

    # Annotate the recall trough
    fig.add_annotation(
        x="FY2024", y=float(is_.loc[2024, "Revenue_Bn"]),
        text="IBS Recall<br>Impact",
        showarrow=True, arrowhead=2, arrowcolor=BMW_RED,
        font=dict(color=BMW_RED, size=10), ay=-40,
    )
    # Annotate Neue Klasse launch
    fig.add_annotation(
        x="FY2026E", y=float(is_.loc[2026, "Revenue_Bn"]) + 5,
        text="Neue Klasse<br>Launch",
        showarrow=True, arrowhead=2, arrowcolor=BMW_BLUE,
        font=dict(color=BMW_BLUE, size=10), ay=-40,
    )

    layout = _layout_defaults("BMW Group: Revenue & EBIT Margin  |  FY2022A – FY2028E")
    layout.update(barmode="group", yaxis_title="Revenue (EUR bn)",
                  yaxis2=dict(title="EBIT Margin %", overlaying="y", side="right",
                              gridcolor="rgba(0,0,0,0)", range=[4, 16],
                              ticksuffix="%"))
    fig.update_layout(**layout)
    return fig


# ─── Chart 2: EBITDA Waterfall — FY2024A vs FY2028E ──────────────────────────
def plot_ebitda_waterfall(model: dict) -> go.Figure:
    """
    Waterfall decomposing the EBITDA improvement from FY2024A to FY2028E.

    Bridges:
      FY2024 EBITDA → Revenue Growth → Gross Margin Expansion → SG&A/Other → D&A Growth → FY2028E EBITDA

    This is the chart that makes the bull case tangible for an interviewer.
    You can point to each bar and say: "X of this is volume recovery,
    Y is Neue Klasse cost reduction, Z is additional D&A from capex."
    """
    is_ = model["income_statement"]

    ebitda_24 = float(is_.loc[2024, "EBITDA_Bn"])
    ebitda_28 = float(is_.loc[2028, "EBITDA_Bn"])

    rev_24     = float(is_.loc[2024, "Revenue_Bn"])
    rev_28     = float(is_.loc[2028, "Revenue_Bn"])
    gm_24      = float(is_.loc[2024, "Gross_Margin_Pct"]) / 100
    gm_28      = float(is_.loc[2028, "Gross_Margin_Pct"]) / 100
    dda_24     = float(is_.loc[2024, "DDA_Bn"])
    dda_28     = float(is_.loc[2028, "DDA_Bn"])

    # Decompose the EBITDA bridge
    rev_contrib   = (rev_28 - rev_24) * gm_24             # volume at constant margin
    margin_contrib = rev_28 * (gm_28 - gm_24)             # margin improvement on FY28 revenue
    opex_change   = -(
        float(is_.loc[2028, "Distribution_Costs_Bn"]) +
        float(is_.loc[2028, "RD_Costs_Bn"]) -
        float(is_.loc[2024, "Distribution_Costs_Bn"]) -
        float(is_.loc[2024, "RD_Costs_Bn"])
    )
    dda_change    = dda_28 - dda_24

    categories = [
        f"FY2024A<br>EBITDA",
        "Revenue<br>Growth",
        "Gross Margin<br>Expansion",
        "Opex<br>Efficiency",
        "D&A Increase<br>(Capex)",
        f"FY2028E<br>EBITDA",
    ]
    values = [ebitda_24, rev_contrib, margin_contrib, opex_change, dda_change, ebitda_28]
    measure = ["absolute", "relative", "relative", "relative", "relative", "total"]
    colours = [
        BMW_BLUE,
        BMW_GREEN if rev_contrib > 0 else BMW_RED,
        BMW_GREEN if margin_contrib > 0 else BMW_RED,
        BMW_GREEN if opex_change > 0 else BMW_RED,
        BMW_RED if dda_change > 0 else BMW_GREEN,  # more D&A = cash cost but non-cash
        BMW_BLUE,
    ]

    fig = go.Figure(go.Waterfall(
        x=categories, y=values, measure=measure,
        connector=dict(line=dict(color=BMW_GREY, width=0.8, dash="dot")),
        increasing=dict(marker_color=BMW_GREEN),
        decreasing=dict(marker_color=BMW_RED),
        totals=dict(marker_color=BMW_BLUE),
        text=[f"€{v:.1f}bn" for v in values],
        textposition="outside",
        textfont=dict(size=11),
    ))

    layout = _layout_defaults(
        f"EBITDA Bridge: FY2024A (€{ebitda_24:.1f}bn) → FY2028E (€{ebitda_28:.1f}bn)  |  Neue Klasse Base Case",
        height=500,
    )
    layout.update(yaxis_title="EUR bn", showlegend=False)
    fig.update_layout(**layout)
    return fig


# ─── Chart 3: Industrial FCF & Conversion ─────────────────────────────────────
def plot_industrial_fcf(model: dict) -> go.Figure:
    """
    Bar chart of Industrial FCF (ex-FinServ) with FCF conversion % line.

    Industrial FCF = Op CF − Capex (automotive only)
    FCF Conversion = Industrial FCF / Net Profit

    Why this matters:
      FY2024 had depressed FCF due to recall provisions paid out.
      FY2026–2028E sees FCF expand as earnings recover AND capex cycle peaks/declines.
      A FCF conversion >100% (FY2026E–2028E) signals earnings quality.
      These are the exact FCF inputs that get discounted in P4.
    """
    cf_  = model["cash_flow"]
    is_  = model["income_statement"]

    hist_fcf   = [float(cf_.loc[y, "Industrial_FCF_Bn"]) if y <= BASE_YEAR else None for y in ALL_YEARS]
    fcst_fcf   = [float(cf_.loc[y, "Industrial_FCF_Bn"]) if y > BASE_YEAR  else None for y in ALL_YEARS]
    conv       = [float(cf_.loc[y, "FCF_Conversion_Pct"]) for y in ALL_YEARS]
    labels     = [label_yr(y) for y in ALL_YEARS]

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(go.Bar(
        x=labels, y=hist_fcf, name="Industrial FCF (Actual)",
        marker_color=BMW_BLUE, opacity=0.9,
    ), secondary_y=False)

    fig.add_trace(go.Bar(
        x=labels, y=fcst_fcf, name="Industrial FCF (Forecast)",
        marker_color=BMW_BLUE_LT, marker_line=dict(color=FCST_BORDER_COLOR, width=FCST_BORDER_WIDTH),
    ), secondary_y=False)

    fig.add_trace(go.Scatter(
        x=labels, y=conv, name="FCF Conversion % (Net Income)",
        mode="lines+markers",
        line=dict(color=BMW_RED, width=2.5),
        marker=dict(size=7),
    ), secondary_y=True)

    # Reference line: 100% conversion
    fig.add_hline(y=100, line_dash="dot", line_color=BMW_GREY, line_width=1,
                  secondary_y=True, annotation_text="100% conversion",
                  annotation_position="top right",
                  annotation_font=dict(color=BMW_GREY, size=10))

    layout = _layout_defaults(
        "BMW Industrial FCF (ex-Financial Services)  |  FY2022A – FY2028E"
    )
    layout.update(
        yaxis_title="Industrial FCF (EUR bn)",
        yaxis2=dict(title="FCF / Net Profit (%)", overlaying="y", side="right",
                    gridcolor="rgba(0,0,0,0)", ticksuffix="%"),
        barmode="group",
    )
    fig.update_layout(**layout)
    return fig


# ─── Chart 4: EPS & DPS — Shareholder Return Story ───────────────────────────
def plot_eps_dps(model: dict) -> go.Figure:
    """
    EPS bars with DPS line — the shareholder return story.

    FY2022 EPS is annotated as inflated (one-time items).
    FY2024 trough → FY2028E recovery shows the re-rating potential.
    DPS grows with EPS as BMW targets ~30% payout ratio.
    """
    is_ = model["income_statement"]
    labels = [label_yr(y) for y in ALL_YEARS]
    eps    = [float(is_.loc[y, "EPS_Basic"]) for y in ALL_YEARS]
    dps    = [float(is_.loc[y, "DPS"]) for y in ALL_YEARS]

    hist_eps = [e if y <= BASE_YEAR else None for y, e in zip(ALL_YEARS, eps)]
    fcst_eps = [e if y > BASE_YEAR  else None for y, e in zip(ALL_YEARS, eps)]

    # Normalize FY2022 — remove one-time effects (~EUR 9/share gain from Mercedes disposal)
    normalized_eps_2022 = 19.5  # rough estimate stripping one-time gain
    hist_eps_norm = list(hist_eps)
    hist_eps_norm[0] = normalized_eps_2022

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # Actual reported EPS
    fig.add_trace(go.Bar(
        x=labels, y=hist_eps, name="EPS - Reported (Actual)",
        marker_color=BMW_BLUE, opacity=0.4, showlegend=True,
    ), secondary_y=False)

    # Normalized EPS (replaces bar for 2022)
    fig.add_trace(go.Bar(
        x=labels[:1], y=[normalized_eps_2022], name="EPS - Normalised FY2022",
        marker_color=BMW_BLUE, opacity=0.9,
    ), secondary_y=False)

    fig.add_trace(go.Bar(
        x=labels[1:len(HIST_YEARS)], y=hist_eps[1:len(HIST_YEARS)],
        name="EPS (Actual)", marker_color=BMW_BLUE, opacity=0.9, showlegend=False,
    ), secondary_y=False)

    fig.add_trace(go.Bar(
        x=labels, y=fcst_eps, name="EPS (Forecast)",
        marker_color=BMW_BLUE_LT, marker_line=dict(color=FCST_BORDER_COLOR, width=FCST_BORDER_WIDTH),
    ), secondary_y=False)

    fig.add_trace(go.Scatter(
        x=labels, y=dps, name="DPS — Dividend per Share (€)",
        mode="lines+markers+text",
        line=dict(color=BMW_GREEN, width=2.5),
        marker=dict(size=7),
        text=[f"€{d:.2f}" for d in dps],
        textposition="top center",
        textfont=dict(size=9, color=BMW_GREEN),
    ), secondary_y=True)

    fig.add_annotation(
        x="FY2022", y=28.5,
        text="Incl. ~€9/share<br>one-time gain",
        showarrow=True, arrowhead=2, arrowcolor=BMW_GREY,
        font=dict(color=BMW_GREY, size=9), ay=-45,
    )
    fig.add_annotation(
        x="FY2024", y=float(is_.loc[2024, "EPS_Basic"]),
        text="Recall<br>Trough",
        showarrow=True, arrowhead=2, arrowcolor=BMW_RED,
        font=dict(color=BMW_RED, size=10), ay=40,
    )

    layout = _layout_defaults(
        "BMW EPS & Dividend per Share  |  FY2022A – FY2028E  (Neue Klasse Base Case)"
    )
    layout.update(
        yaxis_title="Earnings per Share (EUR)",
        yaxis2=dict(title="Dividend per Share (EUR)", overlaying="y", side="right",
                    gridcolor="rgba(0,0,0,0)", tickprefix="€"),
        barmode="overlay",
    )
    fig.update_layout(**layout)
    return fig


# ─── Run All Charts ───────────────────────────────────────────────────────────
def run_all_charts(model: dict, output_dir: str = "output_charts") -> None:
    """Generate and save all four charts as interactive HTML files."""
    import os
    os.makedirs(output_dir, exist_ok=True)

    charts = {
        "01_revenue_ebit_margin.html" : plot_revenue_and_margin(model),
        "02_ebitda_waterfall.html"    : plot_ebitda_waterfall(model),
        "03_industrial_fcf.html"      : plot_industrial_fcf(model),
        "04_eps_dps.html"             : plot_eps_dps(model),
    }

    for filename, fig in charts.items():
        path = os.path.join(output_dir, filename)
        fig.write_html(path)
        print(f"  [saved] {path}")

    print(f"\n  All charts saved to '{output_dir}/'.")
    print(f"  Open any HTML file in a browser for interactive charts.\n")
