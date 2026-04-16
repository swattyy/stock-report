# stock-report

Generate professional PDF equity research reports from live market data.

## Quick start

```bash
python report.py AAPL
```

This fetches live data from Yahoo Finance, runs a DCF valuation, and outputs a PDF to `output/AAPL_report.pdf`.

## How it works

- `report.py` — CLI entry point. Takes a ticker symbol, orchestrates data fetching and PDF generation.
- `data.py` — Fetches company data, cash flow history, and revenue history via yfinance. Runs Bear/Base/Bull DCF scenarios.
- `pdf.py` — Builds the PDF using reportlab. Navy/gold professional template with matplotlib charts.

## Commands

```bash
# Generate a report (output goes to output/<TICKER>_report.pdf)
python report.py TSLA

# Custom output path
python report.py MSFT -o msft_analysis.pdf
```

## Setup

```bash
python -m venv .venv
.venv/Scripts/activate   # Windows
# source .venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
```

## Dependencies

All free, no API keys needed:
- yfinance — Yahoo Finance data
- matplotlib — Charts
- reportlab — PDF generation
- numpy — Numeric operations
