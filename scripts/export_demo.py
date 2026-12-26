"""Write CSVs from made-up data, so export can be checked without an API key."""
import sys
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database.repository import DocumentRecord
from app.exporters.csv_exporter import export_invoices
from app.models.document import DocumentType
from app.models.invoice import Invoice
from tests.test_models import VALID

record = DocumentRecord(
    document_id=uuid4(), filename="demo.pdf", suffix=".pdf", status="extracted",
    document_type=DocumentType.INVOICE,
    result=Invoice.model_validate(VALID).model_dump(mode="json"))
for path in export_invoices([record], Path("data/output/demo")):
    print(f"--- {path} ---\n{path.read_text(encoding='utf-8-sig')}")
