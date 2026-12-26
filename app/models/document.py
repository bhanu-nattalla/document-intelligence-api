from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints

TOLERANCE = Decimal("0.02")  # allowed rounding difference, in currency units


def _iso_date_only(value: object) -> object:
    """Stop Pydantic from reading numbers such as 0 as timestamps."""
    if value is None or isinstance(value, (str, date)):
        return value
    raise ValueError("date must be a YYYY-MM-DD string")


ISODate = Annotated[date, BeforeValidator(_iso_date_only)]
Money = Annotated[Decimal, Field(ge=0, decimal_places=2)]
RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
CurrencyCode = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{3}$")]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DocumentType(StrEnum):
    INVOICE = "invoice"
    RECEIPT = "receipt"
    FORM = "form"
    OTHER = "other"


class FormField(StrictModel):
    name: RequiredText
    value: str | None


class GenericDocument(StrictModel):
    document_type: DocumentType
    title: str | None
    document_date: ISODate | None
    fields: list[FormField]
