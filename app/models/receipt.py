from typing import Self

from pydantic import model_validator

from app.models.document import TOLERANCE, CurrencyCode, ISODate, Money, RequiredText, StrictModel
from app.models.invoice import LineItem


class Receipt(StrictModel):
    merchant_name: RequiredText
    receipt_date: ISODate | None
    currency: CurrencyCode | None
    subtotal: Money | None
    tax_amount: Money | None
    tip_amount: Money | None
    total_amount: Money
    payment_method: str | None
    line_items: list[LineItem]

    @model_validator(mode="after")
    def check_total(self) -> Self:
        if self.subtotal is not None and self.tax_amount is not None:
            expected = self.subtotal + self.tax_amount + (self.tip_amount or 0)
            if abs(expected - self.total_amount) > TOLERANCE:
                raise ValueError(f"total_amount {self.total_amount} != subtotal + tax + tip {expected}")
        return self
