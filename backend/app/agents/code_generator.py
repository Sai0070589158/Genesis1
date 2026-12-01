import json
import logging
import re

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


def repair_invalid_json_single_quote_escapes(content: str) -> str:
    """Repair invalid JSON escapes such as \\' without changing valid backslashes.

    JSON does not define \\' as an escape sequence. Generated source code can
    contain it when the model escapes JavaScript/Python-style single-quoted
    strings as though they were JSON strings. Only an odd-length run of
    backslashes immediately before an apostrophe is repaired.
    """
    repaired: list[str] = []
    index = 0

    while index < len(content):
        if content[index] != "\\":
            repaired.append(content[index])
            index += 1
            continue

        start = index
        while index < len(content) and content[index] == "\\":
            index += 1

        slash_count = index - start
        if (
            index < len(content)
            and content[index] == "'"
            and slash_count % 2 == 1
        ):
            repaired.append("\\" * (slash_count - 1))
            repaired.append("'")
            index += 1
        else:
            repaired.append("\\" * slash_count)

    return "".join(repaired)


def _provider_error_details(exc: Exception) -> dict:
    """Return the parsed provider error body when the SDK exposes one."""
    body = getattr(exc, "body", None)

    if not isinstance(body, dict):
        response = getattr(exc, "response", None)
        response_json = getattr(response, "json", None)
        if callable(response_json):
            try:
                body = response_json()
            except Exception:
                body = None

    if not isinstance(body, dict):
        return {}

    error = body.get("error")
    return error if isinstance(error, dict) else {}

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

# The image library is deliberately classified so food sites cannot receive
# fashion, electronics, travel, hotel, or interior photos by mistake.
IMAGE_ASSET_CATEGORIES = {
    "photo-1566073771259-6a8506099945": "hospitality",
    "photo-1571896349842-33c89424de2d": "hospitality",
    "photo-1582719478250-c89cae4dc85b": "hospitality",
    "photo-1578683010236-d716f9a3f461": "hospitality",
    "photo-1590490360182-c33d57733427": "hospitality",
    "photo-1414235077428-338989a2e8c0": "food-general",
    "photo-1540189549336-e6e99c3679fe": "food-general",
    "photo-1517248135467-4c7edcad34c4": "restaurant-interior",
    "photo-1500530855697-b586d89ba3ee": "travel",
    "photo-1464822759023-fed622ff2c3b": "travel",
    "photo-1476514525535-07fb3b4ae5f1": "travel",
    "photo-1498050108023-c5249f4df085": "technology",
    "photo-1518770660439-4636190af475": "technology",
    "photo-1483985988355-763728e1935b": "fashion",
    "photo-1490481651871-ab68de25d43d": "fashion",
    "28075291": "food-samosa",
    "3928854": "food-paneer-tikka",
    "36326292": "food-chai",
}

UNSPLASH_IMAGE_RE = re.compile(r"https?://images\.unsplash\.com/(photo-[A-Za-z0-9-]+)(?:\?[^\s\"'<>)]*)?")
PEXELS_IMAGE_RE = re.compile(r"https?://images\.pexels\.com/photos/(\d+)/[^\s\"'<>)]*")
FOOD_SITE_RE = re.compile(
    r"restaurant|food|cafe|café|bakery|catering|diner|takeaway|food truck|"
    r"bar and grill|eatery|culinary",
    re.IGNORECASE,
)

