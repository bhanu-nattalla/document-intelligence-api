from pathlib import Path

import pymupdf
from PIL import Image

from app.services import ocr_service
from app.services.image_processor import OCR, preprocess
from app.utils.file_utils import CorruptedFileError, PageContent, PasswordProtectedError

MIN_TEXT_CHARS = 30
MAX_PAGES = 50


def process_pdf(path: Path, ocr: OCR = ocr_service.extract_text) -> list[PageContent]:
    try:
        document = pymupdf.open(path)
    except pymupdf.FileDataError as exc:
        raise CorruptedFileError("PDF cannot be opened") from exc
    with document:
        if document.needs_pass:
            raise PasswordProtectedError("PDF is password protected")
        if not 0 < document.page_count <= MAX_PAGES:
            raise CorruptedFileError(f"PDF must have 1 to {MAX_PAGES} pages")
        pages = []
        for number, page in enumerate(document, start=1):
            text = page.get_text(sort=True).strip()
            if len(text) >= MIN_TEXT_CHARS:
                pages.append(PageContent(number, text, "digital"))
                continue
            pixmap = page.get_pixmap(dpi=300, colorspace=pymupdf.csRGB)
            image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
            pages.append(PageContent(number, ocr(preprocess(image)), "ocr"))
        return pages
