from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=10, max_length=6000)


class HealthResponse(BaseModel):
    status: str
    service: str
