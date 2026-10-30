import pytest
from pydantic import ValidationError

from src.aegis.tools.schemas import (
    SearchRunbooksArguments,
)


def test_search_runbooks_rejects_extra_fields():
    with pytest.raises(ValidationError):
        SearchRunbooksArguments.model_validate({
            "query": "database pool exhaustion",
            "service_name": "payment-service",
            "delete_index": True,
        })


def test_search_runbooks_rejects_short_query():
    with pytest.raises(ValidationError):
        SearchRunbooksArguments.model_validate({
            "query": "db",
            "service_name": "payment-service",
        })