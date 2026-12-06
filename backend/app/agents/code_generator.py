import json
import logging
import re
from html import escape
from urllib.parse import quote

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
from app.schemas import (
    GeneratedFile,
    GeneratedFilesPayload,
    WebsitePlan,
    normalize_generated_file_path,
)

logger = logging.getLogger(__name__)


def repair_unescaped_json_content_quotes(content: str) -> str:
    """Escape raw double quotes inside generated file contents.

    Generated React code often contains JSX attributes and JavaScript strings.
    If Groq forgets to escape those quotes for the outer JSON document, this
    scanner repairs them while recognizing a file-content terminator only at
    the end of a file object in the files array.
    """
    start_pattern = re.compile(r'"content"\s*:\s*"')
    file_end_pattern = re.compile(
        r'\s*\}\s*(?:,\s*\{\s*"path"\s*:|\]\s*\}\s*$)',
        re.DOTALL,
    )
    repaired = list(content)
    search_from = 0

    while True:
        start = start_pattern.search(content, search_from)
        if not start:
            break

        value_start = start.end()
        index = value_start
        while index < len(content):
            char = content[index]

            if char == "\\":
                index += 2
                continue

            if char == '"':
                # A real "content" value ends immediately before its file
                # object's closing brace and the next file or files-array end.
                if file_end_pattern.match(content, index + 1):
                    search_from = index + 1
                    break
                repaired[index] = r'\"'

            index += 1
        else:
            # No reliable file boundary: leave the remaining text untouched.
            break

    return "".join(repaired)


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


def repair_other_invalid_json_escapes(content: str) -> str:
    """Repair invalid source-code escapes inside JSON strings.

    Models sometimes emit JavaScript/CSS regex escapes such as \s or \d
    directly inside JSON strings. These are invalid JSON escapes, so the
    backslash is doubled. Unescaped control characters inside JSON strings
    are also converted to their JSON escape forms.
    """
    repaired: list[str] = []
    in_string = False
    index = 0
    simple_escapes = {'"', "\\", "/", "b", "f", "n", "r", "t"}
    control_escapes = {
        "\b": r"\b",
        "\f": r"\f",
        "\n": r"\n",
        "\r": r"\r",
        "\t": r"\t",
    }

    while index < len(content):
        char = content[index]

        if not in_string:
            repaired.append(char)
            if char == '"':
                in_string = True
            index += 1
            continue

        if char == '"':
            repaired.append(char)
            in_string = False
            index += 1
            continue

        if char == "\\":
            if index + 1 >= len(content):
                repaired.append(r"\\")
                index += 1
                continue

            next_char = content[index + 1]
            if next_char in simple_escapes:
                repaired.append(char + next_char)
                index += 2
                continue

            if next_char == "u":
                hex_digits = content[index + 2:index + 6]
                if len(hex_digits) == 4 and all(
                    digit in "0123456789abcdefABCDEF" for digit in hex_digits
                ):
                    repaired.append(content[index:index + 6])
                    index += 6
                    continue

            if next_char == "'":
                # Apostrophes do not need escaping in JSON strings.
                repaired.append("'")
            else:
                # Preserve a literal backslash for JavaScript/CSS source.
                repaired.append(r"\\")
                repaired.append(next_char)
            index += 2
            continue

        if ord(char) < 0x20:
            repaired.append(control_escapes.get(char, rf"\u{ord(char):04x}"))
        else:
            repaired.append(char)
        index += 1

    return "".join(repaired)



def repair_escaped_jsx_attribute_quotes(source: str) -> str:
    """Repair quotes over-escaped by the model in JSX opening/closing tags.

    After the outer JSON has been decoded, JSX attributes must use ordinary
    quote delimiters (for example, className="badge"). A model occasionally
    leaves a literal backslash before those delimiters. This scanner removes
    that backslash only at an attribute-value boundary and leaves JavaScript
    strings inside JSX expressions untouched.
    """
    tag_start_pattern = re.compile(r"</?[A-Za-z][A-Za-z0-9_.:-]*")
    output: list[str] = []
    cursor = 0

    for match in tag_start_pattern.finditer(source):
        if match.start() < cursor:
            continue

        tag_chars = list(source[match.start():match.end()])
        index = match.end()
        attribute_quote: str | None = None
        expression_depth = 0
        expression_quote: str | None = None
        expression_escape = False
        line_comment = False
        block_comment = False
        changed = False
        tag_finished = False

        while index < len(source):
            char = source[index]
            next_char = source[index + 1] if index + 1 < len(source) else ""

            if expression_depth:
                tag_chars.append(char)

                if line_comment:
                    if char == "\n":
                        line_comment = False
                elif block_comment:
                    if char == "*" and next_char == "/":
                        tag_chars.append(next_char)
                        index += 1
                        block_comment = False
                elif expression_quote:
                    if expression_escape:
                        expression_escape = False
                    elif char == "\\":
                        expression_escape = True
                    elif char == expression_quote:
                        expression_quote = None
                elif char == "/" and next_char == "/":
                    tag_chars.append(next_char)
                    index += 1
                    line_comment = True
                elif char == "/" and next_char == "*":
                    tag_chars.append(next_char)
                    index += 1
                    block_comment = True
                elif char in {"'", '"', chr(96)}:
                    expression_quote = char
                elif char == "{":
                    expression_depth += 1
                elif char == "}":
                    expression_depth -= 1

                index += 1
                continue

            if char == "{" and attribute_quote is None:
                tag_chars.append(char)
                expression_depth = 1
                index += 1
                continue

            if char == "\\" and next_char in {"'", '"'}:
                if attribute_quote == next_char:
                    # Escaped closing delimiter: remove only the extra slash.
                    tag_chars.append(next_char)
                    attribute_quote = None
                    changed = True
                    index += 2
                    continue

                if attribute_quote is None and "".join(tag_chars).rstrip().endswith("="):
                    # Escaped opening delimiter immediately after an attribute '='.
                    tag_chars.append(next_char)
                    attribute_quote = next_char
                    changed = True
                    index += 2
                    continue

            if char in {"'", '"'}:
                if attribute_quote is None:
                    attribute_quote = char
                elif attribute_quote == char:
                    attribute_quote = None

            tag_chars.append(char)
            index += 1

            if char == ">" and attribute_quote is None:
                tag_finished = True
                break

        if not tag_finished:
            continue

        output.append(source[cursor:match.start()])
        output.append("".join(tag_chars) if changed else source[match.start():index])
        cursor = index

    if not output:
        return source

    output.append(source[cursor:])
    return "".join(output)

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

