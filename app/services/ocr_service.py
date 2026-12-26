import pytesseract
from PIL import Image

from app.core.config import get_settings
from app.utils.file_utils import OCRError


def extract_text(image: Image.Image) -> str:
    if command := get_settings().tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = command
    try:
        return pytesseract.image_to_string(image, timeout=60).strip()
    except pytesseract.TesseractNotFoundError as exc:
        raise OCRError("Tesseract not found. Install it or set TESSERACT_CMD.") from exc
    except RuntimeError as exc:  # engine failure or timeout
        raise OCRError("OCR failed or timed out") from exc
