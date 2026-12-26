import json
import logging
import sys
from contextvars import ContextVar
from datetime import datetime, timezone

document_id_var: ContextVar[str | None] = ContextVar("document_id", default=None)
CONTEXT_FIELDS = ("document_id", "file_type", "status", "attempt", "duration_ms")


class JsonFormatter(logging.Formatter):
    """One JSON object per line, so log tools can filter by field."""

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if document_id := document_id_var.get():
            entry["document_id"] = document_id
        entry |= {k: getattr(record, k) for k in CONTEXT_FIELDS if hasattr(record, k)}
        return json.dumps(entry)


def configure_logging(level: int = logging.INFO) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=level, handlers=[handler], force=True)
