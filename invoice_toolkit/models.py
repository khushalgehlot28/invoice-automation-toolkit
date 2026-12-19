"""Core invoice data models and money calculations (stdlib only)."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

def money(value: float) -> float:
    """Round to 2 decimal places, half-up (invoice convention)."""
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

@dataclass
class LineItem:
    description: str
    quantity: float
    unit_price: float
    @property
    def amount(self) -> float:
        return money(self.quantity * self.unit_price)

@dataclass
class Invoice:
    invoice_number: str
    client_name: str
    client_email: str
    issue_date: date | None
    due_date: date | None
    items: list[LineItem] = field(default_factory=list)
    tax_rate_percent: float = 0.0
    discount_percent: float = 0.0
    status: str = "unpaid"  # paid | unpaid

    @property
    def subtotal(self) -> float:
        return money(sum(i.amount for i in self.items))
    @property
    def discount_amount(self) -> float:
        return money(self.subtotal * self.discount_percent / 100)
    @property
    def taxable_amount(self) -> float:
        return money(self.subtotal - self.discount_amount)
    @property
    def tax_amount(self) -> float:
        return money(self.taxable_amount * self.tax_rate_percent / 100)
    @property
    def total(self) -> float:
        return money(self.taxable_amount + self.tax_amount)

    def is_overdue(self, today: date) -> bool:
        return self.status != "paid" and self.due_date is not None and self.due_date < today
    def days_overdue(self, today: date) -> int:
        return max(0, (today - self.due_date).days) if self.is_overdue(today) else 0
    def to_dict(self) -> dict:
        return {
            "invoice_number": self.invoice_number, "client_name": self.client_name,
            "client_email": self.client_email,
            "issue_date": self.issue_date.isoformat() if self.issue_date else None,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "status": self.status, "subtotal": self.subtotal,
            "discount_amount": self.discount_amount, "tax_amount": self.tax_amount,
            "total": self.total,
            "items": [{"description": i.description, "quantity": i.quantity,
                       "unit_price": i.unit_price, "amount": i.amount} for i in self.items],
        }
