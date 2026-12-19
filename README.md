# Invoice Automation Toolkit

A dependency-free Python CLI that parses invoices from **CSV or JSON**, validates
them, computes subtotal/discount/tax/total, detects **overdue** invoices, builds a
reminder list, and generates professional, self-contained **HTML reports**
(summary report + one HTML page per invoice).

> **Demo note:** All bundled data is fictional sample data (`.example` emails).
> A ready-to-open demo report generated from it is in [`demo/invoice-report.html`](demo/invoice-report.html)
> — no screenshots, just run/open the real output. No emails are ever sent;
> `reminders` only produces a JSON reminder list you can feed into your own mailer.

## Problem statement

Freelancers and small teams often track invoices in spreadsheets, where a typo
(bad date, duplicate invoice number, wrong tax math) quietly becomes a late or
incorrect payment. This toolkit automates the checks and reporting around a
plain CSV/JSON invoice file so errors are caught before invoices go out and
overdue payments are visible at a glance.

## Key features

- Parse CSV (one line item per row) and JSON (multi-item invoices)
- Validation: required fields, email format, ISO dates, due ≥ issue date,
  quantity > 0, price ≥ 0, tax/discount within 0–100%, valid status,
  **duplicate invoice-number detection**
- Money math with half-up rounding: discount first, then tax on the discounted amount
- Overdue detection (`unpaid` and due date before a reference date) + reminder list (JSON)
- Responsive HTML summary report (totals, paid/outstanding/overdue cards, table)
  and per-invoice HTML pages — single files, no external assets, HTML-escaped
- CLI with `validate`, `report`, `reminders` subcommands and meaningful exit codes

## Tech stack

- Python 3.10+ **standard library only** (`argparse`, `csv`, `json`, `dataclasses`, `decimal`)
- Tests: `unittest` (no installs needed)

## Installation

No installation or dependencies. Clone/copy the folder and run with Python 3.10+:

```bash
cd invoice-automation-toolkit
python3 --version   # 3.10+
```

## Setup / run commands

```bash
# 1) Validate the sample data (exit code 1 + error list if invalid)
python3 -m invoice_toolkit.cli validate --input data/sample_invoices.csv --today 2026-12-19

# 2) Generate the HTML summary report (+ one page per invoice)
python3 -m invoice_toolkit.cli report --input data/sample_invoices.csv \
    --today 2026-12-19 --output demo/invoice-report.html --invoice-dir demo/invoices

# 3) Generate overdue reminders as JSON (stdout, or --output reminders.json)
python3 -m invoice_toolkit.cli reminders --input data/sample_invoices.csv --today 2026-12-19

# JSON input works the same way
python3 -m invoice_toolkit.cli validate --input data/sample_invoices.json

# Run the tests
python3 -m unittest discover -s tests -v
```

`--today` pins the reference date for overdue checks (defaults to the real today),
which makes demos and tests reproducible.

## Input format

CSV columns (see `data/sample_invoices.csv`):

```
invoice_number,client_name,client_email,issue_date,due_date,description,
quantity,unit_price,tax_rate_percent,discount_percent,status   # status: paid|unpaid
```

JSON: a list of invoice objects (or `{"invoices": [...]}`) with the same fields
plus an `items` array of `{description, quantity, unit_price}` — see
`data/sample_invoices.json`. Dates are `YYYY-MM-DD`.

## Folder structure

```
invoice-automation-toolkit/
├── invoice_toolkit/
│   ├── __init__.py      # public API
│   ├── models.py        # Invoice / LineItem + money calculations
│   ├── parsing.py       # CSV & JSON parsing
│   ├── validation.py    # validation, duplicates, overdue, reminders
│   ├── reporting.py     # HTML summary + per-invoice reports
│   └── cli.py           # argparse CLI (validate / report / reminders)
├── data/                # fictional sample invoices (.csv and .json)
├── demo/                # generated HTML demo report + per-invoice pages
├── tests/               # unittest suite
├── README.md  LICENSE  .gitignore  requirements.txt
```

## API / CLI reference

There is no HTTP API or database; the interface is the CLI plus a small Python API:

```python
from datetime import date
from invoice_toolkit import load_invoices, validate_all, reminder_list

invoices = load_invoices("data/sample_invoices.csv")
errors = validate_all(invoices)                 # [] means valid
reminders = reminder_list(invoices, date(2026, 12, 19))
print(invoices[0].subtotal, invoices[0].tax_amount, invoices[0].total)
```

| Command | Purpose | Exit codes |
|---|---|---|
| `validate --input FILE [--today DATE]` | Check invoices, print summary | 0 valid · 1 errors · 2 unreadable input |
| `report --input FILE [--output HTML] [--invoice-dir DIR] [--currency INR]` | HTML summary (+ per-invoice pages) | 0 · 1 validation errors · 2 input error |
| `reminders --input FILE [--output JSON]` | Overdue reminder list as JSON | 0 · 1 validation errors · 2 input error |

**Database schema:** not applicable — input/output are files (CSV/JSON/HTML).

## Future improvements

- PDF export of per-invoice pages
- Recurring invoices and partial payments
- Optional SQLite storage and a small web dashboard
- Multi-currency totals with per-invoice currency

## License

MIT — see [LICENSE](LICENSE). Copyright 2026 Khushal Gehlot.
