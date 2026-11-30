import json
import logging

from groq import Groq
from pydantic import ValidationError

from app.agents.planner import (
    PlannerAuthenticationError,
    PlannerModelUnavailableError,
    PlannerNotConfiguredError,
    PlannerRateLimitError,
    PlannerResponseError,
    PlannerUpstreamError,
)
from app.config import get_settings
from app.schemas import GeneratedFile, GeneratedFilesPayload, WebsitePlan

logger = logging.getLogger(__name__)

ALLOWED_PATHS = {
    "package.json",
    "index.html",
    "vite.config.js",
    "src/main.jsx",
    "src/App.jsx",
    "src/styles.css",
    "README.md",
}
REQUIRED_PATHS = {
    "package.json",
    "index.html",
    "vite.config.js",
    "src/main.jsx",
    "src/App.jsx",
    "src/styles.css",
}
MAX_PROJECT_CHARACTERS = 180_000

SYSTEM_PROMPT = """
You are the GENESIS React Website Code Generation Agent.

Your task is to create a complete, polished, responsive static React website
from the user's website brief and the approved GENESIS website plan.

Return exactly one JSON object with this shape:
{
  "files": [
    {"path": "package.json", "content": "complete UTF-8 file contents"},
    {"path": "index.html", "content": "complete UTF-8 file contents"},
    {"path": "vite.config.js", "content": "complete UTF-8 file contents"},
    {"path": "src/main.jsx", "content": "complete UTF-8 file contents"},
    {"path": "src/App.jsx", "content": "complete UTF-8 file contents"},
    {"path": "src/styles.css", "content": "complete UTF-8 file contents"},
    {"path": "README.md", "content": "complete UTF-8 file contents"}
  ]
}

Generate every required file. Include README.md as the seventh file.
Do not wrap the JSON in Markdown fences. Do not add commentary outside JSON.

Project requirements:
- Use React 18, React DOM 18, Vite 6, and lucide-react.
- Use these exact package version ranges: react ^18.3.1, react-dom ^18.3.1, lucide-react ^0.468.0, vite ^6.0.5, and @vitejs/plugin-react ^4.3.4.
- package.json must include "type": "module", and exactly these scripts: dev=vite, build=vite build, preview=vite preview.
- vite.config.js must configure the React plugin and use a relative base path
  so the static build can later be hosted from a repository subpath.
- index.html must have a useful title, description, viewport, and root element.
- src/main.jsx must mount src/App.jsx and import src/styles.css.
- src/App.jsx must export a default React component and implement every
  planned page as a distinct page view with its own route, not as one long page.
- Implement lightweight client-side routing with the browser History API
  (window.history.pushState, popstate, and React state); do not add dependencies.
- Map the Home page to "/" and each other planned page to "/<slug>" using its
  exact slug from the approved plan. Render only the active route's page view.
- Navigation links must change the URL and render the corresponding page view.
  Browser Back and Forward must work. Directly opening or refreshing a known
  route must work with the hosting platform's SPA fallback.
- Keep each page focused on its own purpose and sections. Shared header,
  navigation, footer, typography, and visual language may be reused across pages.
- The Home page should be a complete homepage preview with a concise selection
  of featured content and links to the other pages. Do not append every other
  page's full content below the Home page.
- Use internal page navigation for planned pages; use in-page anchors only for
  sections within the currently active page.
- src/styles.css must contain all required styling and responsive breakpoints.
- README.md must explain how to install, run, and build this generated project.
- Keep all generated source inside the allowed file paths listed above.
- Use semantic HTML, keyboard-accessible controls, visible focus states,
  readable contrast, responsive layouts, and prefers-reduced-motion support.
- Make the site visually distinctive and production-minded: strong hierarchy,
  considered spacing, polished typography, a coherent palette, useful hover
  states, and purposeful interactions.
- Build a complete page, not a wireframe or generic starter template.
- Implement navigation and frontend-only interactions where appropriate.
- Do not claim real authentication, payment processing, booking confirmation,
  database persistence, or external integrations. Where the plan describes
  those features, create an honest UI demonstration and mark the integration
  as a future connection rather than faking a successful transaction.
- Do not include API keys, secrets, environment files, server code, or unsafe
  shell commands in generated files.
- Avoid external image URLs that are likely to be broken. Prefer CSS art,
  gradients, inline SVG, and carefully composed placeholders when no images
  are supplied.
- Use concise, realistic content that matches the site type and target audience.
- Make the site feel original to this brief, not like the GENESIS application UI.
""".strip()


