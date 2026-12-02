import asyncio
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from app.agents.code_generator import create_react_project
from app.agents.planner import (
    PlannerAuthenticationError,
    PlannerModelUnavailableError,
    PlannerNotConfiguredError,
    PlannerRateLimitError,
    PlannerResponseError,
    PlannerUpstreamError,
    create_website_plan,
)
from app.config import get_settings
from app.auth import get_current_user
from app.schemas import (
    CodeGenerationRequest,
    GeneratedProjectResponse,
    GenerateRequest,
    HealthResponse,
    PlanResponse,
    PublishProjectRequest,
    PublishedProjectResponse,
    ProjectDetailResponse,
    ProjectListResponse,
    UpdateProjectRequest,
    UpdateProjectResponse,
    UpdateProjectFileRequest,
    UpdateProjectFileResponse,
    ReplaceProjectTextRequest,
    ReplaceProjectTextResponse,
)
from app.services.project_store import (
    ProjectNotFoundError,
    assert_project_owner,
    delete_generated_project,
    get_generated_project,
    get_project_directory,
    list_generated_projects,
    rename_generated_project,
    record_project_activity,
    save_generated_project,
    set_project_published,
    update_generated_project_file,
    replace_project_text,
)
from app.services.github_publish import GitHubPublishError, publish_project
from app.services.build_service import (
    BuildEnvironmentError,
    BuildFailedError,
    BuildInputError,
    build_generated_project,
)

logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title="GENESIS API",
    description="AI-powered website generation and deployment platform",
    version="2.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/healthz", response_model=HealthResponse)
async def healthz():
    return HealthResponse(status="ok", service="genesis-api")


@app.get("/api/status")
async def api_status():
    return {
        "service": "genesis-api",
        "groq_configured": bool(settings.groq_api_key.strip()),
        "github_configured": bool(settings.github_token.strip()),
        "model": settings.groq_model,
    }


@app.post("/api/plan", response_model=PlanResponse)
async def plan_website(
    request: GenerateRequest,
    current_user: dict = Depends(get_current_user),
):
    """Turn a natural-language website brief into a validated website plan."""
    try:
        plan = await asyncio.to_thread(create_website_plan, request.prompt)
        return PlanResponse(status="planned", model=settings.groq_model, plan=plan)
    except PlannerNotConfiguredError as exc:
        raise HTTPException(
            status_code=503,
            detail="Groq is not configured. Add GROQ_API_KEY to backend/.env and restart the API.",
        ) from exc
    except PlannerRateLimitError as exc:
        raise HTTPException(
            status_code=429,
            detail="Groq rate limit reached. Please wait briefly and try again.",
        ) from exc
    except PlannerAuthenticationError as exc:
        raise HTTPException(
            status_code=502,
            detail="Groq rejected the configured API key. Check GROQ_API_KEY in backend/.env.",
        ) from exc
    except PlannerModelUnavailableError as exc:
        logger.error("Configured Groq model is unavailable: %s", settings.groq_model)
        raise HTTPException(
            status_code=503,
            detail=(
                f"Groq model '{settings.groq_model}' is unavailable for this API key. "
                "Set GROQ_MODEL=openai/gpt-oss-120b in backend/.env and restart the API."
            ),
        ) from exc
    except PlannerResponseError as exc:
        logger.warning("Groq website-plan validation failed: %s", exc)
        raise HTTPException(
            status_code=502,
            detail="The AI response could not be converted into a website plan. Please try again.",
        ) from exc
    except PlannerUpstreamError as exc:
        logger.exception("Groq planning request failed.")
        raise HTTPException(
            status_code=502,
            detail="The AI planning service is temporarily unavailable. Please try again.",
        ) from exc


