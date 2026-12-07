from fastapi import Request

from aegis.api.jobs import JobRunner, JobService
from aegis.bootstrap import Container


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_jobs(request: Request) -> JobService:
    return request.app.state.jobs


def get_runner(request: Request) -> JobRunner:
    return request.app.state.runner
