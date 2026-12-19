"""Validation, duplicate detection and overdue/reminder logic."""
from __future__ import annotations
import re
from collections import Counter
from datetime import date
from .models import Invoice

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
VALID_STATUSES = {"paid", "unpaid"}

def validate_invoice(inv: Invoice) -> list[str]:
    errors, label = [], inv.invoice_number or "(missing number)"
    if not inv.invoice_number: errors.append(f"{label}: invoice_number is required")
    if not inv.client_name: errors.append(f"{label}: client_name is required")
    if not EMAIL_RE.match(inv.client_email or ""):
        errors.append(f"{label}: client_email is invalid")
    if inv.issue_date is None: errors.append(f"{label}: issue_date is missing or not YYYY-MM-DD")
    if inv.due_date is None: errors.append(f"{label}: due_date is missing or not YYYY-MM-DD")
    if inv.issue_date and inv.due_date and inv.due_date < inv.issue_date:
        errors.append(f"{label}: due_date is before issue_date")
    if inv.status not in VALID_STATUSES:
        errors.append(f"{label}: status must be one of {sorted(VALID_STATUSES)}")
    if not 0 <= inv.tax_rate_percent <= 100:
        errors.append(f"{label}: tax_rate_percent must be between 0 and 100")
    if not 0 <= inv.discount_percent <= 100:
        errors.append(f"{label}: discount_percent must be between 0 and 100")
    if not inv.items: errors.append(f"{label}: at least one line item is required")
    for i, item in enumerate(inv.items, 1):
        if not item.description: errors.append(f"{label}: item {i} description is required")
        if item.quantity <= 0: errors.append(f"{label}: item {i} quantity must be > 0")
        if item.unit_price < 0: errors.append(f"{label}: item {i} unit_price must be >= 0")
    return errors

def find_duplicates(invoices: list[Invoice]) -> list[str]:
    counts = Counter(i.invoice_number for i in invoices if i.invoice_number)
    return sorted(n for n, c in counts.items() if c > 1)

def validate_all(invoices: list[Invoice]) -> list[str]:
    errors = [e for inv in invoices for e in validate_invoice(inv)]
    errors += [f"{n}: duplicate invoice_number" for n in find_duplicates(invoices)]
    return errors

def overdue_invoices(invoices: list[Invoice], today: date) -> list[Invoice]:
    return sorted((i for i in invoices if i.is_overdue(today)),
                  key=lambda i: i.due_date)

def reminder_list(invoices: list[Invoice], today: date) -> list[dict]:
    """Reminder payloads for overdue invoices. No email is sent by this tool."""
    return [{
        "invoice_number": i.invoice_number, "client_name": i.client_name,
        "client_email": i.client_email, "due_date": i.due_date.isoformat(),
        "days_overdue": i.days_overdue(today), "amount_due": i.total,
        "message": (f"Reminder: invoice {i.invoice_number} for {i.total:.2f} "
                    f"was due on {i.due_date.isoformat()} "
                    f"({i.days_overdue(today)} day(s) overdue)."),
    } for i in overdue_invoices(invoices, today)]