SYSTEM_PROMPT = """
You are the GENESIS React Website Code Generation Agent.

Your task is to create a complete, polished, responsive static React website
from the user's website brief and the approved GENESIS website plan.

Return exactly one JSON object with this shape:
JSON formatting requirements:
- The output must be valid RFC 8259 JSON and parse with Python's json.loads().
- Do not escape apostrophes with a backslash. The sequence \\' is invalid in JSON.
- Use double quotes for JSON keys and string delimiters.
- Escape literal backslashes and double quotes correctly inside file content.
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
VISUAL QUALITY BAR (must follow):
- Create a finished, premium website rather than a generic starter template.
  The first viewport must look art-directed: a strong hero, considered
  composition, a clear primary action, and a distinctive visual focal point.
- Use a consistent design system: an 8px spacing rhythm, a centered content
  container (generally max-width 1180px), clear section spacing, responsive
  type scales using clamp(), restrained shadows, and a coherent palette from
  the approved plan. Avoid cramped text and tiny default browser typography.
- Use a deliberate typography pairing: a distinctive display/heading face
  (serif or geometric sans as suitable) with a highly legible body face.
  Use CSS font stacks; do not depend on remote font downloads.
- The desktop header must be a single horizontal row: brand/logo on the left,
  navigation links aligned horizontally on the right, and an optional primary
  action. Do not stack desktop navigation vertically at the edge of the page.
- On small screens, collapse navigation into an accessible menu button with
  aria-expanded and aria-controls. The menu must open/close, close after a
  route change, and remain keyboard operable. Do not allow horizontal overflow.
- Give each planned route a page-specific layout and visual composition.
  Reuse global header/footer and design tokens, but do not reuse an identical
  generic section stack for every page. The active route must render only its
  own page content.
- Use generous whitespace, meaningful section contrast, balanced grids,
  refined cards, clear hierarchy, and deliberate image crops. Use varied
  layouts (split hero, editorial sections, feature grids, image mosaics,
  testimonials, pricing tables, forms) only where they fit the site type.
- Create enough substantive content for every planned page. Avoid empty
  sections, repeated filler copy, repeated cards with identical text, and
  overly large blank regions.
- Primary buttons, links, cards, tabs, forms, and mobile menu controls must
  have visible hover, focus-visible, active, and disabled states as relevant.
  Keep text contrast readable and support prefers-reduced-motion.
- Add a clean CSS reset (box-sizing border-box, sensible body margin, image
  max-width 100%, consistent button/input font inheritance) and responsive
  breakpoints for mobile, tablet, and desktop. Never rely on browser defaults.

IMAGE QUALITY AND RELEVANCE RULES (STRICT):
- Every photograph must depict the actual subject of the section or card. Match
  the visible content, not merely the website's broad industry.
- NEVER use fashion, electronics, travel, hotel-room, or restaurant-interior
  photos as food/menu item images. NEVER use a clothing rack for a dish, a
  circuit board for a drink, or a dining room photo for a named food item.
- For restaurant, cafe, bakery, catering, and food websites, use ONLY the
  food-specific assets in the list below. Do not use the other categories.
- Dish-specific assets (use only for the matching named dish):
  Samosa:
  https://images.pexels.com/photos/28075291/pexels-photo-28075291/free-photo-of-samosa.jpeg
  Paneer tikka:
  https://images.pexels.com/photos/3928854/pexels-photo-3928854.png
  Masala chai:
  https://images.pexels.com/photos/36326292/pexels-photo-36326292/free-photo-of-steaming-glass-of-indian-masala-chai-on-table.jpeg
- Do not use generic restaurant/food stock images for individual menu dishes.
  Only the three dish-specific assets above are approved for food websites.
- The following photo is a restaurant interior, NOT a dish photograph. It is
  not approved for food projects; do not use it:
  https://images.unsplash.com/photo-1517248135467-4c7edcad34c4
- If the library has no photograph matching a specific menu item, do not
  substitute a random image or reuse an unrelated dish. Build a polished,
  dish-specific CSS illustration using appropriate ingredient colors/shapes,
  or use a tasteful image-free card design. Never use emoji as a placeholder.
- Do not repeat the same dish photo for different menu items.
- For other site types, use only the matching category:
  Hotel rooms / resort / hospitality:
  https://images.unsplash.com/photo-1566073771259-6a8506099945
  https://images.unsplash.com/photo-1571896349842-33c89424de2d
  https://images.unsplash.com/photo-1582719478250-c89cae4dc85b
  https://images.unsplash.com/photo-1578683010236-d716f9a3f461
  https://images.unsplash.com/photo-1590490360182-c33d57733427
  Travel / landscapes:
  https://images.unsplash.com/photo-1500530855697-b586d89ba3ee
  https://images.unsplash.com/photo-1464822759023-fed622ff2c3b
  https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1
  Technology / workspace:
  https://images.unsplash.com/photo-1498050108023-c5249f4df085
  https://images.unsplash.com/photo-1518770660439-4636190af475
  Fashion / lifestyle:
  https://images.unsplash.com/photo-1483985988355-763728e1935b
  https://images.unsplash.com/photo-1490481651871-ab68de25d43d
- For all images, use descriptive alt text that describes the actual photograph,
  loading="lazy" and decoding="async" for non-hero images. Add the standard
  query string ?auto=format&fit=crop&w=1400&q=85 (use w=2000 for a hero and
  w=700 for cards) to Unsplash URLs. Pexels URLs may use ?auto=compress&cs=tinysrgb&w=700.
- Put images in wrappers with an attractive palette-matched background so a
  failed remote image degrades gracefully. Add an onError fallback that hides
  the failed img without collapsing the wrapper.
- Before returning JSON, inspect every image URL and its nearby card/section
  title. Reject any mismatch. If no suitable image is available, use CSS art
  direction rather than an unrelated photograph.

INTERACTION AND HONESTY:
- Implement navigation and frontend-only interactions where appropriate.
- Do not claim real authentication, payment processing, booking confirmation,
  database persistence, or external integrations. Where the plan describes
  those features, create an honest UI demonstration and mark the integration
  as a future connection rather than faking a successful transaction.
- Do not include API keys, secrets, environment files, server code, or unsafe
  shell commands in generated files.
- Use concise, realistic content that matches the site type and target audience.
- Make the site feel original to this brief, not like the GENESIS application UI.
- Before returning the JSON, self-check: (1) every planned route has its own
  page component/view, (2) desktop navigation is horizontal, (3) mobile
  navigation works, (4) page content is not all rendered on Home, (5) there
  are no grey Image placeholders, (6) image alt text exists, (7) the CSS has
  mobile breakpoints and visible focus states, and (8) the result is complete
  rather than a wireframe.
""".strip()


