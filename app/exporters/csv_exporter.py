from pathlib import Path

import pandas as pd

from app.database.repository import DocumentRecord

INVOICE_COLUMNS = ["document_id", "invoice_number", "invoice_date", "due_date", "vendor_name",
                   "vendor_address", "customer_name", "customer_address", "currency", "subtotal",
                   "tax_amount", "total_amount", "payment_status", "needs_review"]
LINE_COLUMNS = ["document_id", "line_number", "description", "quantity", "unit_price", "total_price"]


def _safe(value: object) -> object:
    """Stop spreadsheets running document text as a formula (CSV injection)."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def _write(rows: list[dict], columns: list[str], path: Path) -> None:
    safe_rows = [[_safe(row.get(column)) for column in columns] for row in rows]
    # dtype=object keeps decimal strings such as "118.00" exactly as they are.
    pd.DataFrame(safe_rows, columns=columns, dtype=object).to_csv(path, index=False, encoding="utf-8-sig")


def export_invoices(records: list[DocumentRecord], folder: Path) -> list[Path]:
    invoices, lines = [], []
    for record in records:
        document_id = str(record.document_id)
        invoices.append(record.result | {"document_id": document_id,
                                         "needs_review": ";".join(record.needs_review)})
        for number, item in enumerate(record.result["line_items"], start=1):
            lines.append(item | {"document_id": document_id, "line_number": number})
    folder.mkdir(parents=True, exist_ok=True)
    paths = [folder / "invoices.csv", folder / "line_items.csv"]
    _write(invoices, INVOICE_COLUMNS, paths[0])
    _write(lines, LINE_COLUMNS, paths[1])
    return paths
