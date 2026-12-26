import re

from pydantic import BaseModel

from app.utils.file_utils import PageContent

CHECKED_FIELDS = ("invoice_number", "total_amount", "subtotal", "tax_amount")


def _squash(text: str) -> str:
    return re.sub(r"[\s,]", "", text).lower()


def find_ungrounded(result: BaseModel, pages: list[PageContent]) -> list[str]:
    """Return fields whose value is not in the source text, for human review."""
    source = _squash(" ".join(page.text for page in pages))
    suspects = []
    for name in CHECKED_FIELDS:
        value = getattr(result, name, None)
        if value is None:
            continue
        text = _squash(str(value))
        short = text.rstrip("0").rstrip(".") if "." in text else text  # 590.00 -> 590
        if text not in source and not re.search(rf"(?<![\d.]){re.escape(short)}(?![\d])", source):
            suspects.append(name)
    return suspects
