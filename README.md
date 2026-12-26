# Invoice & Receipt Data Extractor

Extracts structured data from PDFs and images with OpenAI and Instructor, validates it with Pydantic,
retries invalid answers, and exports to CSV or a database through a FastAPI service.

## Architecture
```mermaid
flowchart LR
  U[Upload] --> L[Loader: digital text or Tesseract OCR]
  L --> E[OpenAI + Instructor]
  E --> V{Pydantic rules}
  V -- invalid, up to MAX_RETRIES --> E
  V -- valid --> G[Grounding check] --> S[(Database)]
  S --> C[CSV]
```

**Stack:** Python 3.12, FastAPI, Pydantic v2, Instructor, OpenAI Responses API, PyMuPDF, Tesseract,
pandas, SQLAlchemy, SQLite or PostgreSQL, pytest.

| Folder | Contents |
|---|---|
| `app/api` | Endpoints and dependencies |
| `app/core` | Settings and JSON logging |
| `app/models` | Invoice, receipt and generic schemas |
| `app/services` | Loading, OCR, extraction, review checks |
| `app/database`, `app/exporters` | Persistence and CSV |
| `scripts`, `tests`, `data` | Tools, tests, local files |

## Setup (Windows PowerShell)
Keep the project outside protected folders such as Documents if Controlled folder access is on.
```powershell
uv venv --python 3.12
.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
winget install UB-Mannheim.TesseractOCR
Copy-Item .env.example .env   # first time only: this overwrites .env
uvicorn app.main:app --reload
```
Swagger UI: http://127.0.0.1:8000/docs. Poppler is not needed.

## Configuration (`.env`)
| Name | Purpose |
|---|---|
| `OPENAI_API_KEY`, `OPENAI_MODEL` | Required for extraction |
| `DATABASE_URL` | Default `sqlite:///./documents.db` |
| `MAX_RETRIES` | Validation retries, default 3 |
| `MAX_FILE_SIZE_MB` | Upload limit, default 10 |
| `TESSERACT_CMD` | Path to `tesseract.exe` if not on PATH |
| `OPENAI_TIMEOUT_SECONDS` | Default 60 |

Restart the server after editing `.env`.

## API
| Method and path | Result |
|---|---|
| `GET /health` | Status and whether OpenAI is configured |
| `POST /documents/upload` | 201 with `document_id` |
| `POST /documents/{id}/extract?document_type=invoice` | Extracted record (`invoice`, `receipt`, `form`, `other`) |
| `GET /documents/{id}` | Stored record |
| `GET /documents/{id}/export/csv` | Zip of two CSVs (invoices) |
| `POST /documents/{id}/export/database` | 201 with `invoice_id` |

```powershell
curl.exe -F "file=@data\input\pdfs\invoice_digital_01.pdf;type=application/pdf" http://127.0.0.1:8000/documents/upload
curl.exe -X POST "http://127.0.0.1:8000/documents/<id>/extract?document_type=invoice"
```
Example extract response (shortened):
```json
{"status": "extracted", "result": {"invoice_number": "INV-12345", "total_amount": "590.00"}, "needs_review": []}
```
Errors: 404 unknown ID, 409 duplicate or not exportable, 413 too large, 415 wrong type,
422 bad file or failed validation, 502 OpenAI, 503 OCR.
In Postman, upload with `form-data`, key `file`, type File.

## Retries
A schema or business-rule failure is sent back to the model with the error, up to `MAX_RETRIES`
after the first attempt. Bad files are not retried. Amounts and invoice numbers not found in the
source text are listed in `needs_review`.

## CSV
Use the export endpoint, or `python scripts\export_demo.py` (no API key). Files go to `data/output/`.

## PostgreSQL
`DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/documents`
The database must exist. Tables are created, not migrated.

## Sample data
`python scripts\generate_sample_data.py` creates 45 synthetic documents with annotations.
Public sources (read each licence before use):
- Invoice templates: https://www.invoiced.com/resources/invoice-templates
- CORD receipts: https://github.com/clovaai/cord
- FUNSD forms: https://guillaumejaume.github.io/FUNSD/
- DocLayNet layouts: https://github.com/DS4SD/DocLayNet

Put downloads in `data/input/pdfs` or `data/input/images`, and for each one add
`data/input/annotations/<name>.json` with `file`, `document_type` and `expected`.

## Testing
`pytest -q` fakes OpenAI. `python scripts\evaluate.py 3` measures accuracy with real, paid calls.

## Docker
```powershell
docker build -t document-extractor .
docker run --env-file .env -e TESSERACT_CMD=/usr/bin/tesseract -e DATABASE_URL=sqlite:////app/data/documents.db -p 127.0.0.1:8000:8000 -v docdata:/app/data document-extractor
```
