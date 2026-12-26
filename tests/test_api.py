import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_client, get_store
from app.database.connection import get_session_factory
from app.database.repository import DocumentStore
from app.main import app
from tests.test_models import VALID
from tests.test_retry import scripted_client


@pytest.fixture
def api(tmp_path):
    app.dependency_overrides[get_store] = lambda: DocumentStore(
        tmp_path, get_session_factory(f"sqlite:///{tmp_path / 'test.db'}"))
    app.dependency_overrides[get_client] = lambda: scripted_client([VALID], [])
    yield TestClient(app)
    app.dependency_overrides.clear()


def upload(api, name, data, mime="application/pdf"):
    return api.post("/documents/upload", files={"file": (name, data, mime)})


def test_upload_extract_get(api, tmp_path):
    with pymupdf.open() as doc:
        doc.new_page().insert_text((72, 72), "Invoice INV-001 Subtotal 100.00 Tax 18.00 Total 118.00")
        data = doc.tobytes()
    created = upload(api, "a.pdf", data)
    assert created.status_code == 201
    url = f"/documents/{created.json()['document_id']}"
    extracted = api.post(f"{url}/extract")
    assert extracted.status_code == 200, extracted.text
    assert extracted.json()["result"]["total_amount"] == "118.00"
    assert api.get(url).json()["status"] == "extracted"
    assert not list(tmp_path.glob("*.pdf"))
    assert upload(api, "copy.pdf", data).json()["document_id"] == created.json()["document_id"]
    assert api.post(f"{url}/export/database").status_code == 201
    assert api.post(f"{url}/export/database").status_code == 409


def test_rejects_bad_uploads(api):
    assert upload(api, "a.txt", b"hi", "text/plain").status_code == 415
    assert upload(api, "a.pdf", b"not a pdf").status_code == 415
    assert upload(api, "a.pdf", b"%PDF-" + b"0" * (11 * 1024 * 1024)).status_code == 413


def test_corrupted_and_missing(api):
    document_id = upload(api, "a.pdf", b"%PDF-broken").json()["document_id"]
    assert api.post(f"/documents/{document_id}/extract").status_code == 422
    assert api.get("/documents/00000000-0000-0000-0000-000000000000").status_code == 404


def test_export_requires_extraction(api):
    document_id = upload(api, "a.pdf", b"%PDF-broken").json()["document_id"]
    assert api.get(f"/documents/{document_id}/export/csv").status_code == 409