@app.post("/api/generate", response_model=GeneratedProjectResponse)
async def generate_website(
    request: CodeGenerationRequest,
    current_user: dict = Depends(get_current_user),
):
    """Generate a complete React + Vite project from a brief and approved plan."""
    try:
        files = await asyncio.to_thread(
            create_react_project,
            request.prompt,
            request.plan,
        )
    except PlannerNotConfiguredError as exc:
        raise HTTPException(
            status_code=503,
            detail="Groq is not configured. Add GROQ_API_KEY to backend/.env and restart the API.",
        ) from exc
    except PlannerRateLimitError as exc:
        logger.warning("Groq code-generation rate limit: %s", exc)
        raise HTTPException(
            status_code=429,
            detail=str(exc),
        ) from exc
    except PlannerAuthenticationError as exc:
        raise HTTPException(
            status_code=502,
            detail="Groq rejected the configured API key. Check GROQ_API_KEY in backend/.env.",
        ) from exc
    except PlannerModelUnavailableError as exc:
        logger.error("Configured Groq model is unavailable: %s", settings.groq_model)
        raise HTTPException(
            status_code=503,
            detail=f"Groq model '{settings.groq_model}' is unavailable for this API key.",
        ) from exc
    except PlannerResponseError as exc:
        logger.warning("Groq returned invalid generated project files: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except PlannerUpstreamError as exc:
        logger.exception("Groq code-generation request failed.")
        raise HTTPException(
            status_code=502,
            detail="The AI code-generation service is temporarily unavailable. Please try again.",
        ) from exc

    try:
        project_id = await asyncio.to_thread(
            save_generated_project,
            files,
            request.plan.project_name,
            request.prompt,
            request.plan.model_dump(mode="json"),
            current_user["id"],
        )
    except (OSError, ValueError) as exc:
        logger.exception("Could not safely save generated project files.")
        raise HTTPException(
            status_code=500,
            detail="The generated project could not be saved. Please retry.",
        ) from exc

    return GeneratedProjectResponse(
        status="generated",
        model=settings.groq_model,
        project_id=project_id,
        project_name=request.plan.project_name,
        files=files,
    )

@app.get("/api/projects", response_model=ProjectListResponse)
async def list_projects(current_user: dict = Depends(get_current_user)):
    """List saved generated websites owned by the authenticated user."""
    try:
        projects = await asyncio.to_thread(list_generated_projects, current_user["id"])
        return ProjectListResponse(projects=projects)
    except (OSError, ValueError) as exc:
        logger.exception("Could not list generated projects.")
        raise HTTPException(status_code=500, detail="Saved projects could not be loaded.") from exc


@app.get("/api/projects/{project_id}", response_model=ProjectDetailResponse)
async def open_project(project_id: str, current_user: dict = Depends(get_current_user)):
    """Load a saved project's plan and source files into the build workspace."""
    try:
        await asyncio.to_thread(assert_project_owner, project_id, current_user["id"])
        await asyncio.to_thread(
            record_project_activity, project_id, "opened", "Project opened"
        )
        project = await asyncio.to_thread(get_generated_project, project_id, current_user["id"])
        return ProjectDetailResponse(**project)
    except (ValueError, ProjectNotFoundError) as exc:
        raise HTTPException(status_code=404, detail="The selected project was not found.") from exc
    except OSError as exc:
        logger.exception("Could not open generated project %s.", project_id)
        raise HTTPException(status_code=500, detail="The selected project could not be opened.") from exc


@app.patch("/api/projects/{project_id}", response_model=UpdateProjectResponse)
async def update_project(
    project_id: str,
    request: UpdateProjectRequest,
    current_user: dict = Depends(get_current_user),
):
    """Rename a saved project without changing its source code."""
    try:
        await asyncio.to_thread(assert_project_owner, project_id, current_user["id"])
        result = await asyncio.to_thread(
            rename_generated_project,
            project_id,
            request.project_name,
        )
        return UpdateProjectResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail="The selected project was not found.") from exc
    except OSError as exc:
        logger.exception("Could not rename generated project %s.", project_id)
        raise HTTPException(status_code=500, detail="The project could not be renamed.") from exc


@app.put(
    "/api/projects/{project_id}/file",
    response_model=UpdateProjectFileResponse,
)
async def update_project_file(
    project_id: str,
    request: UpdateProjectFileRequest,
    current_user: dict = Depends(get_current_user),
):
    """Save an edited source file locally; this route does not call Groq."""
    try:
        await asyncio.to_thread(assert_project_owner, project_id, current_user["id"])
        result = await asyncio.to_thread(
            update_generated_project_file,
            project_id,
            request.file_path,
            request.content,
        )
        return UpdateProjectFileResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail="The selected project was not found.") from exc
    except OSError as exc:
        logger.exception(
            "Could not update source file %s for project %s.",
            request.file_path,
            project_id,
        )
        raise HTTPException(status_code=500, detail="The source file could not be saved.") from exc


@app.put(
    "/api/projects/{project_id}/text",
    response_model=ReplaceProjectTextResponse,
)
async def replace_website_text(
    project_id: str,
    request: ReplaceProjectTextRequest,
    current_user: dict = Depends(get_current_user),
):
    """Replace exact visible text in saved website source without calling Groq."""
    try:
        await asyncio.to_thread(assert_project_owner, project_id, current_user["id"])
        result = await asyncio.to_thread(
            replace_project_text,
            project_id,
            request.find_text,
            request.replace_text,
        )
        return ReplaceProjectTextResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ProjectNotFoundError as exc:
        raise HTTPException(status_code=404, detail="The selected project was not found.") from exc
    except OSError as exc:
        logger.exception("Could not replace website text for project %s.", project_id)
        raise HTTPException(status_code=500, detail="Website text could not be updated.") from exc


