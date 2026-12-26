import hashlib
import io
import logging
import time
import zipfile
from pathlib import Path
from uuid import UUID, uuid4

import instructor
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import Response

from app.api.dependencies import get_client, get_output_dir, get_store
from app.core.config import Settings, get_settings
from app.core.logger import document_id_var
from app.database.repository import DocumentRecord, DocumentStore, DuplicateRecordError
from app.exporters.csv_exporter import export_invoices
from app.models.document import DocumentType
from app.services.document_loader import load_document
from app.services.extraction_service import extract
from app.services.validation_service import find_ungrounded
from app.utils.file_utils import detect_file_type

router = APIRouter(prefix="/documents", tags=["documents"])
logger = logging.getLogger(__name__)
MIME_TYPES = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def find_record(document_id: UUID, store: DocumentStore = Depends(get_store)) -> DocumentRecord:
    if record := store.get(document_id):
        return record
    raise HTTPException(404, "Document not found")


@router.post("/upload", status_code=201, response_model=DocumentRecord)
async def upload(file: UploadFile, store: DocumentStore = Depends(get_store),
                 settings: Settings = Depends(get_settings)):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in MIME_TYPES or file.content_type != MIME_TYPES[suffix]:
        raise HTTPException(415, "Upload a PDF, PNG or JPEG with a matching content type")
    limit = settings.max_file_size_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"File exceeds {settings.max_file_size_mb} MB")
    file_hash = hashlib.sha256(data).hexdigest()
    if existing := store.find_by_hash(file_hash):
        return existing  # same bytes: no duplicate processing
    # The stored name comes from our UUID, never from the client's filename.
    record = DocumentRecord(document_id=uuid4(), filename=Path(file.filename).name,
                            suffix=suffix, file_hash=file_hash)
    path = store.file_path(record)
    path.write_bytes(data)
    try:
        detect_file_type(path)
    except Exception:
        path.unlink()
        raise
    store.save(record)
    return record


# A plain "def" runs in a thread pool, so slow OCR and LLM calls don't block the server.
@router.post("/{document_id}/extract", response_model=DocumentRecord)
def extract_document(document_type: DocumentType = DocumentType.INVOICE,
                     record: DocumentRecord = Depends(find_record),
                     store: DocumentStore = Depends(get_store),
                     settings: Settings = Depends(get_settings),
                     client: instructor.Instructor = Depends(get_client)):
    if record.status == "extracted":
        if record.document_type != document_type:
            raise HTTPException(409, f"Already extracted as {record.document_type}")
        return record  # no second API charge
    started = time.perf_counter()
    path = store.file_path(record)
    document_id_var.set(str(record.document_id))  # tags every log line below
    logger.info("processing started", extra={"file_type": record.suffix})
    try:
        pages = load_document(path)
        result = extract(pages, document_type, client, settings.openai_model, settings.max_retries)
    except Exception as exc:
        record.status, record.error = "failed", type(exc).__name__
        logger.warning("processing failed", extra={"status": record.error, "file_type": record.suffix})
        store.save(record)
        store.add_metadata(record.document_id, model=settings.openai_model, status="failed",
                           error=record.error, duration_ms=round((time.perf_counter() - started) * 1000))
        raise
    record.status, record.error, record.document_type = "extracted", None, document_type
    record.result = result.model_dump(mode="json")
    record.needs_review = find_ungrounded(result, pages)
    store.save(record)
    store.add_metadata(record.document_id, model=settings.openai_model, status="success",
                       duration_ms=round((time.perf_counter() - started) * 1000))
    path.unlink(missing_ok=True)  # keep the result, remove the upload
    logger.info("document processed", extra={
        "document_id": str(record.document_id), "status": record.status,
        "duration_ms": round((time.perf_counter() - started) * 1000)})
    return record


@router.get("/{document_id}", response_model=DocumentRecord)
def get_document(record: DocumentRecord = Depends(find_record)):
    return record


@router.get("/{document_id}/export/csv")
def export_csv(record: DocumentRecord = Depends(find_record),
               output_dir: Path = Depends(get_output_dir)) -> Response:
    if record.status != "extracted" or record.document_type != DocumentType.INVOICE:
        raise HTTPException(409, "Only extracted invoices can be exported")
    paths = export_invoices([record], output_dir / str(record.document_id))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for path in paths:
            archive.write(path, path.name)
    headers = {"Content-Disposition": f'attachment; filename="{record.document_id}.zip"'}
    return Response(buffer.getvalue(), media_type="application/zip", headers=headers)


@router.post("/{document_id}/export/database", status_code=201)
def export_database(record: DocumentRecord = Depends(find_record),
                    store: DocumentStore = Depends(get_store)) -> dict[str, int]:
    if record.status != "extracted" or record.document_type != DocumentType.INVOICE:
        raise HTTPException(409, "Only extracted invoices can be saved")
    try:
        return {"invoice_id": store.save_invoice(record)}
    except DuplicateRecordError as exc:
        raise HTTPException(409, str(exc)) from exc
