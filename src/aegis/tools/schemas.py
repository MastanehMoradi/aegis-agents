from pydantic import BaseModel, ConfigDict, Field


class ToolArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class GetIncidentArguments(ToolArguments):
    incident_id: str = Field(min_length=1, max_length=50)


class GetServiceHealthArguments(ToolArguments):
    service_name: str = Field(min_length=1, max_length=100)


class GetMetricsArguments(ToolArguments):
    service_name: str = Field(min_length=1, max_length=100)


class SearchLogsArguments(ToolArguments):
    service_name: str = Field(min_length=1, max_length=100)
    query: str = Field(min_length=1, max_length=200)


class SearchIncidentHistoryInput(BaseModel):

    incident_id: str = Field(
        description="Unique incident identifier"
    )
