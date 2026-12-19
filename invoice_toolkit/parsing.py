"""Parse invoices from CSV (one line item per row) and JSON (items list)."""
from __future__ import annotations
import csv, json
from datetime import date
from pathlib import Path
from .models import Invoice, LineItem

def _date(v):
    if v in (None, ""): return None
    try: return date.fromisoformat(str(v).strip())
    except ValueError: return None  # validation reports the bad/missing date

def _float(v, default=0.0):
    try: return float(v)
    except (TypeError, ValueError): return default

def _invoice(row: dict, items: list[LineItem]) -> Invoice:
    return Invoice(
        invoice_number=str(row.get("invoice_number", "")).strip(),
        client_name=str(row.get("client_name", "")).strip(),
        client_email=str(row.get("client_email", "")).strip(),
        issue_date=_date(row.get("issue_date")), due_date=_date(row.get("due_date")),
        items=items,
        tax_rate_percent=_float(row.get("tax_rate_percent")),
        discount_percent=_float(row.get("discount_percent")),
        status=str(row.get("status", "unpaid")).strip().lower() or "unpaid",
    )

def parse_csv(path: str | Path) -> list[Invoice]:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError("CSV file has no header row")
        invoices = []
        for row in reader:
            if not any((v or "").strip() for v in row.values()):
                continue
            item = LineItem(str(row.get("description", "")).strip(),
                            _float(row.get("quantity")), _float(row.get("unit_price")))
            invoices.append(_invoice(row, [item]))
        return invoices

def parse_json(path: str | Path) -> list[Invoice]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("invoices", [])
    if not isinstance(data, list):
        raise ValueError("JSON must be a list of invoices or {'invoices': [...]}")
    invoices = []
    for row in data:
        if not isinstance(row, dict):
            raise ValueError("Each JSON invoice must be an object")
        raw_items = row.get("items") or [{
            "description": row.get("description", ""), "quantity": row.get("quantity", 0),
            "unit_price": row.get("unit_price", 0)}]
        items = [LineItem(str(i.get("description", "")).strip(),
                          _float(i.get("quantity")), _float(i.get("unit_price")))
                 for i in raw_items]
        invoices.append(_invoice(row, items))
    return invoices

def load_invoices(path: str | Path) -> list[Invoice]:
    suffix = Path(path).suffix.lower()
    if suffix == ".csv": return parse_csv(path)
    if suffix == ".json": return parse_json(path)
    raise ValueError(f"Unsupported file type '{suffix}'; use .csv or .json")
