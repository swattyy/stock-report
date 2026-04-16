"""
Fetch live market data via yfinance and run valuation models.

Works for any publicly traded ticker. No API keys required.
"""
from __future__ import annotations

import yfinance as yf


def fetch_company(ticker: str) -> dict:
    """Pull snapshot data for a single ticker from Yahoo Finance."""
    t = yf.Ticker(ticker)
    info = t.info

    price = info.get("currentPrice") or info.get("regularMarketPrice")
    mcap = info.get("marketCap")
    shares = info.get("sharesOutstanding")
    # Derive shares from mcap/price when sharesOutstanding is incomplete
    if mcap and price and shares:
        shares_derived = mcap / price
        if shares_derived > shares * 1.05:
            shares = shares_derived

    return {
        "ticker": ticker.upper(),
        "name": info.get("longName") or info.get("shortName") or ticker.upper(),
        "sector": info.get("sector") or "N/A",
        "industry": info.get("industry") or "N/A",
        "price": price,
        "market_cap": mcap,
        "shares": shares,
        "pe": info.get("trailingPE"),
        "fwd_pe": info.get("forwardPE"),
        "pb": info.get("priceToBook"),
        "ps": info.get("priceToSalesTrailing12Months"),
        "ev_revenue": info.get("enterpriseToRevenue"),
        "ev_ebitda": info.get("enterpriseToEbitda"),
        "high_52w": info.get("fiftyTwoWeekHigh"),
        "low_52w": info.get("fiftyTwoWeekLow"),
        "day_high": info.get("dayHigh"),
        "day_low": info.get("dayLow"),
        "revenue": info.get("totalRevenue"),
        "net_income": info.get("netIncomeToCommon"),
        "cash": info.get("totalCash"),
        "debt": info.get("totalDebt"),
        "op_margin": info.get("operatingMargins"),
        "profit_margin": info.get("profitMargins"),
        "revenue_growth": info.get("revenueGrowth"),
        "earnings_growth": info.get("earningsGrowth"),
        "roe": info.get("returnOnEquity"),
        "dividend_yield": info.get("dividendYield"),
        "beta": info.get("beta"),
        "description": info.get("longBusinessSummary") or "",
    }


def fetch_cashflow(ticker: str) -> list[dict]:
    """Return annual cash flow history (most recent 5 years)."""
    t = yf.Ticker(ticker)
    cf = t.cashflow
    if cf is None or cf.empty:
        return []

    rows = []
    for col in cf.columns[:5]:
        ocf = cf.loc["Operating Cash Flow", col] if "Operating Cash Flow" in cf.index else None
        capex = cf.loc["Capital Expenditure", col] if "Capital Expenditure" in cf.index else None
        fcf = cf.loc["Free Cash Flow", col] if "Free Cash Flow" in cf.index else None
        rows.append({
            "year": col.year,
            "ocf": ocf / 1e9 if ocf else None,
            "capex": capex / 1e9 if capex else None,
            "fcf": fcf / 1e9 if fcf else None,
        })
    return sorted(rows, key=lambda r: r["year"])


def fetch_revenue_history(ticker: str) -> list[dict]:
    """Return annual revenue history."""
    t = yf.Ticker(ticker)
    inc = t.income_stmt
    if inc is None or inc.empty:
        return []

    rows = []
    for col in inc.columns[:5]:
        rev = inc.loc["Total Revenue", col] if "Total Revenue" in inc.index else None
        ni = inc.loc["Net Income", col] if "Net Income" in inc.index else None
        rows.append({
            "year": col.year,
            "revenue": rev / 1e9 if rev else None,
            "net_income": ni / 1e9 if ni else None,
        })
    return sorted(rows, key=lambda r: r["year"])


def estimate_base_fcf(cf_history: list[dict]) -> float | None:
    """Estimate a base FCF (in $B) from the most recent year with data."""
    for row in reversed(cf_history):
        if row["fcf"] is not None:
            return row["fcf"]
    for row in reversed(cf_history):
        if row["ocf"] is not None and row["capex"] is not None:
            return row["ocf"] + row["capex"]  # capex is negative
    return None


def run_dcf(
    base_fcf_b: float,
    shares: float,
    net_cash_b: float,
    g_stage1: float = 0.05,
    g_terminal: float = 0.025,
    wacc: float = 0.09,
    years: int = 5,
) -> float:
    """Two-stage DCF. Returns per-share intrinsic value."""
    fcf = base_fcf_b
    fcfs = []
    for _ in range(years):
        fcf *= 1 + g_stage1
        fcfs.append(fcf)

    terminal = fcfs[-1] * (1 + g_terminal) / (wacc - g_terminal)
    pv_fcfs = sum(cf / (1 + wacc) ** (i + 1) for i, cf in enumerate(fcfs))
    pv_terminal = terminal / (1 + wacc) ** years
    ev = pv_fcfs + pv_terminal
    equity = ev + net_cash_b
    return equity * 1e9 / shares


def run_valuation(company: dict, cf_history: list[dict]) -> dict | None:
    """Run Bear/Base/Bull DCF scenarios. Returns None if insufficient data."""
    base_fcf = estimate_base_fcf(cf_history)
    if base_fcf is None or base_fcf <= 0:
        return None
    if not company["shares"] or not company["price"]:
        return None

    cash = (company["cash"] or 0) / 1e9
    debt = (company["debt"] or 0) / 1e9
    net_cash = cash - debt

    scenarios = {
        "Bear": {"g_stage1": 0.03, "g_terminal": 0.02, "wacc": 0.11},
        "Base": {"g_stage1": 0.06, "g_terminal": 0.025, "wacc": 0.095},
        "Bull": {"g_stage1": 0.10, "g_terminal": 0.03, "wacc": 0.085},
    }

    results = {}
    for name, params in scenarios.items():
        results[name] = run_dcf(
            base_fcf_b=base_fcf,
            shares=company["shares"],
            net_cash_b=net_cash,
            **params,
        )

    blended = (results["Bear"] + 2 * results["Base"] + results["Bull"]) / 4
    upside = blended / company["price"] - 1

    return {
        "base_fcf": base_fcf,
        "net_cash": net_cash,
        "scenarios": results,
        "blended": blended,
        "upside": upside,
    }
