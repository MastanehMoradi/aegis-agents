from aegis.api.main import create_app
from aegis.main import build_workflow

# Import your EXISTING workflow builder here.
# Example only:
# from aegis.workflow.builder import build_workflow

# Use your actual workflow construction code.
workflow = build_workflow()

app = create_app(workflow)


from contextlib import asynccontextmanager
from fastapi import FastAPI
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from contextlib import asynccontextmanager
from fastapi import FastAPI
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from aegis.api.main import create_app
from aegis.main import build_workflow


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncSqliteSaver.from_conn_string("data/aegis_checkpoints.db") as checkpointer:
        workflow = build_workflow(checkpointer=checkpointer)
        app.state.workflow = workflow
        app.state.job_runner.workflow = workflow
        yield


app = create_app(lifespan=lifespan)