REQUIRED_PATHS = {
    "package.json",
    "index.html",
    "vite.config.js",
    "src/main.jsx",
    "src/App.jsx",
    "src/styles.css",
}
MAX_PROJECT_CHARACTERS = 180_000
APPROVED_RUNTIME_DEPENDENCIES = {
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "lucide-react": "^0.468.0",
}
APPROVED_DEV_DEPENDENCIES = {
    "vite": "^6.0.5",
    "@vitejs/plugin-react": "^4.3.4",
}
EXPECTED_NPM_SCRIPTS = {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview",
}
APPROVED_IMPORTS = set(APPROVED_RUNTIME_DEPENDENCIES) | set(APPROVED_DEV_DEPENDENCIES)
JS_IMPORT_RE = re.compile(
    r"""(?:\bfrom\s*|\bimport\s*(?:\(\s*)?|\brequire\s*\(\s*)["']([^"']+)["']"""
)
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
    "photo-1775993167571": "fitness-interior",
    "photo-1761839258420": "fitness-strength",
    "photo-1734668490399": "fitness-strength",
    "photo-1781450090585": "salon-interior",
    "photo-1675034741621": "salon-haircut",
    "photo-1774660810725": "salon-styling",
    "photo-1792679430411": "salon-haircut",
    "photo-1771946309002": "blood-bag",
    "photo-1536856136534": "blood-donation",
    "photo-1697192156499": "blood-lab",
}

UNSPLASH_IMAGE_RE = re.compile(r"https?://images\.unsplash\.com/(photo-[A-Za-z0-9-]+)(?:\?[^\s\"'<>)]*)?")
PEXELS_IMAGE_RE = re.compile(r"https?://images\.pexels\.com/photos/(\d+)/[^\s\"'<>)]*")
FOOD_SITE_RE = re.compile(
    r"restaurant|food|cafe|café|bakery|catering|diner|takeaway|food truck|"
    r"bar and grill|eatery|culinary",
    re.IGNORECASE,
)

FOOD_DISH_IMAGE_URLS = {
    "samosa": "https://images.pexels.com/photos/28075291/pexels-photo-28075291/free-photo-of-samosa.jpeg",
    "paneer": "https://images.pexels.com/photos/3928854/pexels-photo-3928854.png",
    "chai": "https://images.pexels.com/photos/36326292/pexels-photo-36326292/free-photo-of-steaming-glass-of-indian-masala-chai-on-table.jpeg",
}
FOOD_DISH_PATTERNS = {
    "samosa": re.compile(r"\bsamosa\b", re.IGNORECASE),
    "paneer": re.compile(r"\bpaneer(?:\s+tikka)?\b", re.IGNORECASE),
    "chai": re.compile(r"\b(?:masala\s+)?chai\b|\btea\b", re.IGNORECASE),
}
FOOD_IMAGE_URL_RE = re.compile(
    r"https?://images\.(?:unsplash|pexels)\.com/[^\s\"'<>)]*"
)

