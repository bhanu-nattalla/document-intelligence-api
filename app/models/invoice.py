from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Self

from pydantic import Field, model_validator

from app.models.document import TOLERANCE, CurrencyCode, ISODate, Money, RequiredText, StrictModel


class PaymentStatus(StrEnum):
    PAID = "paid"
    UNPAID = "unpaid"
    PARTIALLY_PAID = "partially_paid"


class LineItem(StrictModel):
    description: RequiredText
    quantity: Annotated[Decimal, Field(ge=0)] | None
    unit_price: Annotated[Decimal, Field(ge=0)] | None
    total_price: Money | None

    @model_validator(mode="after")
    def check_line_total(self) -> Self:
        if None not in (self.quantity, self.unit_price, self.total_price):
            expected = self.quantity * self.unit_price
            if abs(expected - self.total_price) > TOLERANCE:
                raise ValueError(f"total_price {self.total_price} != quantity x unit_price {expected}")
        return self


class Invoice(StrictModel):
    """No defaults: the model must send every key, using null for unknown values."""

    invoice_number: RequiredText
    invoice_date: ISODate | None
    due_date: ISODate | None
    vendor_name: RequiredText
    vendor_address: str | None
    customer_name: str | None
    customer_address: str | None
    currency: CurrencyCode | None
    subtotal: Money | None
    tax_amount: Money | None
    total_amount: Money
    payment_status: PaymentStatus | None
    line_items: list[LineItem]

    @model_validator(mode="after")
    def check_business_rules(self) -> Self:
        if self.invoice_date and self.due_date and self.due_date < self.invoice_date:
            raise ValueError("due_date is earlier than invoice_date")
        if self.subtotal is not None and self.tax_amount is not None:
            expected = self.subtotal + self.tax_amount
            if abs(expected - self.total_amount) > TOLERANCE:
                raise ValueError(f"total_amount {self.total_amount} != subtotal + tax_amount {expected}")
        return self
