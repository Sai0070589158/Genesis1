from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.schemas import GenerateRequest, HealthResponse

settings = get_settings()

app = FastAPI(
    title="GENESIS API",
    description="AI-powered website generation and deployment platform",
    version="2.0.0",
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


@app.post("/api/generate")
async def generate_website(request: GenerateRequest):
    # The generation pipeline is added in the AI implementation milestone.
    return {
        "status": "accepted",
        "message": "GENESIS foundation is ready. AI generation pipeline is the next milestone.",
        "prompt": request.prompt,
    }
