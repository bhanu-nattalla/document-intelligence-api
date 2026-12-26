from pathlib import Path

import instructor
from fastapi import Depends

from app.core.config import Settings, get_settings
from app.database.connection import get_session_factory
from app.database.repository import DocumentStore
from app.services.extraction_service import build_client


def get_store(settings: Settings = Depends(get_settings)) -> DocumentStore:
    return DocumentStore(Path("data/processed"), get_session_factory(settings.database_url))


def get_client(settings: Settings = Depends(get_settings)) -> instructor.Instructor:
    return build_client(settings)


def get_output_dir() -> Path:
    return Path("data/output")
