"""CLI: python -m invoice_toolkit.cli {validate,report,reminders} --input FILE"""
from __future__ import annotations
import argparse, json, sys
from datetime import date
from pathlib import Path
from .parsing import load_invoices
from .reporting import render_invoice, render_report, summary
from .validation import reminder_list, validate_all

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="invoice-toolkit", description="Validate invoices and generate reports/reminders.")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("validate", "report", "reminders"):
        s = sub.add_parser(name)
        s.add_argument("--input", required=True, help="Invoices .csv or .json file")
        s.add_argument("--today", help="Reference date YYYY-MM-DD (default: today)")
        if name == "report":
            s.add_argument("--output", default="invoice-report.html")
            s.add_argument("--invoice-dir", help="Also write one HTML file per invoice here")
            s.add_argument("--currency", default="INR")
        if name == "reminders":
            s.add_argument("--output", help="Write reminders JSON here (default: stdout)")
    return p

def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        today = date.fromisoformat(args.today) if args.today else date.today()
        invoices = load_invoices(args.input)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr); return 2
    errors = validate_all(invoices)
    if args.command == "validate":
        if errors:
            print(f"INVALID: {len(errors)} error(s) in {len(invoices)} invoice(s)")
            for e in errors: print(f" - {e}")
            return 1
        print(f"OK: {len(invoices)} invoice(s) valid; summary={summary(invoices, today)}")
        return 0
    if errors:
        print("error: fix validation errors first:", file=sys.stderr)
        for e in errors: print(f" - {e}", file=sys.stderr)
        return 1
    if args.command == "report":
        Path(args.output).write_text(render_report(invoices, today, args.currency), encoding="utf-8")
        print(f"Wrote {args.output} ({len(invoices)} invoices, total {summary(invoices, today)['total_billed']:.2f})")
        if args.invoice_dir:
            out = Path(args.invoice_dir); out.mkdir(parents=True, exist_ok=True)
            for inv in invoices:
                safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in inv.invoice_number)
                (out / f"{safe}.html").write_text(render_invoice(inv, args.currency), encoding="utf-8")
            print(f"Wrote {len(invoices)} per-invoice HTML file(s) to {out}/")
        return 0
    reminders = reminder_list(invoices, today)
    text = json.dumps(reminders, indent=2)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
        print(f"Wrote {len(reminders)} reminder(s) to {args.output}")
    else:
        print(text)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
