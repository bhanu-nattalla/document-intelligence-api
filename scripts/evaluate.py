"""Field-level accuracy against the annotations. Makes real, paid API calls."""
import json
import sys
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.models.document import DocumentType
from app.services.document_loader import load_document
from app.services.extraction_service import LLMAPIError, build_client, extract


def normalise(value: object) -> object:
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return " ".join(str(value).lower().split())


def flatten(data: object, prefix: str = "") -> dict[str, object]:
    if isinstance(data, dict):
        return {k: v for key, item in data.items() for k, v in flatten(item, f"{prefix}{key}.").items()}
    if isinstance(data, list):
        return {k: v for n, item in enumerate(data) for k, v in flatten(item, f"{prefix}{n}.").items()}
    return {prefix.rstrip("."): data}


def compare(expected: dict, actual: dict) -> dict[str, str]:
    """Return {field: 'correct' | 'missing' | 'wrong'}."""
    found = flatten(actual)
    return {key: "missing" if found.get(key) is None
            else "correct" if normalise(found[key]) == normalise(value) else "wrong"
            for key, value in flatten(expected).items()}


def main(limit: int) -> None:
    settings = get_settings()
    client = build_client(settings)
    totals: Counter = Counter()
    for path in sorted(Path("data/input/annotations").glob("*.json"))[:limit]:
        case = json.loads(path.read_text())
        try:
            pages = load_document(Path("data/input") / case["file"])
            result = extract(pages, DocumentType(case["document_type"]), client,
                             settings.openai_model, settings.max_retries).model_dump(mode="json")
        except LLMAPIError:
            raise  # a key or network problem would fail every document
        except Exception as exc:
            print(f"{path.stem}: failed ({type(exc).__name__})")
            result = {}
        outcome = compare(case["expected"], result)
        totals.update(outcome.values())
        if bad := {k: v for k, v in outcome.items() if v != "correct"}:
            print(f"{path.stem}: {bad}")
    count = sum(totals.values())
    print(f"Accuracy: {totals['correct']}/{count}" if count else "No annotations found", dict(totals))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 45)
