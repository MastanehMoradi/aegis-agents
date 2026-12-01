from fastapi import Request


def get_workflow(request: Request):
    return request.app.state.workflow


def get_incident_store(request: Request):
    return request.app.state.incident_store