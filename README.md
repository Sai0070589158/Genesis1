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

The backend stores each generated project in `backend/generated_projects/<project_id>/`. The generated code is returned to the frontend so the Build Studio Code tab can display and copy each file. Generated code is not executed inside the FastAPI process. The separate build endpoint executes the approved React/Vite project only inside restricted Docker containers.

### Build validation and live preview milestone

Implemented:
- React/Vite GENESIS interface and responsive generation workspace.
- Groq-backed website planning endpoint with validated structured plans.
- Groq-backed React + Vite code-generation agent.
- Required-file, path allowlist, project-size, and package.json validation.
- Server-side local project storage with generated project IDs.
- Sandboxed production build using Docker Desktop.
- Approved dependency versions only; npm lifecycle scripts are disabled during installation.
- Production build runs in a second container with networking disabled, resource limits, a read-only container filesystem, and only the generated project mounted.
- Built static files are served through a path-checked preview endpoint and shown in a sandboxed iframe.
- Frontend build status, error, retry, and live-preview states.
- Improved AI website design guidance for polished, page-specific layouts.
- Horizontal desktop navigation and accessible mobile navigation requirements.
- Curated, context-matched Unsplash photo library with graceful image fallbacks.
- Explicit rejection of blank grey image placeholders and generic wireframe sections.

### Build validation setup

Docker Desktop must be installed and running before using **Build and preview**. The backend uses the Docker CLI and the official `node:22-alpine` image. The first build may need to download that image and the approved npm packages.

The backend exposes:
- `POST /api/projects/{project_id}/build` to install approved packages and run the production build in isolation.
- `GET /api/projects/{project_id}/preview/` to serve the completed static preview.

### GitHub repository publishing and Pages deployment

Implemented:
- A publish endpoint creates a uniquely named repository under the authenticated GitHub account.
- GENESIS commits the generated source files to the repository's `main` branch.
- GENESIS configures GitHub Pages to use a GitHub Actions workflow.
- A deployment workflow is added to `.github/workflows/deploy.yml`. It installs dependencies, runs the Vite production build, uploads the `dist` artifact, and deploys it to GitHub Pages.
- The publish response returns the repository URL, Pages URL, and GitHub Actions URL.

Configure `GITHUB_TOKEN` in `backend/.env` before publishing. For a fine-grained personal access token, grant repository creation, Contents, Workflows, Pages, and Administration permissions with write access where required. Keep the token server-side and never expose it in frontend code or commit it. GitHub Pages must be available for the selected repository visibility and account plan.

Endpoint:
```http
POST /api/projects/{project_id}/publish
Content-Type: application/json

{
  "project_name": "Azure Bay Retreat"
}
```

The API returns the repository URL, the expected GitHub Pages URL, and the Actions workflow URL. A `queued` status means the workflow has been pushed; the deployment is complete only after the GitHub Actions run succeeds.

Still to implement:
- Automatic repair of common build errors.
- Download generated projects as ZIP files.
- User accounts and persistent project history.