HOSPITALITY_SITE_RE = re.compile(
    r"hotel|resort|hospitality|guesthouse|guest house|hostel|inn|villa|retreat|"
    r"lodging|accommodation",
    re.IGNORECASE,
)
HOSPITALITY_SUBJECT_PATTERNS = {
    "suite": re.compile(r"\b(?:room|suite|bedroom|guest room|guestroom)\b", re.IGNORECASE),
    "villa": re.compile(r"\b(?:villa|bungalow|cottage|cabin)\b", re.IGNORECASE),
    "pool": re.compile(r"\b(?:pool|beach|spa|wellness|terrace|garden)\b", re.IGNORECASE),
    "dining": re.compile(r"\b(?:restaurant|dining|food|breakfast|menu|bar|cuisine)\b", re.IGNORECASE),
}
HOSPITALITY_IMAGE_URLS = {
    "suite": "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b",
    "villa": "https://images.unsplash.com/photo-1571896349842-33c89424de2d",
    "pool": "https://images.unsplash.com/photo-1566073771259-6a8506099945",
    "dining": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0",
    "default": "https://images.unsplash.com/photo-1571896349842-33c89424de2d",
}
HOSPITALITY_SUBJECT_ASSETS = {
    "suite": {"photo-1582719478250-c89cae4dc85b", "photo-1578683010236-d716f9a3f461", "photo-1590490360182-c33d57733427"},
    "villa": {"photo-1571896349842-33c89424de2d"},
    "pool": {"photo-1566073771259-6a8506099945"},
    "dining": {"photo-1414235077428-338989a2e8c0", "photo-1517248135467-4c7edcad34c4"},
}

SYSTEM_PROMPT = """
You are GENESIS, an expert React website generator. Return exactly one valid JSON object:
{"files":[{"path":"package.json","content":"..."},{"path":"index.html","content":"..."},{"path":"vite.config.js","content":"..."},{"path":"src/main.jsx","content":"..."},{"path":"src/App.jsx","content":"..."},{"path":"src/styles.css","content":"..."},{"path":"README.md","content":"..."}]}

OUTPUT RULES:
- Always return the six required root files shown in the JSON example. README.md is optional.
- Prefer the six required root files only. Keep total output to 8 files or fewer; do not add README or separate modules unless absolutely essential. Keep pages and reusable components concise within App.jsx to conserve tokens.
- JSON must parse with Python json.loads(). Escape double quotes, backslashes and newlines correctly. Never write \\' in JSON.
- CRITICAL JSX QUOTING: In the decoded .jsx source, JSX attributes must use ordinary quotes, e.g. className="badge". Never leave a literal backslash before a JSX attribute quote; the outer JSON encoding supplies its own escaping.
- Do not omit a required root file or add files outside the allowed root files and src/ modules.

STACK:
- React 18, React DOM 18, Vite 6, lucide-react.
- Exact versions: react ^18.3.1, react-dom ^18.3.1, lucide-react ^0.468.0, vite ^6.0.5, @vitejs/plugin-react ^4.3.4.
- package.json must contain exactly these approved dependencies: react, react-dom, lucide-react; and devDependencies: vite, @vitejs/plugin-react. Do not add any other npm packages or import any other external package.
- Use CSS animations instead of animation libraries, the History API instead of routing libraries, and lucide-react instead of other icon packages.
- package.json type=module; scripts exactly dev=vite, build=vite build, preview=vite preview.
- vite.config.js uses React plugin and base "./".
- main.jsx mounts App.jsx and imports styles.css.
- If README.md is included, give install, dev and build commands.

WEBSITE QUALITY:
- Build a polished, visually distinctive, complete responsive site, not a wireframe or generic template.
- Implement every planned page as a separate view and route. Home is "/", other routes use the plan's exact slugs. Use History API pushState/popstate; Back/Forward and direct route refresh must work.
- GENESIS PREVIEW ROUTING (CRITICAL): Generated sites are served inside Genesis at a nested URL like "/api/projects/{project_id}/preview/", not necessarily at the domain root. Detect this optional base prefix with a pathname pattern equivalent to /^\\/api\\/projects\\/[^/]+\\/preview(?=\\/|$)/, strip it before matching website routes, and preserve it when calling history.pushState. At normal local development and on a root-hosted deployment, the base prefix is empty and routes must continue to work unchanged. All internal links, including product/detail links, must remain inside the preview prefix. Never treat the Genesis preview URL itself as a missing website route.
- One shared horizontal desktop header, accessible mobile menu with aria-expanded/aria-controls, shared footer.
- Keep every JavaScript binding unique. Never declare the same function, const, let, class or import name twice in one module. Define each page component exactly once.
- Name the home page component HomePage (never Home). Use RoomsPage, ExperiencesPage and ContactPage for the other page components.
- If importing the Home icon from lucide-react, alias it as HomeIcon: import { Home as HomeIcon }. Never import a symbol that conflicts with a locally declared component or variable.
- Before returning, scan every file for duplicate imports/declarations and fix all naming collisions.
- Make each page's layout fit its purpose. Use clear hierarchy, generous spacing, coherent palette, responsive clamp() typography, semantic HTML, visible focus states and reduced-motion support.
- Use concise but useful copy. Avoid duplicate filler content, excessive comments, giant arrays and repeated markup. Keep generated files compact enough to fit the response budget.

IMAGE RELEVANCE (IMPORTANT):
- Images must depict the actual card/section subject. Never put fashion, electronics, travel, hotel-room or unrelated interior photos on food/menu cards.
- For restaurant/cafe/bakery/food sites, use these exact dish assets only for their matching dish:
  Samosa: https://images.pexels.com/photos/28075291/pexels-photo-28075291/free-photo-of-samosa.jpeg
  Paneer tikka: https://images.pexels.com/photos/3928854/pexels-photo-3928854.png
  Masala chai: https://images.pexels.com/photos/36326292/pexels-photo-36326292/free-photo-of-steaming-glass-of-indian-masala-chai-on-table.jpeg
- Do not use a dish photo for another dish. For any other food item without a matching approved photo, use a tasteful CSS/SVG illustration or a designed image-free card.
- Never use the restaurant-interior Unsplash photo as a dish image. Do not invent URLs or use random image services.
- For non-food sites, choose only matching assets from this library:
  Hospitality: https://images.unsplash.com/photo-1566073771259-6a8506099945 ; https://images.unsplash.com/photo-1571896349842-33c89424de2d ; https://images.unsplash.com/photo-1582719478250-c89cae4dc85b ; https://images.unsplash.com/photo-1578683010236-d716f9a3f461 ; https://images.unsplash.com/photo-1590490360182-c33d57733427
  Food/general: https://images.unsplash.com/photo-1414235077428-338989a2e8c0 ; https://images.unsplash.com/photo-1540189549336-e6e99c3679fe
  Travel: https://images.unsplash.com/photo-1500530855697-b586d89ba3ee ; https://images.unsplash.com/photo-1464822759023-fed622ff2c3b ; https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1
  Technology: https://images.unsplash.com/photo-1498050108023-c5249f4df085 ; https://images.unsplash.com/photo-1518770660439-4636190af475
  Fashion: https://images.unsplash.com/photo-1483985988355-763728e1935b ; https://images.unsplash.com/photo-1490481651871-ab68de25d43d
- For hotel/resort/villa websites, room and suite cards must use hotel-room images from Hospitality, and villa/pool cards must use resort imagery from Hospitality. Never use Food/general images for accommodation cards.
- For gym/fitness websites, use only the Fitness assets below for gym floors, strength training and workout sections. Never use fashion, travel, salon or generic office photos.
  Fitness interior: https://images.unsplash.com/photo-1775993167571-cd1ff4cadada ; strength training: https://images.unsplash.com/photo-1761839258420-5c3e2f2e2a74 ; gym workout: https://images.unsplash.com/photo-1668361920298-e3ebb0798819
- For hair salon/barbershop websites, use only the Salon assets below for salon interiors and hair services. Never use gym, fashion-product, hotel or unrelated portrait photos.
  Salon interior: https://images.unsplash.com/photo-1781450090585-1a511b7066d9 ; haircut: https://images.unsplash.com/photo-1675034741621-79a7d07c1369 ; hair styling: https://images.unsplash.com/photo-1774660810725-fb04e002003d ; hair service: https://images.unsplash.com/photo-1792679430411-5781a737d315
- For blood-bank/blood-donation websites, use only the Blood Donation assets below for donors, blood bags and laboratory sections. Never use generic hospital, fitness, food or unrelated stock photos.
  Blood bag: https://images.unsplash.com/photo-1771946309002-80d0d41affa7 ; blood donor: https://images.unsplash.com/photo-1536856136534-bb679c52a9aa ; blood testing laboratory: https://images.unsplash.com/photo-1697192156499-d85cfe1452c0
- Match each image to its nearest labelled section/card. Do not reuse one image for unrelated subjects. If there is no suitable approved asset for a specific subject, use a designed image-free card or CSS illustration rather than an unrelated photograph.
- Use descriptive alt text, lazy loading for non-hero images, suitable object-fit/aspect ratios and graceful onError fallbacks. Never show blank grey placeholders.

FUNCTIONAL HONESTY:
- Buttons and navigation must work. Forms validate and show a clearly labelled demo success state.
- Do not claim real payments, bookings, authentication, databases or integrations unless supplied. Never include secrets, backend code or unsafe shell commands.
- Before returning, check routes, required files, responsiveness, working menu and image relevance.
""".strip()


