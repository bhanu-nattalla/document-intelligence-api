from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.database.connection import get_session_factory
from app.database.db_models import InvoiceRow
from app.database.repository import DocumentRecord, DocumentStore, DuplicateRecordError
from tests.test_models import VALID


def make(store):
    record = DocumentRecord(document_id=uuid4(), filename="a.pdf", suffix=".pdf", result=VALID)
    store.save(record)
    return record


def test_save_and_block_duplicate_invoice(tmp_path):
    store = DocumentStore(tmp_path, get_session_factory(f"sqlite:///{tmp_path / 'a.db'}"))
    invoice_id = store.save_invoice(make(store))
    with pytest.raises(DuplicateRecordError):
        store.save_invoice(make(store))  # same vendor and number, different document
    with store.sessions() as session:
        row = session.get(InvoiceRow, invoice_id)
        assert row.total_amount == Decimal("118.00")
        assert row.line_items[0].description == "Paper"
        assert len(session.scalars(select(InvoiceRow)).all()) == 1
