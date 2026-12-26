import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.core.logger import configure_logging
from app.models.document import DocumentType
from app.services.document_loader import load_document
from app.services.extraction_service import build_client, extract
from app.services.validation_service import find_ungrounded

configure_logging()
settings = get_settings()
pages = load_document(Path(sys.argv[1]))
result = extract(pages, DocumentType.INVOICE, build_client(settings),
                 settings.openai_model, settings.max_retries)
print(result.model_dump_json(indent=2))
print("Needs review:", find_ungrounded(result, pages) or "none")