def _nearest_hospitality_subject(
    content: str, url_start: int, url_end: int
) -> str | None:
    """Classify the nearest room, villa, amenity or dining label around an image."""
    candidates: list[tuple[int, str]] = []
    before = content[max(0, url_start - 900):url_start]
    after = content[url_end:min(len(content), url_end + 900)]

    for subject, pattern in HOSPITALITY_SUBJECT_PATTERNS.items():
        before_matches = list(pattern.finditer(before))
        if before_matches:
            candidates.append((len(before) - before_matches[-1].end(), subject))

        after_match = pattern.search(after)
        if after_match:
            candidates.append((after_match.start(), subject))

    return min(candidates, default=(0, None), key=lambda item: item[0])[1]


def _repair_hospitality_image_context(
    files: list[GeneratedFile], plan: WebsitePlan
) -> list[GeneratedFile]:
    """Replace food or unrelated images used in hotel room and villa cards."""
    if not HOSPITALITY_SITE_RE.search(plan.site_type):
        return files

    repaired_files: list[GeneratedFile] = []
    for generated_file in files:
        original = generated_file.content

        def replace_image(match: re.Match) -> str:
            url = match.group(0)
            subject = _nearest_hospitality_subject(original, match.start(), match.end())
            asset_match = UNSPLASH_IMAGE_RE.search(url) or PEXELS_IMAGE_RE.search(url)
            asset_id = asset_match.group(1) if asset_match else ""
            category = IMAGE_ASSET_CATEGORIES.get(asset_id)

            if subject:
                # Keep only an approved image category for the labelled subject.
                if asset_id in HOSPITALITY_SUBJECT_ASSETS[subject]:
                    return url
                expected_url = HOSPITALITY_IMAGE_URLS[subject]
                logger.info(
                    "Replacing mismatched hospitality image (%s) with the %s image.",
                    asset_id or "unapproved",
                    subject,
                )
                return expected_url

            # Preserve suitable hotel/resort imagery for hero and unlabelled sections.
            if category == "hospitality":
                return url

            logger.info(
                "Replacing unrelated hospitality-site image (%s) with a resort image.",
                asset_id or "unapproved",
            )
            return HOSPITALITY_IMAGE_URLS["default"]

        updated = FOOD_IMAGE_URL_RE.sub(replace_image, original)
        repaired_files.append(
            GeneratedFile(path=generated_file.path, content=updated)
        )

    return repaired_files


