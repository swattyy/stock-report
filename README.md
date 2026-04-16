# stock-report

Generate professional PDF equity research reports for any public stock. Pulls live data from Yahoo Finance, runs a DCF valuation, and outputs a polished report.

## What you get

- Professional navy/gold PDF with cover page
- Key financial metrics and valuation multiples
- Revenue and cash flow history with charts
- Bear/Base/Bull DCF valuation scenarios
- Valuation comparison chart

## Setup

```bash
git clone https://github.com/swattyy/stock-report.git
cd stock-report
python -m venv .venv

# Windows
.venv\Scripts\activate

# Mac/Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

## Usage

```bash
python report.py AAPL
```

That's it. The PDF lands in `output/AAPL_report.pdf`.

```bash
# Custom output path
python report.py TSLA -o tesla_report.pdf
```

## How it works

1. Fetches live price, fundamentals, cash flow, and revenue data from Yahoo Finance (free, no API key)
2. Runs a two-stage DCF with Bear/Base/Bull assumptions
3. Generates matplotlib charts
4. Builds a professional PDF with reportlab

## Files

| File | What it does |
|------|-------------|
| `report.py` | CLI entry point — run this |
| `data.py` | Data fetching + DCF valuation |
| `pdf.py` | PDF template + chart generation |

## Requirements

- Python 3.10+
- No API keys needed

## License

MIT
