import shutil

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_store
from app.core.config import get_settings
from app.main import app
from app.services.document_loader import load_document
from scripts.evaluate import compare
from scripts.generate_sample_data import make


def test_accuracy_report_finds_missing_and_wrong_fields():
    expected = {"total_amount": "118.00", "vendor_name": "Acme", "due_date": "2026-01-01"}
    actual = {"total_amount": "118", "vendor_name": "Other", "due_date": None}
    assert compare(expected, actual) == {"total_amount": "correct", "vendor_name": "wrong",
                                         "due_date": "missing"}


def test_unexpected_errors_hide_details():
    def broken():
        raise RuntimeError("secret detail")

    app.dependency_overrides[get_store] = broken
    try:
        client = TestClient(app, raise_server_exceptions=False)
        response = client.get("/documents/00000000-0000-0000-0000-000000000000")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 500
    assert "secret" not in response.text


@pytest.mark.skipif(not (get_settings().tesseract_cmd or shutil.which("tesseract")),
                    reason="Tesseract not configured")
def test_real_ocr_on_scanned_sample(tmp_path, monkeypatch):
    import scripts.generate_sample_data as samples

    (tmp_path / "pdfs").mkdir()
    monkeypatch.setattr(samples, "ROOT", tmp_path)
    text, expected = make("invoice", 2)
    page = load_document(tmp_path / samples.write("scan", text, "scanned"))[0]
    assert page.method == "ocr"
    assert expected["invoice_number"] in page.text
