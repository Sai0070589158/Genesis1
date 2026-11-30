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

## AI planning milestone

The first AI capability converts a natural-language brief into a structured website plan.

### Configure Groq locally

1. Create a Groq API key in the Groq console.
2. Copy `backend/.env.example` to `backend/.env` (or update the existing file).
3. Set `GROQ_API_KEY` and `GROQ_MODEL=openai/gpt-oss-120b` in `backend/.env`. Never put the key in frontend files or commit it.
4. Install backend dependencies and run the API as shown above.

### Planning endpoint

```http
POST /api/plan
Content-Type: application/json

{
  "prompt": "Create a premium hotel website with room listings and a contact page."
}
```

The response contains a validated plan with project details, pages, sections, features, visual direction, and responsive requirements. Check `GET /api/status` to see whether a Groq key is configured and which model is selected. The default model is `openai/gpt-oss-120b`.

## Website code-generation milestone

GENESIS now includes a second AI agent that takes the approved website plan and returns a complete React + Vite source project.

### Generate React source files

The `POST /api/generate` endpoint accepts the original prompt and the validated `plan` returned by `POST /api/plan`. It generates and validates these files:

- `package.json`
- `index.html`
- `vite.config.js`
- `src/main.jsx`
- `src/App.jsx`
- `src/styles.css`
- `README.md`

The backend stores each generated project in `backend/generated_projects/<project_id>/`. The generated code is returned to the frontend so the Build Studio Code tab can display and copy each file. Generated code is not executed by the API.

### Current milestone

Implemented:
- React/Vite GENESIS interface and responsive generation workspace.
- Groq-backed website planning endpoint with validated structured plans.
- Groq-backed React + Vite code-generation agent.
- Required-file, path allowlist, project-size, and package.json validation.
- Server-side local project storage with generated project IDs.
- Frontend loading, success, error, retry, and generated-source browsing states.

Still to implement:
- Run a production build on generated projects and repair build errors.
- Serve a safe live preview of the generated site.
- Download generated projects as ZIP files.
- Automatically create GitHub repositories, push source, and deploy with GitHub Pages.
- User accounts and persistent project history.
