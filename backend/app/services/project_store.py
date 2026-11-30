import json
import shutil
import uuid
from pathlib import Path

from app.schemas import GeneratedFile

PROJECT_ROOT = Path(__file__).resolve().parents[2] / "generated_projects"
ALLOWED_PROJECT_FILES = {
    "package.json",
    "index.html",
    "vite.config.js",
    "src/main.jsx",
    "src/App.jsx",
    "src/styles.css",
    "README.md",
}


def save_generated_project(files: list[GeneratedFile]) -> str:
    """Persist validated generated source under a server-created project ID."""
    project_id = uuid.uuid4().hex[:12]
    project_dir = PROJECT_ROOT / project_id
    project_dir.mkdir(parents=True, exist_ok=False)

    try:
        for generated_file in files:
            if generated_file.path not in ALLOWED_PROJECT_FILES:
                raise ValueError("Generated project contains an unsupported file.")
            relative = Path(generated_file.path)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("Unsafe generated file path.")

            destination = (project_dir / relative).resolve()
            try:
                destination.relative_to(project_dir.resolve())
            except ValueError as exc:
                raise ValueError("Generated file path escapes project directory.") from exc

            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(generated_file.content, encoding="utf-8", newline="\n")

        package_path = project_dir / "package.json"
        package = json.loads(package_path.read_text(encoding="utf-8"))
        if package.get("scripts", {}).get("build") != "vite build":
            raise ValueError("Generated project does not have a valid Vite build script.")

        return project_id
    except Exception:
        shutil.rmtree(project_dir, ignore_errors=True)
        raise


def get_project_directory(project_id: str) -> Path:
    """Resolve a project created by this application; reject traversal input."""
    if not project_id or any(char not in "0123456789abcdef" for char in project_id):
        raise ValueError("Invalid project identifier.")

    candidate = (PROJECT_ROOT / project_id).resolve()
    try:
        candidate.relative_to(PROJECT_ROOT.resolve())
    except ValueError as exc:
        raise ValueError("Invalid project identifier.") from exc
    if not candidate.is_dir():
        raise FileNotFoundError("Generated project was not found.")
    return candidate
