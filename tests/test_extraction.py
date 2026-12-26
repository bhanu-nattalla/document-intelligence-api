import json

import httpx
import instructor
import openai
import pytest

from app.models.document import DocumentType
from app.services.extraction_service import (
    ExtractionValidationError, LLMAPIError, extract)
from app.utils.file_utils import PageContent
from tests.test_models import VALID

PAGES = [PageContent(1, "Invoice INV-001", "digital")]


def fake_client(status, arguments=None):
    """Real OpenAI + Instructor code; only the network is faked."""
    body = {"id": "resp_1", "object": "response", "created_at": 0, "model": "test",
            "status": "completed", "parallel_tool_calls": False, "tool_choice": "auto", "tools": [],
            "output": [{"type": "function_call", "id": "fc_1", "call_id": "c1", "name": "Invoice",
                        "arguments": json.dumps(arguments), "status": "completed"}]}
    transport = httpx.MockTransport(lambda request: httpx.Response(status, json=body))
    client = openai.OpenAI(api_key="test", max_retries=0, http_client=httpx.Client(transport=transport))
    return instructor.from_openai(client, mode=instructor.Mode.RESPONSES_TOOLS)


def run(client):
    return extract(PAGES, DocumentType.INVOICE, client, "test")


def test_success():
    assert run(fake_client(200, VALID)).invoice_number == "INV-001"


def test_validation_failure():
    with pytest.raises(ExtractionValidationError):
        run(fake_client(200, VALID | {"total_amount": "999.00"}))


def test_api_failure():
    with pytest.raises(LLMAPIError):
        run(fake_client(401))
