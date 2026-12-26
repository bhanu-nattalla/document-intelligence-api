"""45 synthetic documents plus expected JSON. All names and amounts are made up."""
import json
import random
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pymupdf

ROOT = Path("data/input")
VENDORS = ["Acme Supplies", "Blue Lotus Traders", "Deccan Office Mart", "Nimbus Tech", "Green Leaf Stores"]
ITEMS = ["Office Chair", "Notebook", "USB Cable", "Desk Lamp", "Printer Paper", "Keyboard"]


def amount(value: Decimal) -> str:
    return f"{value:.2f}"


def make(kind: str, i: int) -> tuple[str, dict]:
    rng = random.Random(f"{kind}-{i}")
    day = date(2026, 1, 1) + timedelta(days=rng.randrange(330))
    vendor = rng.choice(VENDORS)
    if kind == "form":
        title = rng.choice(["Leave Request Form", "Vendor Registration Form"])
        return f"{title}\nName: Test Person {i}\nDate: {day}\nDepartment: Finance", {"title": title}
    lines, rows, subtotal = [], [], Decimal(0)
    for name in rng.sample(ITEMS, rng.randint(1, 4)):
        qty, price = rng.randint(1, 5), Decimal(rng.randrange(50, 900))
        subtotal += qty * price
        lines.append(f"{name}  Qty {qty}  Price {amount(price)}  Amount {amount(qty * price)}")
        rows.append({"description": name, "quantity": str(qty), "unit_price": amount(price),
                     "total_price": amount(qty * price)})
    tax = (subtotal * rng.choice([Decimal("0.05"), Decimal("0.12"), Decimal("0.18")])).quantize(Decimal("0.01"))
    totals = [f"Subtotal: {amount(subtotal)}", f"Tax: {amount(tax)}", f"Total: {amount(subtotal + tax)} INR"]
    expected = {"currency": "INR", "subtotal": amount(subtotal), "tax_amount": amount(tax),
                "total_amount": amount(subtotal + tax), "line_items": rows}
    if kind == "receipt":
        expected |= {"merchant_name": vendor, "receipt_date": str(day)}
        return "\n".join([vendor, f"Date: {day}", *lines, *totals]), expected
    number = f"INV-{rng.randrange(10000, 99999)}"
    expected |= {"invoice_number": number, "invoice_date": str(day), "vendor_name": vendor}
    head = [vendor, "INVOICE", f"Invoice Number: {number}", f"Invoice Date: {day}"]
    if i % 2:  # second layout: invoice details first
        head = ["TAX INVOICE", f"No. {number}    Dated {day}", f"Sold by: {vendor}"]
    return "\n".join([*head, *lines, *totals]), expected


def write(name: str, text: str, form: str) -> str:
    page_doc = pymupdf.open()
    page = page_doc.new_page(width=360 if name.startswith("receipt") else 595)
    page.insert_text((30, 60), text, fontsize=11)
    pix = page.get_pixmap(dpi=150, colorspace=pymupdf.csGRAY)
    if form == "image":
        file = f"images/{name}.png"
        pix.save(ROOT / file)
    else:
        file = f"pdfs/{name}.pdf"
        if form == "scanned":
            page_doc = pymupdf.open()
            page_doc.new_page().insert_image(page.rect, pixmap=pix)
        page_doc.save(ROOT / file, deflate=True)
    return file


if __name__ == "__main__":
    for folder in ("pdfs", "images", "annotations"):
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    plan = [("invoice_digital", "invoice", "digital", 10), ("invoice_scanned", "invoice", "scanned", 10),
            ("invoice_image", "invoice", "image", 10), ("receipt", "receipt", "image", 10),
            ("form", "form", "scanned", 5)]
    for prefix, kind, form, count in plan:
        for i in range(1, count + 1):
            name = f"{prefix}_{i:02}"
            text, expected = make(kind, i)
            annotation = {"file": write(name, text, form), "document_type": kind, "expected": expected}
            (ROOT / "annotations" / f"{name}.json").write_text(json.dumps(annotation, indent=2))
    print("Created 45 documents")
