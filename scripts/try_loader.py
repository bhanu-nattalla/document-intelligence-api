import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.document_loader import load_document

for page in load_document(Path(sys.argv[1])):
    print(f"--- page {page.page_number} ({page.method}) ---\n{page.text}")
