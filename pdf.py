"""
Professional PDF report generation.

Navy/gold equity research template with matplotlib charts and reportlab layout.
Works for any ticker — all content is data-driven.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

# ---------------------------------------------------------------------------
# Color palette
# ---------------------------------------------------------------------------
NAVY = colors.HexColor("#0B2545")
GOLD = colors.HexColor("#C9A227")
SLATE = colors.HexColor("#425466")
LIGHT_GREY = colors.HexColor("#F2F4F7")
BORDER_GREY = colors.HexColor("#D6DAE2")
RED = colors.HexColor("#8B1E1E")
GREEN = colors.HexColor("#2F7D32")


# ---------------------------------------------------------------------------
# Chart builders
# ---------------------------------------------------------------------------
def chart_fcf_history(cf_hist: list[dict], ticker: str, path: Path) -> None:
    years = [r["year"] for r in cf_hist]
    ocf = [r["ocf"] or 0 for r in cf_hist]
    capex = [abs(r["capex"]) if r["capex"] else 0 for r in cf_hist]
    fcf = [r["fcf"] or 0 for r in cf_hist]

    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=150)
    w = 0.27
    x = np.arange(len(years))
    ax.bar(x - w, ocf, w, label="Operating Cash Flow", color="#0B2545")
    ax.bar(x, capex, w, label="CapEx (abs)", color="#C9A227")
    ax.bar(x + w, fcf, w, label="Free Cash Flow", color="#2F7D32")
    ax.set_xticks(x)
    ax.set_xticklabels(years)
    ax.set_ylabel("USD billions")
    ax.set_title(f"{ticker} — Annual Cash Flow", fontsize=11, loc="left",
                 color="#0B2545", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    for i, v in enumerate(ocf):
        if v:
            ax.text(x[i] - w, v + max(ocf) * 0.02, f"{v:.1f}", ha="center", fontsize=7)
    for i, v in enumerate(fcf):
        if v:
            ax.text(x[i] + w, v + max(ocf) * 0.02, f"{v:.1f}", ha="center", fontsize=7)
    plt.tight_layout()
    plt.savefig(path, bbox_inches="tight")
    plt.close(fig)


def chart_revenue_history(rev_hist: list[dict], ticker: str, path: Path) -> None:
    valid = [r for r in rev_hist if r["revenue"] is not None and r["revenue"] > 0]
    if not valid:
        return
    years = [r["year"] for r in valid]
    revenues = [r["revenue"] for r in valid]

    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=150)
    bars = ax.bar(years, revenues, color="#0B2545", width=0.6)
    peak = max(revenues)
    for b, v in zip(bars, revenues):
        ax.text(b.get_x() + b.get_width() / 2, v + peak * 0.02,
                f"${v:.1f}B", ha="center", fontsize=8, fontweight="bold")
    ax.set_ylabel("USD billions")
    ax.set_title(f"{ticker} — Annual Revenue", fontsize=11, loc="left",
                 color="#0B2545", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_ylim(0, peak * 1.18)
    plt.tight_layout()
    plt.savefig(path, bbox_inches="tight")
    plt.close(fig)


def chart_valuation(price: float, scenarios: dict, blended: float,
                    ticker: str, path: Path) -> None:
    methods = ["Market\n(today)", "DCF Bear", "DCF Base", "DCF Bull", "Blended\nFair Value"]
    values = [price, scenarios["Bear"], scenarios["Base"], scenarios["Bull"], blended]
    bar_colors = ["#425466", "#8B1E1E", "#0B2545", "#2F7D32", "#C9A227"]

    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=150)
    bars = ax.bar(methods, values, color=bar_colors, width=0.6)
    ax.axhline(price, color="#425466", linestyle="--", linewidth=1, alpha=0.5)
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, v + max(values) * 0.02,
                f"${v:.0f}", ha="center", fontsize=9, fontweight="bold")
    ax.set_ylabel("Per-share value (USD)")
    ax.set_title(f"{ticker} — Market Price vs. Intrinsic Value Estimates",
                 fontsize=11, loc="left", color="#0B2545", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_ylim(0, max(values) * 1.18)
    plt.tight_layout()
    plt.savefig(path, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Page decorations
# ---------------------------------------------------------------------------
class PageDecorator:
    """Holds company info for header/footer drawing."""

    def __init__(self, ticker: str, name: str):
        self.ticker = ticker
        self.name = name

    def draw_body(self, canvas, doc):
        canvas.saveState()
        w, h = LETTER
        # Top bar
        canvas.setFillColor(NAVY)
        canvas.rect(0, h - 0.32 * inch, w, 0.32 * inch, stroke=0, fill=1)
        canvas.setFillColor(GOLD)
        canvas.rect(0, h - 0.35 * inch, w, 0.03 * inch, stroke=0, fill=1)
        # Header text
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(0.6 * inch, h - 0.22 * inch,
                          f"{self.ticker}  |  EQUITY RESEARCH")
        canvas.setFont("Helvetica", 9)
        canvas.drawRightString(w - 0.6 * inch, h - 0.22 * inch,
                               datetime.now().strftime("%B %d, %Y"))
        # Footer line
        canvas.setStrokeColor(BORDER_GREY)
        canvas.setLineWidth(0.5)
        canvas.line(0.6 * inch, 0.55 * inch, w - 0.6 * inch, 0.55 * inch)
        # Footer text
        canvas.setFillColor(SLATE)
        canvas.setFont("Helvetica-Oblique", 8)
        canvas.drawString(0.6 * inch, 0.38 * inch,
                          "Generated with stock-report. For personal research only. Not investment advice.")
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawRightString(w - 0.6 * inch, 0.38 * inch,
                               f"{canvas.getPageNumber()}")
        canvas.restoreState()

    def draw_cover(self, canvas, doc):
        canvas.saveState()
        w, h = LETTER
        # Full navy background
        canvas.setFillColor(NAVY)
        canvas.rect(0, 0, w, h, stroke=0, fill=1)
        # Gold accent bar
        canvas.setFillColor(GOLD)
        canvas.rect(0.6 * inch, h - 2.1 * inch, 2.0 * inch, 0.08 * inch, stroke=0, fill=1)
        # Bottom hairline
        canvas.setStrokeColor(GOLD)
        canvas.setLineWidth(1.2)
        canvas.line(0.6 * inch, 1.0 * inch, w - 0.6 * inch, 1.0 * inch)
        # Eyebrow
        canvas.setFillColor(GOLD)
        canvas.setFont("Helvetica-Bold", 10)
        canvas.drawString(0.6 * inch, h - 2.55 * inch, "EQUITY RESEARCH REPORT")
        # Title
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 30)
        # Truncate long names
        display_name = self.name if len(self.name) <= 28 else self.name[:25] + "..."
        canvas.drawString(0.6 * inch, h - 3.35 * inch, display_name)
        canvas.setFont("Helvetica", 22)
        canvas.drawString(0.6 * inch, h - 3.85 * inch,
                          f"Automated valuation report")
        # Subtitle
        canvas.setFillColor(colors.HexColor("#AFC3E6"))
        canvas.setFont("Helvetica", 11)
        canvas.drawString(0.6 * inch, h - 4.5 * inch,
                          "DCF valuation with Bear/Base/Bull scenarios, live data via yfinance.")
        canvas.drawString(0.6 * inch, h - 4.75 * inch,
                          "Cash flow analysis, key metrics, and valuation comparison.")
        # Footer
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 10)
        canvas.drawString(0.6 * inch, 1.35 * inch, "stock-report")
        canvas.setFont("Helvetica", 10)
        canvas.drawString(0.6 * inch, 1.15 * inch,
                          datetime.now().strftime("Generated %B %d, %Y"))
        # Ticker block
        canvas.setStrokeColor(GOLD)
        canvas.setLineWidth(0.8)
        canvas.rect(w - 3.3 * inch, 1.3 * inch, 2.7 * inch, 1.0 * inch, stroke=1, fill=0)
        canvas.setFillColor(GOLD)
        canvas.setFont("Helvetica-Bold", 10)
        canvas.drawString(w - 3.15 * inch, 2.1 * inch, "TICKER")
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 22)
        canvas.drawString(w - 3.15 * inch, 1.75 * inch, self.ticker)
        canvas.setFont("Helvetica", 9)
        canvas.setFillColor(colors.HexColor("#AFC3E6"))
        canvas.drawString(w - 3.15 * inch, 1.45 * inch, "Live data from Yahoo Finance")
        canvas.restoreState()


# ---------------------------------------------------------------------------
# Styles + table helpers
# ---------------------------------------------------------------------------
def build_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        "H1", parent=styles["Heading1"], fontName="Helvetica-Bold",
        fontSize=18, textColor=NAVY, spaceBefore=14, spaceAfter=8,
        leading=22, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        "H2", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=13, textColor=NAVY, spaceBefore=10, spaceAfter=5,
        leading=17, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        "H3", parent=styles["Heading3"], fontName="Helvetica-Bold",
        fontSize=11, textColor=GOLD, spaceBefore=8, spaceAfter=3,
        leading=14, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        "Body", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=10.5, textColor=colors.HexColor("#1A1D24"),
        leading=14.5, spaceBefore=3, spaceAfter=6, alignment=TA_JUSTIFY,
    ))
    styles.add(ParagraphStyle(
        "Bul", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=10.5, textColor=colors.HexColor("#1A1D24"),
        leading=14, leftIndent=18, bulletIndent=6,
        spaceBefore=1, spaceAfter=3,
    ))
    styles.add(ParagraphStyle(
        "Callout", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=10, textColor=colors.white, backColor=NAVY,
        leading=14, leftIndent=10, rightIndent=10,
        borderPadding=12, spaceBefore=8, spaceAfter=10,
    ))
    styles.add(ParagraphStyle(
        "Lede", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=11.5, textColor=SLATE, leading=16, spaceBefore=4, spaceAfter=10,
        alignment=TA_JUSTIFY,
    ))
    styles.add(ParagraphStyle(
        "Small", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=8.5, textColor=SLATE, leading=11,
    ))
    return styles


def metric_table(rows):
    tbl = Table(rows, colWidths=[2.4 * inch, 2.4 * inch], hAlign="LEFT")
    tbl.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), "Helvetica", 10),
        ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 10),
        ("TEXTCOLOR", (0, 0), (0, -1), SLATE),
        ("TEXTCOLOR", (1, 0), (1, -1), NAVY),
        ("FONT", (1, 0), (1, -1), "Helvetica-Bold", 10),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("LINEBELOW", (0, 0), (-1, -2), 0.25, BORDER_GREY),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
    ]))
    return tbl


def data_table(header, rows, col_widths=None):
    data = [header] + rows
    tbl = Table(data, colWidths=col_widths, hAlign="LEFT", repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9.5),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("FONT", (0, 1), (-1, -1), "Helvetica", 9.5),
        ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#1A1D24")),
        ("GRID", (0, 0), (-1, -1), 0.25, BORDER_GREY),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), LIGHT_GREY))
    tbl.setStyle(TableStyle(style))
    return tbl


def bullet(styles, text):
    return Paragraph(text, styles["Bul"], bulletText="\u2022")


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------
def fmt_big(val, prefix="$", suffix=""):
    """Format large numbers: $1.23T, $456.7B, $12.3M."""
    if val is None:
        return "N/A"
    v = abs(val)
    sign = "-" if val < 0 else ""
    if v >= 1e12:
        return f"{sign}{prefix}{v / 1e12:.2f}T{suffix}"
    if v >= 1e9:
        return f"{sign}{prefix}{v / 1e9:.1f}B{suffix}"
    if v >= 1e6:
        return f"{sign}{prefix}{v / 1e6:.1f}M{suffix}"
    return f"{sign}{prefix}{v:,.0f}{suffix}"


def fmt_pct(val):
    if val is None:
        return "N/A"
    return f"{val * 100:.1f}%"


def fmt_mult(val, suffix="x"):
    if val is None:
        return "N/A"
    return f"{val:.2f}{suffix}"


def fmt_price(val):
    if val is None:
        return "N/A"
    return f"${val:,.2f}"


# ---------------------------------------------------------------------------
# Build the PDF
# ---------------------------------------------------------------------------
def build_report(company: dict, cf_history: list[dict],
                 rev_history: list[dict], valuation: dict | None,
                 output_path: Path) -> Path:
    """Generate the full research PDF. Returns the output path."""
    ticker = company["ticker"]
    chart_dir = output_path.parent / "charts"
    chart_dir.mkdir(exist_ok=True)

    # Generate charts
    fcf_chart = chart_dir / f"{ticker.lower()}_fcf.png"
    rev_chart = chart_dir / f"{ticker.lower()}_revenue.png"
    val_chart = chart_dir / f"{ticker.lower()}_valuation.png"

    if cf_history:
        chart_fcf_history(cf_history, ticker, fcf_chart)
    if rev_history:
        chart_revenue_history(rev_history, ticker, rev_chart)
    if valuation:
        chart_valuation(company["price"], valuation["scenarios"],
                        valuation["blended"], ticker, val_chart)

    # Set up document
    decorator = PageDecorator(ticker, company["name"])
    doc = BaseDocTemplate(
        str(output_path), pagesize=LETTER,
        leftMargin=0.6 * inch, rightMargin=0.6 * inch,
        topMargin=0.55 * inch, bottomMargin=0.7 * inch,
    )
    cover_frame = Frame(0.6 * inch, 1.0 * inch,
                        LETTER[0] - 1.2 * inch, LETTER[1] - 2.0 * inch,
                        showBoundary=0)
    body_frame = Frame(0.6 * inch, 0.7 * inch,
                       LETTER[0] - 1.2 * inch, LETTER[1] - 1.3 * inch,
                       showBoundary=0)
    doc.addPageTemplates([
        PageTemplate(id="Cover", frames=[cover_frame], onPage=decorator.draw_cover),
        PageTemplate(id="Body", frames=[body_frame], onPage=decorator.draw_body),
    ])

    styles = build_styles()
    story = []

    # Cover page
    story.append(NextPageTemplate("Body"))
    story.append(PageBreak())

    # --- Executive Summary ---
    story.append(Paragraph("Executive Summary", styles["H1"]))

    lede_parts = [
        f"<b>{company['name']}</b> ({ticker}) last traded at <b>{fmt_price(company['price'])}</b>",
    ]
    if company["market_cap"]:
        lede_parts.append(f" with a market cap of <b>{fmt_big(company['market_cap'])}</b>")
    lede_parts.append(".")

    if valuation:
        upside = valuation["upside"]
        if upside > 0.15:
            verdict = "undervalued"
        elif upside > 0.05:
            verdict = "modestly undervalued"
        elif upside > -0.05:
            verdict = "fairly valued"
        elif upside > -0.15:
            verdict = "modestly overvalued"
        else:
            verdict = "overvalued"

        lede_parts.append(
            f" A two-stage DCF across three scenarios yields a blended fair value of "
            f"<b>{fmt_price(valuation['blended'])}</b>, implying <b>{upside:+.1%}</b> upside. "
            f"The stock appears <b>{verdict}</b> at current levels."
        )

    story.append(Paragraph("".join(lede_parts), styles["Lede"]))

    # Snapshot table
    story.append(Paragraph("Snapshot", styles["H3"]))
    snapshot_rows = [
        ["Last price", fmt_price(company["price"])],
        ["Market cap", fmt_big(company["market_cap"])],
        ["Sector / Industry", f"{company['sector']} / {company['industry']}"],
    ]
    if company["pe"]:
        snapshot_rows.append(["Trailing P/E", fmt_mult(company["pe"])])
    if company["pb"]:
        snapshot_rows.append(["Price / Book", fmt_mult(company["pb"])])
    if company["high_52w"] and company["low_52w"]:
        snapshot_rows.append(["52-week range",
                              f"{fmt_price(company['low_52w'])} \u2013 {fmt_price(company['high_52w'])}"])
    if valuation:
        snapshot_rows.append(["Blended fair value", fmt_price(valuation["blended"])])
        snapshot_rows.append(["Implied upside", f"{valuation['upside']:+.1%}"])
    story.append(metric_table(snapshot_rows))

    if valuation:
        upside = valuation["upside"]
        if upside > 0.10:
            callout = (
                f"<b>Summary.</b> DCF analysis suggests meaningful upside of "
                f"{upside:+.1%} from the current price of {fmt_price(company['price'])}. "
                f"The blended fair value of {fmt_price(valuation['blended'])} is weighted "
                f"across Bear, Base, and Bull scenarios."
            )
        elif upside > -0.05:
            callout = (
                f"<b>Summary.</b> The stock appears roughly fairly valued at "
                f"{fmt_price(company['price'])}. The blended DCF estimate of "
                f"{fmt_price(valuation['blended'])} implies limited upside ({upside:+.1%})."
            )
        else:
            callout = (
                f"<b>Summary.</b> At {fmt_price(company['price'])}, the stock trades above "
                f"our blended fair value of {fmt_price(valuation['blended'])} ({upside:+.1%}). "
                f"Consider the margin of safety before initiating a position."
            )
        story.append(Paragraph(callout, styles["Callout"]))

    # --- Key Metrics ---
    story.append(Paragraph("1. Key Financial Metrics", styles["H1"]))

    metrics_rows = []
    if company["revenue"]:
        metrics_rows.append(["Revenue (TTM)", fmt_big(company["revenue"])])
    if company["net_income"]:
        metrics_rows.append(["Net income (TTM)", fmt_big(company["net_income"])])
    if company["cash"]:
        metrics_rows.append(["Cash on hand", fmt_big(company["cash"])])
    if company["debt"]:
        metrics_rows.append(["Total debt", fmt_big(company["debt"])])
    if company["op_margin"]:
        metrics_rows.append(["Operating margin", fmt_pct(company["op_margin"])])
    if company["profit_margin"]:
        metrics_rows.append(["Profit margin", fmt_pct(company["profit_margin"])])
    if company["revenue_growth"]:
        metrics_rows.append(["Revenue growth (YoY)", fmt_pct(company["revenue_growth"])])
    if company["roe"]:
        metrics_rows.append(["Return on equity", fmt_pct(company["roe"])])
    if company["beta"]:
        metrics_rows.append(["Beta", f"{company['beta']:.2f}"])
    if company["dividend_yield"]:
        metrics_rows.append(["Dividend yield", fmt_pct(company["dividend_yield"])])

    if metrics_rows:
        story.append(data_table(
            ["Metric", "Value"],
            metrics_rows,
            col_widths=[3.5 * inch, 3.5 * inch],
        ))

    # Multiples
    story.append(Paragraph("Valuation multiples", styles["H3"]))
    mult_rows = []
    if company["pe"]:
        mult_rows.append(["Trailing P/E", fmt_mult(company["pe"])])
    if company["fwd_pe"]:
        mult_rows.append(["Forward P/E", fmt_mult(company["fwd_pe"])])
    if company["pb"]:
        mult_rows.append(["Price / Book", fmt_mult(company["pb"])])
    if company["ps"]:
        mult_rows.append(["Price / Sales", fmt_mult(company["ps"])])
    if company["ev_revenue"]:
        mult_rows.append(["EV / Revenue", fmt_mult(company["ev_revenue"])])
    if company["ev_ebitda"]:
        mult_rows.append(["EV / EBITDA", fmt_mult(company["ev_ebitda"])])

    if mult_rows:
        story.append(data_table(
            ["Multiple", "Value"],
            mult_rows,
            col_widths=[3.5 * inch, 3.5 * inch],
        ))

    # --- Revenue History ---
    if rev_history and any(r["revenue"] for r in rev_history):
        story.append(Paragraph("2. Revenue History", styles["H1"]))
        if rev_chart.exists():
            story.append(Image(str(rev_chart), width=7.0 * inch, height=3.3 * inch))

        rev_table_rows = []
        for r in rev_history:
            rev_table_rows.append([
                str(r["year"]),
                f"${r['revenue']:.2f}B" if r["revenue"] else "N/A",
                f"${r['net_income']:.2f}B" if r["net_income"] else "N/A",
            ])
        story.append(data_table(
            ["Year", "Revenue", "Net Income"],
            rev_table_rows,
            col_widths=[2.0 * inch, 2.5 * inch, 2.5 * inch],
        ))

    # --- Cash Flow ---
    if cf_history and any(r["fcf"] for r in cf_history):
        story.append(PageBreak())
        story.append(Paragraph("3. Cash Flow Analysis", styles["H1"]))
        if fcf_chart.exists():
            story.append(Image(str(fcf_chart), width=7.0 * inch, height=3.3 * inch))

        cf_table_rows = []
        for r in cf_history:
            cf_table_rows.append([
                str(r["year"]),
                f"${r['ocf']:.1f}B" if r["ocf"] else "N/A",
                f"${r['capex']:.1f}B" if r["capex"] else "N/A",
                f"${r['fcf']:.1f}B" if r["fcf"] else "N/A",
            ])
        story.append(data_table(
            ["Year", "Operating CF", "CapEx", "Free Cash Flow"],
            cf_table_rows,
            col_widths=[1.5 * inch, 1.8 * inch, 1.8 * inch, 1.8 * inch],
        ))

    # --- Valuation ---
    if valuation:
        story.append(PageBreak())
        story.append(Paragraph("4. DCF Valuation", styles["H1"]))
        story.append(Paragraph(
            f"A two-stage discounted cash flow model was run using a base free cash flow of "
            f"<b>${valuation['base_fcf']:.1f}B</b> (most recent annual FCF). Three scenarios "
            f"vary the Stage 1 growth rate (5 years), terminal growth rate, and discount rate "
            f"(WACC). Net cash of <b>${valuation['net_cash']:.1f}B</b> is added back at the "
            f"equity-value stage.",
            styles["Body"],
        ))

        scenarios = valuation["scenarios"]
        price = company["price"]
        story.append(data_table(
            ["Scenario", "Stage-1 growth", "Terminal growth", "WACC",
             "Fair value", "vs. market"],
            [
                ["Bear", "3.0%", "2.0%", "11.0%",
                 fmt_price(scenarios["Bear"]),
                 f"{scenarios['Bear'] / price - 1:+.1%}"],
                ["Base", "6.0%", "2.5%", "9.5%",
                 fmt_price(scenarios["Base"]),
                 f"{scenarios['Base'] / price - 1:+.1%}"],
                ["Bull", "10.0%", "3.0%", "8.5%",
                 fmt_price(scenarios["Bull"]),
                 f"{scenarios['Bull'] / price - 1:+.1%}"],
            ],
            col_widths=[0.9 * inch, 1.1 * inch, 1.1 * inch, 0.8 * inch,
                        1.2 * inch, 1.2 * inch],
        ))

        story.append(Spacer(1, 0.15 * inch))
        story.append(Paragraph("Valuation comparison", styles["H3"]))
        story.append(Image(str(val_chart), width=7.0 * inch, height=3.3 * inch))

        story.append(Paragraph(
            f"The blended fair value of <b>{fmt_price(valuation['blended'])}</b> weights "
            f"Bear (1x), Base (2x), and Bull (1x). At today's price of "
            f"{fmt_price(price)}, the implied upside is <b>{valuation['upside']:+.1%}</b>.",
            styles["Body"],
        ))

    # --- Methodology ---
    story.append(PageBreak())
    story.append(Paragraph("Appendix — Methodology", styles["H1"]))
    story.append(Paragraph(
        "This report was generated automatically using live data from Yahoo Finance "
        "(via the yfinance Python library). No API keys are required. All financial "
        "figures are point-in-time as of the report date.",
        styles["Body"],
    ))
    story.append(Paragraph("DCF model", styles["H3"]))
    story.append(Paragraph(
        "Two-stage discounted cash flow. Stage 1 projects free cash flow growth "
        "explicitly over five years at the scenario growth rate. Stage 2 applies a "
        "Gordon Growth terminal value. The discount rate (WACC) varies by scenario "
        "to reflect different risk assumptions. Net cash (total cash minus total debt) "
        "is added back at the equity-value stage to arrive at per-share intrinsic value.",
        styles["Body"],
    ))
    story.append(Paragraph("Data sources", styles["H3"]))
    story.append(bullet(styles,
                        "<b>yfinance</b> — Yahoo Finance wrapper. Free, no API key required."))
    story.append(bullet(styles,
                        "<b>reportlab</b> — PDF generation library."))
    story.append(bullet(styles,
                        "<b>matplotlib</b> — Chart generation."))

    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph(
        "<i>Disclaimer: This report was generated automatically using publicly available "
        "data. The authors are not registered investment advisers. All figures are "
        "point-in-time as of the cover date. Nothing in this document constitutes "
        "investment advice, a solicitation, or a recommendation to buy or sell any "
        "security. Do your own research.</i>",
        styles["Small"],
    ))

    doc.build(story)
    return output_path