def _validate_image_context(files: list[GeneratedFile], plan: WebsitePlan) -> None:
    """Reject images that do not belong to the food-site dish image library."""
    if not FOOD_SITE_RE.search(plan.site_type):
        return

    dish_assets = {
        "28075291": "samosa",
        "3928854": "paneer",
        "36326292": "chai",
    }

    for generated_file in files:
        for pattern in (UNSPLASH_IMAGE_RE, PEXELS_IMAGE_RE):
            for match in pattern.finditer(generated_file.content):
                asset_id = match.group(1)
                category = IMAGE_ASSET_CATEGORIES.get(asset_id)

                if asset_id not in dish_assets:
                    category_name = category or "unapproved"
                    raise PlannerResponseError(
                        "Food websites may only use the approved dish-specific "
                        f"images. The generated project included a {category_name} "
                        f"image ({asset_id}). Use a matching dish image or CSS artwork."
                    )

                required_term = dish_assets[asset_id]
                nearby_content = (
                    generated_file.content[max(0, match.start() - 500):match.start()]
                    + generated_file.content[match.end():min(len(generated_file.content), match.end() + 500)]
                ).lower()
                if required_term not in nearby_content:
                    raise PlannerResponseError(
                        f"The {required_term} photograph is not associated with a "
                        "matching dish name in the generated content. Do not reuse "
                        "a food image for a different menu item."
                    )


def _validate_generated_files(
    payload: GeneratedFilesPayload, plan: WebsitePlan
) -> list[GeneratedFile]:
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

    _validate_image_context(list(by_path.values()), plan)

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

    failed_generation = None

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
                        "Return all seven files with full source code. The response must be "
                        "strict RFC 8259 JSON that Python json.loads() can parse. Never "
                        "escape apostrophes as \\' in JSON strings. Make each planned page "
                        "feel intentionally designed and visually distinct. Use a polished "
                        "horizontal desktop navigation, a working accessible mobile menu, rich "
                        "relevant photography from the approved image library, and a refined "
                        "responsive design. Implement separate browser routes using the approved "
                        "page slugs. Render only the active page, support browser Back/Forward and "
                        "direct route loads, and keep the homepage concise rather than placing "
                        "the sitemap on one long page. Do not use grey or blank image placeholders."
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
        provider_error = _provider_error_details(exc)

        if (
            status_code == 400
            and provider_error.get("code") == "json_validate_failed"
        ):
            failed_generation = provider_error.get("failed_generation")
            if not isinstance(failed_generation, str) or not failed_generation.strip():
                raise PlannerResponseError(
                    "Groq rejected the generated JSON but did not provide recoverable output."
                ) from exc

            logger.warning(
                "Groq rejected JSON formatting; attempting a targeted repair of "
                "the failed generation."
            )
        elif status_code == 429:
            raise PlannerRateLimitError("Groq rate limit reached.") from exc
        elif status_code in (401, 403):
            raise PlannerAuthenticationError("Groq authentication failed.") from exc
        elif status_code == 404:
            raise PlannerModelUnavailableError(
                f"Configured Groq model '{settings.groq_model}' is unavailable."
            ) from exc
        else:
            logger.warning(
                "Groq code-generation request failed with status %s.", status_code
            )
            raise PlannerUpstreamError("Groq code generation failed.") from exc

    if failed_generation is not None:
        content = failed_generation
        finish_reason = None
    else:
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
        decoded_content = json.loads(content)
    except json.JSONDecodeError as initial_error:
        repaired_content = repair_invalid_json_single_quote_escapes(content)
        if repaired_content == content:
            raise PlannerResponseError(
                "Groq returned invalid JSON "
                f"(line {initial_error.lineno}, column {initial_error.colno})."
            ) from initial_error

        try:
            decoded_content = json.loads(repaired_content)
        except json.JSONDecodeError as repaired_error:
            raise PlannerResponseError(
                "Groq returned malformed JSON that could not be repaired "
                f"(line {repaired_error.lineno}, column {repaired_error.colno})."
            ) from repaired_error

    try:
        payload = GeneratedFilesPayload.model_validate(decoded_content)
    except (ValidationError, TypeError) as exc:
        raise PlannerResponseError(
            "Groq returned code that did not match the expected project structure."
        ) from exc

    return _validate_generated_files(payload, plan)
