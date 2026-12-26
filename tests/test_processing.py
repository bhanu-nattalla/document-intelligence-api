import pymupdf
import pytest
from PIL import Image

from app.services.document_loader import load_document
from app.utils.file_utils import CorruptedFileError, PasswordProtectedError, UnsupportedFileError


def fake_ocr(image):
    return "OCR TEXT"


def make_pdf(path, texts, **save_options):
    with pymupdf.open() as document:
        for text in texts:
            document.new_page().insert_text((72, 72), text)
        document.save(path, **save_options)
    return path


def test_mixed_pdf_uses_ocr_only_where_needed(tmp_path):
    path = make_pdf(tmp_path / "a.pdf", ["Invoice INV-001 total amount 118.00 INR", ""])
    assert [p.method for p in load_document(path, fake_ocr)] == ["digital", "ocr"]


def test_image(tmp_path):
    Image.new("RGB", (200, 100), "white").save(tmp_path / "a.png")
    assert load_document(tmp_path / "a.png", fake_ocr)[0].text == "OCR TEXT"


def test_password_protected_pdf(tmp_path):
    path = make_pdf(tmp_path / "a.pdf", ["x"], encryption=pymupdf.PDF_ENCRYPT_AES_256,
                    owner_pw="owner", user_pw="user")
    with pytest.raises(PasswordProtectedError):
        load_document(path, fake_ocr)


@pytest.mark.parametrize("name, content, error", [
    ("a.pdf", b"%PDF-1.7 broken", CorruptedFileError),
    ("a.png", b"\x89PNG\r\n\x1a\nbroken", CorruptedFileError),
    ("a.txt", b"hello", UnsupportedFileError),
    ("a.pdf", b"not really a pdf", UnsupportedFileError),
])
def test_bad_files(tmp_path, name, content, error):
    (tmp_path / name).write_bytes(content)
    with pytest.raises(error):
        load_document(tmp_path / name, fake_ocr)
