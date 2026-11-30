import asyncio
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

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
from app.schemas import (
    GenerateRequest,
    HealthResponse,
    PlanResponse,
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
        "model": settings.groq_model,
    }


@app.post("/api/plan", response_model=PlanResponse)
async def plan_website(request: GenerateRequest):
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
        logger.warning("Groq returned a response that did not match the website-plan schema.")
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


@app.post("/api/generate")
async def generate_website(request: GenerateRequest):
    # Full website code generation and publishing are implemented in later milestones.
    return {
        "status": "accepted",
        "message": "The website planner is available at POST /api/plan. Code generation is the next milestone.",
        "prompt": request.prompt,
    }
