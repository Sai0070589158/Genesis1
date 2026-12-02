import re
from typing import Literal

from pydantic import BaseModel, Field


BASE_GENERATED_FILES = {
    "package.json",
    "index.html",
    "vite.config.js",
    "src/main.jsx",
    "src/App.jsx",
    "src/styles.css",
    "README.md",
}
SOURCE_FILE_PATH_RE = re.compile(
    r"^src/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9][A-Za-z0-9_.-]*\.(?:jsx|js|css|json|svg)$"
)


def normalize_generated_file_path(path: str) -> str | None:
    """Normalize a generated path and allow only safe Vite project files."""
    if not isinstance(path, str):
        return None

    normalized = path.strip().replace("\\", "/")
    if normalized in BASE_GENERATED_FILES:
        return normalized
    if len(normalized) > 120 or not SOURCE_FILE_PATH_RE.fullmatch(normalized):
        return None

    parts = normalized.split("/")
    if (
        len(parts) > 6
        or any(part.startswith(".") for part in parts)
        or any(part.lower() in {"node_modules", "dist"} for part in parts)
    ):
        return None

    return normalized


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
    files: list[GeneratedFile] = Field(min_length=6, max_length=20)


class GeneratedProjectResponse(BaseModel):
    status: Literal["generated"] = "generated"
    model: str
    project_id: str
    project_name: str
    files: list[GeneratedFile]



class PublishProjectRequest(BaseModel):
    project_name: str = Field(min_length=2, max_length=60)


class PublishedProjectResponse(BaseModel):
    status: Literal["queued"] = "queued"
    owner: str
    repository_name: str
    repository_url: str
    website_url: str
    actions_url: str
    workflow_path: str
    commit_sha: str



class ProjectActivity(BaseModel):
    event_type: Literal[
        "created", "opened", "renamed", "build_succeeded",
        "build_failed", "publish_queued", "publish_failed", "file_updated",
        "text_replaced"
    ]
    message: str
    occurred_at: str


class ProjectSummary(BaseModel):
    project_id: str
    project_name: str
    created_at: str
    updated_at: str
    build_ready: bool
    published: bool
    website_url: str | None = None
    repository_url: str | None = None
    published_outdated: bool = False
    activity: list[ProjectActivity] = Field(default_factory=list)


class ProjectListResponse(BaseModel):
    projects: list[ProjectSummary]


class ProjectDetailResponse(BaseModel):
    project_id: str
    project_name: str
    prompt: str = ""
    plan: WebsitePlan | None = None
    created_at: str
    updated_at: str
    build_ready: bool
    published_project: dict | None = None
    published_outdated: bool = False
    activity: list[ProjectActivity] = Field(default_factory=list)
    files: list[GeneratedFile]


class UpdateProjectRequest(BaseModel):
    project_name: str = Field(min_length=2, max_length=60)


class UpdateProjectResponse(BaseModel):
    project_id: str
    project_name: str
    updated_at: str


class UpdateProjectFileRequest(BaseModel):
    file_path: str = Field(min_length=1, max_length=120)
    content: str = Field(max_length=50_000)


class UpdateProjectFileResponse(BaseModel):
    project_id: str
    file_path: str
    updated_at: str
    build_ready: bool
    published_outdated: bool


class ReplaceProjectTextRequest(BaseModel):
    find_text: str = Field(min_length=1, max_length=300)
    replace_text: str = Field(max_length=1_000)


class ReplaceProjectTextResponse(BaseModel):
    project_id: str
    replacements: int
    files_changed: int
    updated_at: str
    build_ready: bool
    published_outdated: bool
    files: list[GeneratedFile] = Field(default_factory=list)
