import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.core.config import Settings, get_settings
from app.core.logger import configure_logging
from app.services.extraction_service import ExtractionError, LLMAPIError
from app.utils.file_utils import DocumentError, OCRError, UnsupportedFileError

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    logger.info("application started")
    yield
    logger.info("application stopped")


app = FastAPI(title="Invoice & Receipt Data Extractor", version="0.1.0", lifespan=lifespan)
app.include_router(router)

# The most specific class wins.
STATUS_CODES = {UnsupportedFileError: 415, DocumentError: 422, ExtractionError: 422,
                LLMAPIError: 502, OCRError: 503}


async def handle_error(request: Request, exc: Exception) -> JSONResponse:
    code = next(STATUS_CODES[c] for c in type(exc).__mro__ if c in STATUS_CODES)
    logger.warning(f"request failed: {type(exc).__name__}")
    return JSONResponse(status_code=code, content={"error": type(exc).__name__, "detail": str(exc)})


for error_class in STATUS_CODES:
    app.add_exception_handler(error_class, handle_error)


@app.get("/health")
async def health(settings: Settings = Depends(get_settings)) -> dict[str, str | bool]:
    return {"status": "ok", "openai_configured": settings.openai_api_key is not None
            and bool(settings.openai_model)}


async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    # Type only: messages and tracebacks could contain document data.
    logger.error(f"unexpected error: {type(exc).__name__}")
    return JSONResponse(status_code=500, content={"error": "InternalError", "detail": "Unexpected server error"})


app.add_exception_handler(Exception, handle_unexpected)