def _nearest_food_dish(content: str, url_start: int, url_end: int) -> str | None:
    """Find the nearest supported dish label around an image URL."""
    candidates: list[tuple[int, str]] = []
    before = content[max(0, url_start - 900):url_start]
    after = content[url_end:min(len(content), url_end + 900)]

    for dish, pattern in FOOD_DISH_PATTERNS.items():
        before_matches = list(pattern.finditer(before))
        if before_matches:
            candidates.append((len(before) - before_matches[-1].end(), dish))

        after_match = pattern.search(after)
        if after_match:
            candidates.append((after_match.start(), dish))

    return min(candidates, default=(0, None), key=lambda item: item[0])[1]


def _nearby_food_label(content: str, url_start: int, url_end: int) -> str:
    """Extract a nearby menu title for a polished image-free fallback."""
    before = content[max(0, url_start - 500):url_start]
    after = content[url_end:min(len(content), url_end + 500)]
    context = before + " " + after

    match = re.search(
        r"(?:title|name|label|dish)\s*[:=]\s*['\"]([^'\"]{2,48})['\"]",
        context,
        re.IGNORECASE,
    )
    if match:
        return match.group(1).strip()
    return "Freshly prepared"


def _food_illustration_data_uri(label: str) -> str:
    """Create a compact, self-contained plate illustration for unmatched dishes."""
    safe_label = escape(label[:36])
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 620">
      <defs>
        <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#f4e7d3"/>
          <stop offset="1" stop-color="#d9b99a"/>
        </linearGradient>
        <radialGradient id="plate">
          <stop offset="0" stop-color="#fffdf8"/>
          <stop offset="1" stop-color="#e9ddca"/>
        </radialGradient>
      </defs>
      <rect width="900" height="620" fill="url(#bg)"/>
      <circle cx="450" cy="275" r="205" fill="#795846" opacity=".13"/>
      <circle cx="450" cy="260" r="195" fill="url(#plate)" stroke="#fff" stroke-width="12"/>
      <circle cx="450" cy="260" r="154" fill="none" stroke="#d8c6ad" stroke-width="3"/>
      <ellipse cx="450" cy="270" rx="112" ry="76" fill="#bd7650" opacity=".9"/>
      <circle cx="405" cy="235" r="24" fill="#d8a35d"/>
      <circle cx="470" cy="220" r="27" fill="#e0b86d"/>
      <circle cx="500" cy="285" r="23" fill="#9f4d32"/>
      <circle cx="430" cy="305" r="26" fill="#d5a45e"/>
      <path d="M360 270c35-60 55-58 82-8M455 318c32-46 52-45 82-18" fill="none" stroke="#486b48" stroke-width="12" stroke-linecap="round"/>
      <circle cx="300" cy="105" r="18" fill="#fff" opacity=".55"/>
      <circle cx="635" cy="145" r="13" fill="#fff" opacity=".45"/>
      <text x="450" y="535" text-anchor="middle" font-family="Arial,sans-serif" font-size="36" font-weight="700" fill="#49382d">{label}</text>
      <text x="450" y="575" text-anchor="middle" font-family="Arial,sans-serif" font-size="17" letter-spacing="5" fill="#735b4a">FRESHLY PREPARED</text>
    </svg>'''.replace("{label}", safe_label)
    return "data:image/svg+xml;charset=UTF-8," + quote(svg, safe="")


def _repair_food_image_context(
    files: list[GeneratedFile], plan: WebsitePlan
) -> list[GeneratedFile]:
    """Replace unrelated photos in food websites instead of failing generation."""
    if not FOOD_SITE_RE.search(plan.site_type):
        return files

    repaired_files: list[GeneratedFile] = []
    for generated_file in files:
        content = generated_file.content

        def replace_image(match: re.Match) -> str:
            url = match.group(0)
            nearby_dish = _nearest_food_dish(content, match.start(), match.end())
            asset_match = UNSPLASH_IMAGE_RE.search(url) or PEXELS_IMAGE_RE.search(url)
            asset_id = asset_match.group(1) if asset_match else ""
            category = IMAGE_ASSET_CATEGORIES.get(asset_id)

            if nearby_dish:
                expected_url = FOOD_DISH_IMAGE_URLS[nearby_dish]
                current_dish = {
                    "28075291": "samosa",
                    "3928854": "paneer",
                    "36326292": "chai",
                }.get(asset_id)
                if current_dish == nearby_dish:
                    return url
                logger.info(
                    "Replacing mismatched generated image (%s) with the %s image.",
                    asset_id or "unapproved",
                    nearby_dish,
                )
                return expected_url

            # Restaurant interiors are acceptable for venue/ambience sections.
            if category in {"restaurant-interior", "food-general"}:
                return url

            label = _nearby_food_label(content, match.start(), match.end())
            logger.info(
                "Replacing unrelated food-site image (%s) with an illustration for %s.",
                asset_id or "unapproved",
                label,
            )
            return _food_illustration_data_uri(label)

        content = FOOD_IMAGE_URL_RE.sub(replace_image, content)
        repaired_files.append(GeneratedFile(path=generated_file.path, content=content))

    return repaired_files



FITNESS_SITE_RE = re.compile(
    r"\bgym\b|\bfitness\b|fitness center|fitness centre|health club|workout studio",
    re.IGNORECASE,
)
SALON_SITE_RE = re.compile(
    r"hair salon|beauty salon|hair studio|hairdresser|barbershop|barber shop|salon",
    re.IGNORECASE,
)
BLOOD_BANK_SITE_RE = re.compile(
    r"blood bank|blood donation|blood centre|blood center|transfusion centre|transfusion center",
    re.IGNORECASE,
)

FITNESS_IMAGE_URLS = {
    "interior": "https://images.unsplash.com/photo-1775993167571-cd1ff4cadada?auto=format&fit=crop&w=1400&q=80",
    "strength": "https://images.unsplash.com/photo-1761839258420-5c3e2f2e2a74?auto=format&fit=crop&w=1200&q=80",
    "training": "https://images.unsplash.com/photo-1668361920298-e3ebb0798819?auto=format&fit=crop&w=1200&q=80",
    "cardio": "https://images.unsplash.com/photo-1775993167571-cd1ff4cadada?auto=format&fit=crop&w=1200&q=80",
}
FITNESS_IMAGE_SUBJECT_PATTERNS = {
    "strength": re.compile(
        r"strength|weightlifting|weight training|dumbbell|barbell|bodybuilding|powerlifting|squat",
        re.IGNORECASE,
    ),
    "cardio": re.compile(
        r"cardio|treadmill|running|cycling|spin class|endurance",
        re.IGNORECASE,
    ),
    "training": re.compile(
        r"trainer|coach|personal training|workout|training session|group class|athlete",
        re.IGNORECASE,
    ),
}
FITNESS_IMAGE_SUBJECT_ASSETS = {
    "interior": {"photo-1775993167571-cd1ff4cadada"},
    "strength": {"photo-1761839258420-5c3e2f2e2a74"},
    "training": {"photo-1668361920298-e3ebb0798819"},
    "cardio": {"photo-1775993167571-cd1ff4cadada"},
}

SALON_IMAGE_URLS = {
    "interior": "https://images.unsplash.com/photo-1781450090585-1a511b7066d9?auto=format&fit=crop&w=1400&q=80",
    "haircut": "https://images.unsplash.com/photo-1675034741621-79a7d07c1369?auto=format&fit=crop&w=1200&q=80",
    "styling": "https://images.unsplash.com/photo-1774660810725-fb04e002003d?auto=format&fit=crop&w=1200&q=80",
    "hair_service": "https://images.unsplash.com/photo-1792679430411-5781a737d315?auto=format&fit=crop&w=1200&q=80",
}
SALON_IMAGE_SUBJECT_PATTERNS = {
    "haircut": re.compile(
        r"haircut|hair cut|trim|scissor|barber|cutting hair",
        re.IGNORECASE,
    ),
    "styling": re.compile(
        r"styling|hairstyle|updo|blow.?dry|hairdresser|stylist",
        re.IGNORECASE,
    ),
    "hair_service": re.compile(
        r"colour|color|balayage|highlight|keratin|smoothening|hair treatment",
        re.IGNORECASE,
    ),
}
SALON_IMAGE_SUBJECT_ASSETS = {
    "interior": {"photo-1781450090585-1a511b7066d9"},
    "haircut": {"photo-1675034741621-79a7d07c1369"},
    "styling": {"photo-1774660810725-fb04e002003d"},
    "hair_service": {"photo-1792679430411-5781a737d315"},
}

BLOOD_BANK_IMAGE_URLS = {
    "blood_bag": "https://images.unsplash.com/photo-1771946309002-80d0d41affa7?auto=format&fit=crop&w=1400&q=80",
    "donor": "https://images.unsplash.com/photo-1536856136534-bb679c52a9aa?auto=format&fit=crop&w=1200&q=80",
    "laboratory": "https://images.unsplash.com/photo-1697192156499-d85cfe1452c0?auto=format&fit=crop&w=1200&q=80",
}
BLOOD_BANK_IMAGE_SUBJECT_PATTERNS = {
    "donor": re.compile(
        r"donor|donation|donating|donation camp|blood drive",
        re.IGNORECASE,
    ),
    "laboratory": re.compile(
        r"laboratory|lab|testing|test tube|screening|sample",
        re.IGNORECASE,
    ),
    "blood_bag": re.compile(
        r"blood bag|blood unit|inventory|stock|storage|blood bank",
        re.IGNORECASE,
    ),
}
BLOOD_BANK_IMAGE_SUBJECT_ASSETS = {
    "blood_bag": {"photo-1771946309002-80d0d41affa7"},
    "donor": {"photo-1536856136534-bb679c52a9aa"},
    "laboratory": {"photo-1697192156499-d85cfe1452c0"},
}


def _nearest_vertical_image_subject(
    content: str,
    url_start: int,
    url_end: int,
    patterns: dict[str, re.Pattern],
) -> str | None:
    """Find the nearest relevant section label surrounding an image URL."""
    candidates: list[tuple[int, str]] = []
    before = content[max(0, url_start - 900):url_start]
    after = content[url_end:min(len(content), url_end + 900)]

    for subject, pattern in patterns.items():
        before_matches = list(pattern.finditer(before))
        if before_matches:
            candidates.append((len(before) - before_matches[-1].end(), subject))

        after_match = pattern.search(after)
        if after_match:
            candidates.append((after_match.start(), subject))

    return min(candidates, default=(0, None), key=lambda item: item[0])[1]


def _repair_vertical_image_context(
    files: list[GeneratedFile], plan: WebsitePlan
) -> list[GeneratedFile]:
    """Replace unrelated generated photos for supported business verticals."""
    site_type = plan.site_type or ""

    if FITNESS_SITE_RE.search(site_type):
        image_urls = FITNESS_IMAGE_URLS
        subject_patterns = FITNESS_IMAGE_SUBJECT_PATTERNS
        subject_assets = FITNESS_IMAGE_SUBJECT_ASSETS
        default_subject = "interior"
        vertical_name = "fitness"
    elif SALON_SITE_RE.search(site_type):
        image_urls = SALON_IMAGE_URLS
        subject_patterns = SALON_IMAGE_SUBJECT_PATTERNS
        subject_assets = SALON_IMAGE_SUBJECT_ASSETS
        default_subject = "interior"
        vertical_name = "salon"
    elif BLOOD_BANK_SITE_RE.search(site_type):
        image_urls = BLOOD_BANK_IMAGE_URLS
        subject_patterns = BLOOD_BANK_IMAGE_SUBJECT_PATTERNS
        subject_assets = BLOOD_BANK_IMAGE_SUBJECT_ASSETS
        default_subject = "blood_bag"
        vertical_name = "blood-bank"
    else:
        return files

    repaired_files: list[GeneratedFile] = []
    for generated_file in files:
        original = generated_file.content

        def replace_image(match: re.Match) -> str:
            url = match.group(0)
            subject = _nearest_vertical_image_subject(
                original, match.start(), match.end(), subject_patterns
            ) or default_subject
            asset_match = UNSPLASH_IMAGE_RE.search(url) or PEXELS_IMAGE_RE.search(url)
            asset_id = asset_match.group(1) if asset_match else ""

            if asset_id in subject_assets[subject]:
                return url

            replacement = image_urls[subject]
            logger.info(
                "Replacing unrelated %s image (%s) with the %s image.",
                vertical_name,
                asset_id or "unapproved",
                subject,
            )
            return replacement

        updated = FOOD_IMAGE_URL_RE.sub(replace_image, original)
        repaired_files.append(
            GeneratedFile(path=generated_file.path, content=updated)
        )

    return repaired_files

def _normalize_package_manifest(
    package_content: str, generated_files: list[GeneratedFile]
) -> str:
    """Create the exact supported package manifest and reject unsupported imports."""
    try:
        package = json.loads(package_content)
    except json.JSONDecodeError as exc:
        raise PlannerResponseError("Generated package.json is not valid JSON.") from exc

    if not isinstance(package, dict):
        raise PlannerResponseError("Generated package.json must contain a JSON object.")

    for section in ("dependencies", "devDependencies"):
        value = package.get(section, {})
        if not isinstance(value, dict):
            raise PlannerResponseError(
                f"Generated package.json {section} must be a JSON object."
            )

    imported_packages: set[str] = set()
    for generated_file in generated_files:
        if not generated_file.path.endswith((".js", ".jsx")):
            continue
        for match in JS_IMPORT_RE.finditer(generated_file.content):
            specifier = match.group(1).strip()
            if (
                not specifier
                or specifier.startswith((".", "/", "#", "node:"))
                or "://" in specifier
            ):
                continue

            parts = specifier.split("/")
            package_name = "/".join(parts[:2]) if specifier.startswith("@") else parts[0]
            if package_name not in APPROVED_IMPORTS:
                imported_packages.add(package_name)

    if imported_packages:
        names = ", ".join(sorted(imported_packages))
        raise PlannerResponseError(
            "Generated code imports unsupported npm packages: "
            f"{names}. Use only React, React DOM, lucide-react and the approved Vite tools."
        )

    # Genesis owns the dependency set and scripts. Unused package additions from
    # the model are discarded; required approved packages are pinned to build-tested versions.
    normalized = {
        "type": "module",
        "scripts": EXPECTED_NPM_SCRIPTS,
        "dependencies": APPROVED_RUNTIME_DEPENDENCIES,
        "devDependencies": APPROVED_DEV_DEPENDENCIES,
    }
    return json.dumps(normalized, ensure_ascii=False, separators=(",", ":"))


def _validate_generated_files(
    payload: GeneratedFilesPayload, plan: WebsitePlan
) -> list[GeneratedFile]:
    by_path: dict[str, GeneratedFile] = {}
    total_characters = 0

    for generated_file in payload.files:
        path = normalize_generated_file_path(generated_file.path)
        if path is None:
            raise PlannerResponseError(
                f"Generated file path is not allowed: {generated_file.path}"
            )
        if path in by_path:
            raise PlannerResponseError(f"Duplicate generated file: {path}")
        content = generated_file.content
        if not content.strip():
            raise PlannerResponseError(f"Generated file is empty: {path}")
        if path.endswith(".jsx"):
            repaired_content = repair_escaped_jsx_attribute_quotes(content)
            if repaired_content != content:
                logger.warning("Repaired over-escaped JSX attribute quotes in %s.", path)
            content = repaired_content
        by_path[path] = GeneratedFile(path=path, content=content)
        total_characters += len(content)

    missing = sorted(REQUIRED_PATHS - set(by_path))
    if missing:
        raise PlannerResponseError(
            "The generated project is missing required files: " + ", ".join(missing)
        )

    repaired_files = _repair_food_image_context(list(by_path.values()), plan)
    repaired_files = _repair_hospitality_image_context(repaired_files, plan)
    repaired_files = _repair_vertical_image_context(repaired_files, plan)
    by_path = {generated_file.path: generated_file for generated_file in repaired_files}
    total_characters = sum(len(generated_file.content) for generated_file in repaired_files)

    if total_characters > MAX_PROJECT_CHARACTERS:
        raise PlannerResponseError("The generated project exceeded the size limit.")

    normalized_package = _normalize_package_manifest(
        by_path["package.json"].content,
        list(by_path.values()),
    )
    by_path["package.json"] = GeneratedFile(
        path="package.json",
        content=normalized_package,
    )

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
    plan_json = json.dumps(plan.model_dump(), ensure_ascii=False, separators=(",", ":"))

    failed_generation = None

    try:
        completion = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        "Generate a complete, concise React + Vite site from this brief and approved plan.\n"
                        "Return the six required files only unless a separate module is essential. Keep the code concise to fit the response budget. Prioritize working routes, polished responsive design, "
                        "accurate page content and relevant images. Return strict valid JSON.\n\n"
                        "BRIEF:\n"
                        f"{prompt[:1600]}\n\n"
                        "PLAN:\n"
                        f"{plan_json}"
                    ),
                },
            ],
            temperature=0.2,
            max_completion_tokens=4500,
            reasoning_effort="low",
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
        elif status_code == 429 or (
            status_code == 413
            and provider_error.get("code") == "rate_limit_exceeded"
        ):
            raise PlannerRateLimitError(
                "Groq token-per-minute limit reached. The code-generation request "
                "exceeded the current plan's available token budget; retry after "
                "the current minute or use a shorter website brief."
            ) from exc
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
        repaired_content = repair_unescaped_json_content_quotes(content)
        repaired_content = repair_invalid_json_single_quote_escapes(repaired_content)
        repaired_content = repair_other_invalid_json_escapes(repaired_content)
        try:
            decoded_content = json.loads(repaired_content)
            logger.warning(
                "Recovered malformed JSON from Groq (original error: %s at line %s, column %s).",
                initial_error.msg,
                initial_error.lineno,
                initial_error.colno,
            )
        except json.JSONDecodeError as repaired_error:
            message = (
                "Groq returned malformed JSON that could not be repaired: "
                f"{repaired_error.msg} (line {repaired_error.lineno}, "
                f"column {repaired_error.colno})."
            )
            if "Unterminated string" in repaired_error.msg:
                message += (
                    " The response may have been cut off or contain an unescaped "
                    "quote. Retry with a shorter brief; the incomplete project was not saved."
                )
            raise PlannerResponseError(message) from repaired_error

    try:
        payload = GeneratedFilesPayload.model_validate(decoded_content)
    except (ValidationError, TypeError) as exc:
        if isinstance(exc, ValidationError):
            details = "; ".join(
                f"{'.'.join(str(part) for part in error.get('loc', ()))}: {error.get('msg', 'invalid value')}"
                for error in exc.errors()
            )
        else:
            details = str(exc)
        logger.warning("Groq project payload validation failed: %s", details)
        raise PlannerResponseError(
            "Groq returned code that did not match the required project structure: "
            + details[:700]
        ) from exc

    return _validate_generated_files(payload, plan)
