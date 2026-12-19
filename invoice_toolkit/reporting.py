"""Self-contained, responsive HTML reports (no external assets)."""
from __future__ import annotations
import html
from datetime import date
from .models import Invoice, money
from .validation import overdue_invoices

CSS = """*{box-sizing:border-box}body{font-family:system-ui,Arial,sans-serif;margin:0;background:#f4f6fb;color:#17233b}
main{max-width:980px;margin:auto;padding:24px}h1{margin:0 0 4px}.sub{color:#5a6a85}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:20px 0}
.card{background:#fff;border:1px solid #dde4f0;border-radius:12px;padding:16px}.card b{font-size:1.5rem;display:block}
.wrap{overflow-x:auto;background:#fff;border:1px solid #dde4f0;border-radius:12px}
table{border-collapse:collapse;width:100%;min-width:720px}th,td{padding:10px 12px;text-align:left;border-bottom:1px solid #edf0f6}
th{background:#eef2fb}.paid{color:#137333}.overdue{color:#b3261e;font-weight:600}.unpaid{color:#8a6100}
footer{color:#5a6a85;font-size:.9rem;margin-top:16px}"""

def _esc(v) -> str: return html.escape(str(v))

def summary(invoices: list[Invoice], today: date) -> dict:
    overdue = overdue_invoices(invoices, today)
    return {
        "count": len(invoices),
        "total_billed": money(sum(i.total for i in invoices)),
        "total_paid": money(sum(i.total for i in invoices if i.status == "paid")),
        "total_outstanding": money(sum(i.total for i in invoices if i.status != "paid")),
        "overdue_count": len(overdue),
        "overdue_amount": money(sum(i.total for i in overdue)),
    }

def _status(inv: Invoice, today: date) -> str:
    return "overdue" if inv.is_overdue(today) else inv.status

def render_report(invoices: list[Invoice], today: date | None = None,
                  currency: str = "INR") -> str:
    today = today or date.today()
    s = summary(invoices, today)
    rows = "".join(
        f"<tr><td>{_esc(i.invoice_number)}</td><td>{_esc(i.client_name)}</td>"
        f"<td>{_esc(i.due_date)}</td><td>{i.subtotal:.2f}</td>"
        f"<td>{i.tax_amount:.2f}</td><td><strong>{i.total:.2f}</strong></td>"
        f"<td class='{_status(i, today)}'>{_status(i, today)}</td></tr>"
        for i in invoices) or "<tr><td colspan='7'>No invoices.</td></tr>"
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Invoice Report</title><style>{CSS}</style></head><body><main>
<h1>Invoice Report</h1><p class="sub">Generated {today.isoformat()} · Amounts in {_esc(currency)} · Demo/sample data unless replaced with your own file.</p>
<section class="cards">
<div class="card">Invoices<b>{s['count']}</b></div>
<div class="card">Total billed<b>{s['total_billed']:.2f}</b></div>
<div class="card">Paid<b>{s['total_paid']:.2f}</b></div>
<div class="card">Outstanding<b>{s['total_outstanding']:.2f}</b></div>
<div class="card">Overdue ({s['overdue_count']})<b>{s['overdue_amount']:.2f}</b></div>
</section><div class="wrap"><table><thead><tr><th>Invoice</th><th>Client</th><th>Due</th>
<th>Subtotal</th><th>Tax</th><th>Total</th><th>Status</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<footer>Tax is applied after discount. Generated locally by Invoice Automation Toolkit.</footer>
</main></body></html>"""

def render_invoice(inv: Invoice, currency: str = "INR") -> str:
    items = "".join(
        f"<tr><td>{_esc(i.description)}</td><td>{i.quantity:g}</td>"
        f"<td>{i.unit_price:.2f}</td><td>{i.amount:.2f}</td></tr>" for i in inv.items)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Invoice {_esc(inv.invoice_number)}</title><style>{CSS}</style></head><body><main>
<h1>Invoice {_esc(inv.invoice_number)}</h1>
<p class="sub">Billed to {_esc(inv.client_name)} ({_esc(inv.client_email)})<br>
Issued {_esc(inv.issue_date)} · Due {_esc(inv.due_date)} · Status {_esc(inv.status)}</p>
<div class="wrap"><table><thead><tr><th>Description</th><th>Qty</th><th>Unit price</th><th>Amount</th></tr></thead>
<tbody>{items}</tbody></table></div>
<p>Subtotal: {inv.subtotal:.2f} {_esc(currency)}<br>
Discount ({inv.discount_percent:g}%): -{inv.discount_amount:.2f}<br>
Tax ({inv.tax_rate_percent:g}%): +{inv.tax_amount:.2f}<br>
<strong>Total due: {inv.total:.2f} {_esc(currency)}</strong></p>
</main></body></html>"""
