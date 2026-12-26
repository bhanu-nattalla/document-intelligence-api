from pathlib import Path
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.database.db_models import DocumentRow, ExtractionMetadataRow, InvoiceRow, LineItemRow
from app.models.document import DocumentType
from app.models.invoice import Invoice


class DuplicateRecordError(Exception):
    """This document or invoice is already saved."""


class DocumentRecord(BaseModel):
    document_id: UUID
    filename: str
    suffix: str
    file_hash: str | None = None
    status: Literal["uploaded", "extracted", "failed"] = "uploaded"
    document_type: DocumentType | None = None
    result: dict[str, Any] | None = None
    needs_review: list[str] = []
    error: str | None = None


class DocumentStore:
    def __init__(self, root: Path, sessions: sessionmaker[Session]) -> None:
        self.root, self.sessions = root, sessions
        self.root.mkdir(parents=True, exist_ok=True)

    def file_path(self, record: DocumentRecord) -> Path:
        return self.root / f"{record.document_id}{record.suffix}"

    def save(self, record: DocumentRecord) -> None:
        with self.sessions.begin() as session:  # commits, or rolls back on error
            session.merge(DocumentRow(id=str(record.document_id), file_hash=record.file_hash,
                                      data=record.model_dump(mode="json")))

    def get(self, document_id: UUID) -> DocumentRecord | None:
        with self.sessions() as session:
            row = session.get(DocumentRow, str(document_id))
            return DocumentRecord.model_validate(row.data) if row else None

    def find_by_hash(self, file_hash: str) -> DocumentRecord | None:
        with self.sessions() as session:
            row = session.scalar(select(DocumentRow).where(DocumentRow.file_hash == file_hash))
            return DocumentRecord.model_validate(row.data) if row else None

    def add_metadata(self, document_id: UUID, **values: Any) -> None:
        with self.sessions.begin() as session:
            session.add(ExtractionMetadataRow(document_id=str(document_id), **values))

    def save_invoice(self, record: DocumentRecord) -> int:
        invoice = Invoice.model_validate(record.result)  # validate again before final storage
        fields = invoice.model_dump(exclude={"line_items"})
        row = InvoiceRow(document_id=str(record.document_id), **fields,
                         line_items=[LineItemRow(**item.model_dump()) for item in invoice.line_items])
        try:
            with self.sessions.begin() as session:
                session.add(row)
        except IntegrityError as exc:
            raise DuplicateRecordError("This document or vendor invoice number is already saved") from exc
        return row.id
