from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import JSON, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator


class Base(DeclarativeBase):
    pass


class Amount(TypeDecorator):
    """NUMERIC on PostgreSQL; text on SQLite, which would otherwise use floats."""

    impl = String
    cache_ok = True

    def load_dialect_impl(self, dialect):
        return dialect.type_descriptor(String(40) if dialect.name == "sqlite" else Numeric(18, 4))

    def process_bind_param(self, value, dialect):
        return str(value) if value is not None and dialect.name == "sqlite" else value

    def process_result_value(self, value, dialect):
        return None if value is None else Decimal(str(value))


class DocumentRow(Base):
    __tablename__ = "documents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    file_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    data: Mapped[dict] = mapped_column(JSON)  # workflow state (DocumentRecord)


class InvoiceRow(Base):
    __tablename__ = "invoices"
    __table_args__ = (UniqueConstraint("vendor_name", "invoice_number"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), unique=True)
    invoice_number: Mapped[str]
    invoice_date: Mapped[date | None]
    due_date: Mapped[date | None]
    vendor_name: Mapped[str]
    vendor_address: Mapped[str | None]
    customer_name: Mapped[str | None]
    customer_address: Mapped[str | None]
    currency: Mapped[str | None] = mapped_column(String(3))
    subtotal: Mapped[Decimal | None] = mapped_column(Amount)
    tax_amount: Mapped[Decimal | None] = mapped_column(Amount)
    total_amount: Mapped[Decimal] = mapped_column(Amount)
    payment_status: Mapped[str | None]
    line_items: Mapped[list["LineItemRow"]] = relationship(cascade="all, delete-orphan")


class LineItemRow(Base):
    __tablename__ = "invoice_line_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"))
    description: Mapped[str]
    quantity: Mapped[Decimal | None] = mapped_column(Amount)
    unit_price: Mapped[Decimal | None] = mapped_column(Amount)
    total_price: Mapped[Decimal | None] = mapped_column(Amount)


class ExtractionMetadataRow(Base):
    __tablename__ = "extraction_metadata"
    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"))
    model: Mapped[str]
    status: Mapped[str]
    error: Mapped[str | None]
    duration_ms: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