@app.delete("/api/projects/{project_id}")
async def remove_project(project_id: str, current_user: dict = Depends(get_current_user)):
    """Delete the selected saved project and its local build files."""
    try:
        await asyncio.to_thread(assert_project_owner, project_id, current_user["id"])
        await asyncio.to_thread(delete_generated_project, project_id)
        return {"status": "deleted", "project_id": project_id}
    except (ValueError, ProjectNotFoundError) as exc:
        raise HTTPException(status_code=404, detail="The selected project was not found.") from exc
    except OSError as exc:
        logger.exception("Could not delete generated project %s.", project_id)
        raise HTTPException(status_code=500, detail="The project could not be deleted.") from exc


@app.post(
    "/api/projects/{project_id}/publish",
    response_model=PublishedProjectResponse,
)
async def publish_generated_project(
    project_id: str,
    request: PublishProjectRequest,
    current_user: dict = Depends(get_current_user),
):
    """Create a GitHub repository and queue a GitHub Pages deployment."""
    try:
        await asyncio.to_thread(assert_project_owner, project_id, current_user["id"])
        result = await asyncio.to_thread(
            publish_project,
            project_id,
            request.project_name,
            settings.github_token,
            settings.github_default_visibility,
        )
        await asyncio.to_thread(set_project_published, project_id, result)
        return PublishedProjectResponse(**result)
    except GitHubPublishError as exc:
        await _record_activity_safely(
            project_id, "publish_failed", "GitHub Pages publishing failed"
        )
        logger.warning("GitHub publishing failed for project %s: %s", project_id, exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc


async def _record_activity_safely(
    project_id: str,
    event_type: str,
    message: str,
    *,
    update_timestamp: bool = False,
) -> None:
    try:
        await asyncio.to_thread(
            record_project_activity,
            project_id,
            event_type,
            message,
            update_timestamp=update_timestamp,
        )
    except (OSError, ValueError, ProjectNotFoundError):
        logger.warning("Could not record %s activity for project %s.", event_type, project_id)


@app.post("/api/projects/{project_id}/build")
async def build_project(project_id: str, current_user: dict = Depends(get_current_user)):
    """Build a generated website inside a restricted Docker container."""
    try:
        await asyncio.to_thread(assert_project_owner, project_id, current_user["id"])
        result = await asyncio.to_thread(build_generated_project, project_id)
        await _record_activity_safely(
            project_id, "build_succeeded", "Production build completed",
            update_timestamp=True,
        )
        return result
    except BuildEnvironmentError as exc:
        await _record_activity_safely(project_id, "build_failed", "Build could not start")
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except BuildInputError as exc:
        await _record_activity_safely(project_id, "build_failed", "Build input was rejected")
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except BuildFailedError as exc:
        await _record_activity_safely(project_id, "build_failed", "Production build failed")
        logger.warning("Generated project build failed: %s", str(exc)[-1500:])
        raise HTTPException(status_code=422, detail=str(exc)) from exc


_PREVIEW_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Cross-Origin-Resource-Policy": "cross-origin",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store, max-age=0",
}
_PREVIEW_CSP = (
    "default-src 'none'; "
    "script-src http://localhost:8000 http://127.0.0.1:8000 'unsafe-inline' 'unsafe-eval'; "
    "style-src http://localhost:8000 http://127.0.0.1:8000 https: 'unsafe-inline'; "
    "img-src http: https: data: blob:; "
    "font-src http: https: data:; "
    "media-src http: https: data: blob:; "
    "connect-src 'none'; form-action 'none'; base-uri 'none'; "
    "object-src 'none'; frame-src 'none'"
)


def _serve_preview_file(project_id: str, asset_path: str = ""):
    try:
        project_dir = get_project_directory(project_id)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=404, detail="Generated project was not found.") from exc

    dist_dir = (project_dir / "dist").resolve()
    try:
        dist_dir.relative_to(project_dir.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Preview path is invalid.") from exc

    relative = asset_path or "index.html"
    if chr(92) in relative or Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise HTTPException(status_code=404, detail="Preview path is invalid.")

    target = (dist_dir / relative).resolve()
    try:
        target.relative_to(dist_dir)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Preview path is invalid.") from exc

    if not target.is_file():
        if not Path(relative).suffix:
            target = dist_dir / "index.html"
        else:
            raise HTTPException(status_code=404, detail="Preview asset was not found.")

    if not target.is_file() or target.is_symlink():
        raise HTTPException(status_code=404, detail="Preview has not been built yet.")

    headers = dict(_PREVIEW_HEADERS)
    if target.name.lower() == "index.html":
        headers["Content-Security-Policy"] = _PREVIEW_CSP
    return FileResponse(target, headers=headers)


@app.get("/api/projects/{project_id}/preview/")
async def preview_project(project_id: str):
    """Serve the production build as a sandbox-friendly static preview."""
    return _serve_preview_file(project_id)


@app.get("/api/projects/{project_id}/preview/{asset_path:path}")
async def preview_project_asset(project_id: str, asset_path: str):
    """Serve a built asset or fall back to index.html for client-side routes."""
    return _serve_preview_file(project_id, asset_path)
