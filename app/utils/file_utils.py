from dataclasses import dataclass
from pathlib import Path


class DocumentError(Exception):
    """Permanent file problem: retrying will not help."""


class UnsupportedFileError(DocumentError): ...
class CorruptedFileError(DocumentError): ...
class PasswordProtectedError(DocumentError): ...


class OCRError(Exception):
    """OCR engine missing, failed or timed out."""


@dataclass(frozen=True)
class PageContent:
    page_number: int
    text: str
    method: str  # "digital" or "ocr"


SIGNATURES = {".pdf": b"%PDF-", ".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}


def detect_file_type(path: Path) -> str:
    """Check the extension AND the first bytes, so a renamed file is rejected."""
    suffix = path.suffix.lower()
    if suffix not in SIGNATURES:
        raise UnsupportedFileError(f"Unsupported file type: {suffix or 'no extension'}")
    with path.open("rb") as file:
        header = file.read(8)
    if not header.startswith(SIGNATURES[suffix]):
        raise UnsupportedFileError(f"File content does not match {suffix}")
    return "pdf" if suffix == ".pdf" else "image"
