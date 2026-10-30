from pydantic import BaseModel, Field


class GetIncidentArguments(BaseModel):
    incident_id: str = Field(
        min_length=1,
        max_length=50,
    )


class GetServiceHealthArguments(BaseModel):
    service_name: str = Field(
        min_length=1,
        max_length=100,
    )


class SearchLogsArguments(BaseModel):
    service_name: str = Field(
        min_length=1,
        max_length=100,
    )

    level: str = Field(
        min_length=1,
        max_length=20,
    )


class GetMetricsArguments(BaseModel):
    service_name: str = Field(
        min_length=1,
        max_length=100,
    )


class SearchRunbooksArguments(BaseModel):
    model_config = {"extra": "forbid"}
    query: str = Field(min_length=3, max_length=500)
    service_name: str = Field(min_length=1, max_length=100)


class SearchIncidentMemoryArguments(BaseModel):
    model_config = {"extra": "forbid"}

    service_name: str = Field(
        min_length=1,
        max_length=100,
    )