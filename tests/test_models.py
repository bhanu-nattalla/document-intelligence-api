from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.models.invoice import Invoice

VALID = {
    "invoice_number": "INV-001", "invoice_date": "2026-12-01", "due_date": "2026-12-31",
    "vendor_name": "Acme Supplies", "vendor_address": None, "customer_name": None,
    "customer_address": None, "currency": "inr", "subtotal": "100.00", "tax_amount": "18.00",
    "total_amount": "118.00", "payment_status": None,
    "line_items": [{"description": "Paper", "quantity": "2", "unit_price": "50.00", "total_price": "100.00"}],
}


def test_valid_invoice():
    invoice = Invoice.model_validate(VALID)
    assert invoice.total_amount == Decimal("118.00")
    assert invoice.currency == "INR"


def test_rounding_tolerance():
    Invoice.model_validate(VALID | {"total_amount": "118.02"})


@pytest.mark.parametrize("change", [
    {"total_amount": "118.03"},
    {"total_amount": "-1"},
    {"invoice_date": "31/12/2026"},
    {"invoice_date": "2026-02-30"},
    {"invoice_date": 0},
    {"due_date": "2026-11-01"},
    {"vendor_name": "  "},
    {"line_items": [{"description": "Paper", "quantity": "2", "unit_price": "50", "total_price": "90"}]},
])
def test_invalid_invoice(change):
    with pytest.raises(ValidationError):
        Invoice.model_validate(VALID | change)


def test_missing_required_field():
    data = {k: v for k, v in VALID.items() if k != "invoice_number"}
    with pytest.raises(ValidationError):
        Invoice.model_validate(data)
