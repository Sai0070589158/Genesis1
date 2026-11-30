# GENESIS

GENESIS turns a natural-language prompt into a generated website, validates the build, publishes the source to GitHub, and returns the repository and live deployment URLs.

## Product workflow
1. User submits a website prompt.
2. AI plans the pages, features, and visual direction.
3. GENESIS generates a React + Vite website.
4. The generated project is built and validated.
5. GENESIS creates a GitHub repository and pushes the source.
6. GitHub Actions builds and deploys the site to GitHub Pages.
7. GENESIS reports the repository URL, live URL, and deployment status.

## Architecture
- `frontend/`: React + Vite user interface.
- `backend/`: FastAPI application and orchestration.
- `backend/app/agents/`: planning, architecture, and code-generation agents.
- `backend/app/services/`: validation, GitHub publishing, and deployment orchestration.
- `.github/workflows/`: CI for the GENESIS application itself.

## Local development

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Copy `backend/.env.example` to `backend/.env` and set the required secrets locally. Never commit API keys or GitHub tokens.

## Current milestone
Foundation: application scaffold, health endpoint, frontend shell, and environment configuration. AI generation, GitHub publishing, and Pages deployment are subsequent milestones.
