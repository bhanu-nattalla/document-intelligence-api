from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageOps

from app.services import ocr_service
from app.utils.file_utils import CorruptedFileError, PageContent

OCR = Callable[[Image.Image], str]


def preprocess(image: Image.Image) -> Image.Image:
    image = ImageOps.exif_transpose(image)  # fix rotated phone photos
    image = ImageOps.autocontrast(image.convert("L"))
    if image.width < 1000:  # small text reads better when enlarged
        image = image.resize((image.width * 2, image.height * 2), Image.Resampling.LANCZOS)
    return image


def process_image(path: Path, ocr: OCR = ocr_service.extract_text) -> list[PageContent]:
    try:
        with Image.open(path) as source:
            image = preprocess(source)
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise CorruptedFileError("Image is damaged or too large") from exc
    return [PageContent(1, ocr(image), "ocr")]
