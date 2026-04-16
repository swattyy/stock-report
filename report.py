#!/usr/bin/env python3
"""
stock-report — Generate a professional PDF equity research report for any ticker.

Usage:
    python report.py AAPL
    python report.py TSLA -o my_report.pdf
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from data import fetch_company, fetch_cashflow, fetch_revenue_history, run_valuation
from pdf import build_report


def main():
    parser = argparse.ArgumentParser(
        description="Generate a PDF equity research report for any public stock.",
    )
    parser.add_argument("ticker", help="Stock ticker symbol (e.g. AAPL, TSLA, MSFT)")
    parser.add_argument("-o", "--output", help="Output PDF path (default: <TICKER>_report.pdf)")
    args = parser.parse_args()

    ticker = args.ticker.upper()
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    output_path = Path(args.output) if args.output else output_dir / f"{ticker}_report.pdf"

    print(f"Fetching data for {ticker}...")
    company = fetch_company(ticker)

    if not company["price"]:
        print(f"Error: Could not fetch price data for '{ticker}'. Check the ticker symbol.")
        sys.exit(1)

    print(f"  {company['name']} — ${company['price']:.2f}")

    print("Fetching cash flow history...")
    cf_history = fetch_cashflow(ticker)

    print("Fetching revenue history...")
    rev_history = fetch_revenue_history(ticker)

    print("Running valuation...")
    valuation = run_valuation(company, cf_history)
    if valuation:
        print(f"  Blended fair value: ${valuation['blended']:.2f} "
              f"({valuation['upside']:+.1%} vs market)")
    else:
        print("  Insufficient data for DCF — report will skip valuation section.")

    print("Generating PDF...")
    path = build_report(company, cf_history, rev_history, valuation, output_path)
    print(f"\nDone! Report saved to: {path}")
    print(f"File size: {path.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
