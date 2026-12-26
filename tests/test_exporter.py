import csv
from uuid import uuid4

from app.database.repository import DocumentRecord
from app.exporters.csv_exporter import export_invoices
from app.models.invoice import Invoice
from tests.test_models import VALID


def record(**changes):
    result = Invoice.model_validate(VALID | changes).model_dump(mode="json")
    return DocumentRecord(document_id=uuid4(), filename="a.pdf", suffix=".pdf", result=result)


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def test_multiple_invoices_keep_decimals_and_links(tmp_path):
    invoices, lines = export_invoices([record(), record(invoice_number="INV-002")], tmp_path)
    rows = read(invoices)
    assert [r["invoice_number"] for r in rows] == ["INV-001", "INV-002"]
    assert rows[0]["total_amount"] == "118.00"
    assert rows[0]["customer_name"] == ""
    assert [r["document_id"] for r in read(lines)] == [r["document_id"] for r in rows]


def test_formula_text_is_neutralised(tmp_path):
    invoices, _ = export_invoices([record(vendor_name="=1+1")], tmp_path)
    assert read(invoices)[0]["vendor_name"] == "'=1+1"
