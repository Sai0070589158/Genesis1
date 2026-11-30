from typing import Literal

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=10, max_length=6000)


class HealthResponse(BaseModel):
    status: str
    service: str


class PagePlan(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    purpose: str = Field(min_length=8, max_length=240)
    sections: list[str] = Field(min_length=2, max_length=10)


class DesignDirection(BaseModel):
    visual_style: str = Field(min_length=3, max_length=120)
    color_palette: list[str] = Field(min_length=3, max_length=7)
    typography: str = Field(min_length=3, max_length=120)
    layout_description: str = Field(min_length=8, max_length=300)
    motion_and_interactions: list[str] = Field(min_length=2, max_length=8)


class WebsitePlan(BaseModel):
    project_name: str = Field(min_length=2, max_length=60)
    site_type: str = Field(min_length=3, max_length=80)
    tagline: str = Field(min_length=5, max_length=120)
    summary: str = Field(min_length=20, max_length=500)
    target_audience: str = Field(min_length=5, max_length=240)
    content_tone: str = Field(min_length=3, max_length=100)
    pages: list[PagePlan] = Field(min_length=1, max_length=8)
    key_features: list[str] = Field(min_length=3, max_length=12)
    design_direction: DesignDirection
    responsive_requirements: list[str] = Field(min_length=2, max_length=8)


class PlanResponse(BaseModel):
    status: Literal["planned"] = "planned"
    model: str
    plan: WebsitePlan

class CodeGenerationRequest(BaseModel):
    prompt: str = Field(min_length=20, max_length=6000)
    plan: WebsitePlan


class GeneratedFile(BaseModel):
    path: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1, max_length=50000)


class GeneratedFilesPayload(BaseModel):
    files: list[GeneratedFile] = Field(min_length=6, max_length=8)


class GeneratedProjectResponse(BaseModel):
    status: Literal["generated"] = "generated"
    model: str
    project_id: str
    project_name: str
    files: list[GeneratedFile]

