from pathlib import Path

import pytest

from aegis.bootstrap import build_container
from aegis.security.context import ExecutionContext
from aegis.settings import PROJECT_ROOT, Settings

TENANT = "default"


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        offline=True,
        environment="test",
        config_dir=PROJECT_ROOT / "config",
        prompts_dir=PROJECT_ROOT / "prompts",
        data_dir=tmp_path,
    )


@pytest.fixture
async def container(settings: Settings):
    container = build_container(settings)
    yield container
    await container.aclose()


@pytest.fixture
def operator() -> ExecutionContext:
    return ExecutionContext(
        tenant_id=TENANT,
        user_id="alice",
        roles=frozenset({"incident_operator"}),
    )


@pytest.fixture
def decide(container):
    """Record an approval decision as a reviewer other than the requester."""

    def _decide(approval_id: str, approved: bool = True):
        return container.approvals.decide(
            approval_id=approval_id,
            tenant_id=TENANT,
            reviewer_id="bob",
            reviewer_roles=frozenset({"incident_approver"}),
            approved=approved,
        )

    return _decide