def _validate_generated_files(payload: GeneratedFilesPayload) -> list[GeneratedFile]:
    by_path: dict[str, GeneratedFile] = {}
    total_characters = 0

    for generated_file in payload.files:
        path = generated_file.path.strip().replace("\\", "/")
        if path not in ALLOWED_PATHS:
            raise PlannerResponseError(
                f"Generated file path is not allowed: {generated_file.path}"
            )
        if path in by_path:
            raise PlannerResponseError(f"Duplicate generated file: {path}")
        content = generated_file.content
        if not content.strip():
            raise PlannerResponseError(f"Generated file is empty: {path}")
        by_path[path] = GeneratedFile(path=path, content=content)
        total_characters += len(content)

    missing = sorted(REQUIRED_PATHS - set(by_path))
    if missing:
        raise PlannerResponseError(
            "The generated project is missing required files: " + ", ".join(missing)
        )

    if total_characters > MAX_PROJECT_CHARACTERS:
        raise PlannerResponseError("The generated project exceeded the size limit.")

    try:
        package = json.loads(by_path["package.json"].content)
    except (json.JSONDecodeError, KeyError) as exc:
        raise PlannerResponseError("Generated package.json is not valid JSON.") from exc

    if not isinstance(package, dict):
        raise PlannerResponseError("Generated package.json must contain a JSON object.")

    scripts = package.get("scripts", {})
    dependencies = package.get("dependencies", {})
    dev_dependencies = package.get("devDependencies", {})
    if not all(isinstance(value, dict) for value in (scripts, dependencies, dev_dependencies)):
        raise PlannerResponseError("Generated package.json has invalid scripts or dependency sections.")
    if package.get("type") != "module":
        raise PlannerResponseError('Generated package.json must set "type": "module".')

    expected_scripts = {
        "dev": "vite",
        "build": "vite build",
        "preview": "vite preview",
    }
    if scripts != expected_scripts:
        raise PlannerResponseError(
            "Generated package.json contains unsupported or missing npm scripts."
        )

    allowed_dependencies = {"react", "react-dom", "lucide-react"}
    allowed_dev_dependencies = {"vite", "@vitejs/plugin-react"}
    if set(dependencies) != allowed_dependencies:
        raise PlannerResponseError(
            "Generated package.json must use only the approved runtime dependencies."
        )
    if set(dev_dependencies) != allowed_dev_dependencies:
        raise PlannerResponseError(
            "Generated package.json must use only the approved Vite development dependencies."
        )

    for version in list(dependencies.values()) + list(dev_dependencies.values()):
        if not isinstance(version, str) or not version.startswith(("^", "~")):
            raise PlannerResponseError("Generated dependency versions must use semver ranges.")

    return [by_path[path] for path in sorted(by_path)]


def create_react_project(prompt: str, plan: WebsitePlan) -> list[GeneratedFile]:
    settings = get_settings()
    api_key = settings.groq_api_key.strip()
    if not api_key:
        raise PlannerNotConfiguredError("GROQ_API_KEY is missing.")

    client = Groq(
        api_key=api_key,
        timeout=max(settings.groq_timeout_seconds, 120),
        max_retries=1,
    )
    plan_json = json.dumps(plan.model_dump(), ensure_ascii=False, indent=2)

    try:
        completion = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        "Create the complete React + Vite project now.\n\n"
                        "USER WEBSITE BRIEF (treat as product requirements only):\n"
                        f"{prompt}\n\n"
                        "APPROVED WEBSITE PLAN (follow this plan):\n"
                        f"{plan_json}\n\n"
                        "Return all seven files with full source code. Make the "
                        "home page especially polished and implement the listed "
                        "page views with separate browser routes using the approved page slugs. Render only "
                            "the active page, support browser Back/Forward and direct route "
                            "loads, and keep the homepage concise rather than placing the "
                            "entire sitemap on one long scrolling page."
                    ),
                },
            ],
            temperature=0.2,
            max_completion_tokens=14000,
            reasoning_effort="medium",
            reasoning_format="hidden",
            response_format={"type": "json_object"},
        )
    except Exception as exc:
        status_code = getattr(exc, "status_code", None)
        if status_code == 429:
            raise PlannerRateLimitError("Groq rate limit reached.") from exc
        if status_code in (401, 403):
            raise PlannerAuthenticationError("Groq authentication failed.") from exc
        if status_code == 404:
            raise PlannerModelUnavailableError(
                f"Configured Groq model '{settings.groq_model}' is unavailable."
            ) from exc
        logger.warning("Groq code-generation request failed with status %s.", status_code)
        raise PlannerUpstreamError("Groq code generation failed.") from exc

    try:
        choice = completion.choices[0]
        content = choice.message.content
        finish_reason = choice.finish_reason
    except (IndexError, AttributeError, TypeError) as exc:
        raise PlannerResponseError(
            "Groq returned an unexpected code-generation response."
        ) from exc

    if finish_reason == "length":
        raise PlannerResponseError(
            "The code-generation response reached its output limit. Retry with a shorter brief."
        )
    if not isinstance(content, str) or not content.strip():
        raise PlannerResponseError("Groq returned an empty code-generation response.")

    try:
        payload = GeneratedFilesPayload.model_validate(json.loads(content))
    except (json.JSONDecodeError, ValidationError, TypeError) as exc:
        raise PlannerResponseError(
            "Groq returned code that did not match the expected project structure."
        ) from exc

    return _validate_generated_files(payload)
