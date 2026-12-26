import json

import httpx
import instructor
import openai
import pytest

from app.models.document import DocumentType
from app.models.invoice import Invoice
from app.services.extraction_service import ExtractionValidationError, extract
from app.services.validation_service import find_ungrounded
from app.utils.file_utils import PageContent
from tests.test_models import VALID

PAGES = [PageContent(1, "Invoice INV-001 Subtotal 100.00 Tax 18 Total 118.00", "digital")]
BAD = VALID | {"total_amount": "999.00"}


def scripted_client(replies, requests):
    def handler(request):
        requests.append(request.content.decode())
        arguments = replies[min(len(requests), len(replies)) - 1]
        call = {"type": "function_call", "id": "fc_1", "call_id": "c1", "name": "Invoice",
                "arguments": json.dumps(arguments), "status": "completed"}
        return httpx.Response(200, json={
            "id": "r", "object": "response", "created_at": 0, "model": "test", "status": "completed",
            "parallel_tool_calls": False, "tool_choice": "auto", "tools": [], "output": [call]})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = openai.OpenAI(api_key="test", max_retries=0, http_client=http)
    return instructor.from_openai(client, mode=instructor.Mode.RESPONSES_TOOLS)


def test_error_is_sent_back_and_corrected():
    requests = []
    result = extract(PAGES, DocumentType.INVOICE, scripted_client([BAD, VALID], requests), "test", 3)
    assert str(result.total_amount) == "118.00"
    assert len(requests) == 2
    assert "subtotal + tax_amount" in requests[1]


def test_retries_are_limited():
    requests = []
    with pytest.raises(ExtractionValidationError):
        extract(PAGES, DocumentType.INVOICE, scripted_client([BAD], requests), "test", 2)
    assert len(requests) == 3


def test_invented_value_is_flagged():
    invented = Invoice.model_validate(VALID | {"invoice_number": "INV-999"})
    assert find_ungrounded(invented, PAGES) == ["invoice_number"]
    assert find_ungrounded(Invoice.model_validate(VALID), PAGES) == []
