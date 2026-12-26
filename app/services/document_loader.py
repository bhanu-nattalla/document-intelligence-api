from pathlib import Path

from app.services import ocr_service
from app.services.image_processor import OCR, process_image
from app.services.pdf_processor import process_pdf
from app.utils.file_utils import PageContent, detect_file_type


def load_document(path: Path, ocr: OCR = ocr_service.extract_text) -> list[PageContent]:
    processor = process_pdf if detect_file_type(path) == "pdf" else process_image
    return processor(path, ocr)
