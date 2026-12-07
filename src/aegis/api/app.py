"""FastAPI application.

    uvicorn aegis.api.app:app --host 0.0.0.0 --port 8000
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import Depends, FastAPI
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from aegis import __version__
from aegis.api.dependencies import get_container
from aegis.api.jobs import JobRunner, JobService
from aegis.api.routes import approvals, incidents
from aegis.api.schemas import HealthResponse
from aegis.bootstrap import Container, create_container
from aegis.observability.setup import configure_observability
from aegis.settings import Settings


def _attach(app: FastAPI, container: Container) -> None:
    app.state.container = container
    app.state.jobs = JobService()
    app.state.runner = JobRunner(container.workflow, app.state.jobs)


def create_app(
    settings: Settings | None = None,
    *,
    container: Container | None = None,
) -> FastAPI:
    """Pass `container` to reuse a pre-built one (tests); otherwise it is built at startup."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if container is not None:
            _attach(app, container)
            yield
            return

        load_dotenv()
        resolved = settings or Settings.from_env()
        configure_observability(
            environment=resolved.environment,
            console_exporters=resolved.console_telemetry,
            log_level=resolved.log_level,
        )
        resolved.data_dir.mkdir(parents=True, exist_ok=True)

        async with AsyncSqliteSaver.from_conn_string(
            str(resolved.checkpoint_db_path)
        ) as checkpointer:
            built = await create_container(resolved, checkpointer=checkpointer)
            _attach(app, built)
            try:
                yield
            finally:
                await built.aclose()

    app = FastAPI(
        title="Aegis Incident Response API",
        description="Multi-agent incident investigation with human-approved remediation.",
        version=__version__,
        lifespan=lifespan,
    )
    app.include_router(incidents.router)
    app.include_router(approvals.router)

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    async def health(container: Container = Depends(get_container)):
        return HealthResponse(
            status="ok",
            version=__version__,
            offline=container.settings.offline,
            tools=len(container.tools.list()),
            llm_profiles=len(container.router.registry) if container.router else 0,
        )

    return app


app = create_app()
