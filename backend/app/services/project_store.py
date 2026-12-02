import json
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.schemas import GeneratedFile, normalize_generated_file_path

PROJECT_ROOT = Path(__file__).resolve().parents[2] / "generated_projects"
METADATA_FILE = ".genesis-project.json"


class ProjectNotFoundError(FileNotFoundError):
    """Raised when a generated project does not exist."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _metadata_path(project_dir: Path) -> Path:
    return project_dir / METADATA_FILE


def _read_metadata(project_dir: Path) -> dict[str, Any]:
    path = _metadata_path(project_dir)
    try:
        metadata = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        metadata = {}
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("Project metadata is unreadable. The project may be damaged.") from exc
    if not isinstance(metadata, dict):
        raise ValueError("Project metadata has an invalid format.")
    return metadata


def _write_metadata(project_dir: Path, metadata: dict[str, Any]) -> None:
    path = _metadata_path(project_dir)
    temporary_path = project_dir / (METADATA_FILE + ".tmp")
    try:
        temporary_path.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary_path.replace(path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink(missing_ok=True)


def _legacy_project_name(project_dir: Path) -> str:
    readme_path = project_dir / "README.md"
    try:
        first_line = readme_path.read_text(encoding="utf-8").splitlines()[0].strip()
        if first_line.startswith("# "):
            return first_line[2:].strip()[:60] or "Untitled website"
    except (OSError, IndexError, UnicodeError):
        pass
    try:
        package = json.loads((project_dir / "package.json").read_text(encoding="utf-8"))
        package_name = package.get("name")
        if isinstance(package_name, str) and package_name.strip():
            return package_name.strip().replace("-", " ").title()[:60]
    except (OSError, json.JSONDecodeError, AttributeError):
        pass
    return "Untitled website"


def _project_metadata(project_dir: Path) -> dict[str, Any]:
    metadata = _read_metadata(project_dir)
    stat_result = project_dir.stat()
    created_at = metadata.get("created_at") or datetime.fromtimestamp(
        stat_result.st_ctime, timezone.utc
    ).isoformat()
    updated_at = metadata.get("updated_at") or datetime.fromtimestamp(
        stat_result.st_mtime, timezone.utc
    ).isoformat()
    activity = metadata.get("activity", [])
    if not isinstance(activity, list):
        activity = []
    activity = [
        item for item in activity
        if isinstance(item, dict)
        and isinstance(item.get("event_type"), str)
        and isinstance(item.get("message"), str)
        and isinstance(item.get("occurred_at"), str)
    ][-40:]
    return {
        "project_name": metadata.get("project_name") or _legacy_project_name(project_dir),
        "prompt": metadata.get("prompt") or "",
        "plan": metadata.get("plan"),
        "created_at": created_at,
        "updated_at": updated_at,
        "published_project": metadata.get("published_project"),
        "published_outdated": bool(
            isinstance(metadata.get("published_project"), dict)
            and metadata["published_project"].get("website_url")
            and metadata.get("published_outdated", False)
        ),
        "activity": list(reversed(activity)),
    }


def _append_activity(
    project_dir: Path,
    metadata: dict[str, Any],
    event_type: str,
    message: str,
    *,
    update_timestamp: bool = False,
) -> None:
    activity = metadata.get("activity", [])
    if not isinstance(activity, list):
        activity = []
    activity.append({
        "event_type": event_type,
        "message": message[:240],
        "occurred_at": _now(),
    })
    metadata["activity"] = activity[-40:]
    if update_timestamp:
        metadata["updated_at"] = _now()
    _write_metadata(project_dir, metadata)


def record_project_activity(
    project_id: str,
    event_type: str,
    message: str,
    *,
    update_timestamp: bool = False,
) -> None:
    """Record a workspace event without changing generated source files."""
    if event_type not in {
        "opened", "build_succeeded", "build_failed", "publish_failed",
        "file_updated", "text_replaced"
    }:
        raise ValueError("Unsupported project activity type.")
    project_dir = get_project_directory(project_id)
    metadata = _read_metadata(project_dir)
    _append_activity(
        project_dir,
        metadata,
        event_type,
        message,
        update_timestamp=update_timestamp,
    )


def save_generated_project(
    files: list[GeneratedFile],
    project_name: str = "Untitled website",
    prompt: str = "",
    plan: dict[str, Any] | None = None,
    owner_id: str | None = None,
) -> str:
    """Persist validated source files and project metadata under a server-created ID."""
    PROJECT_ROOT.mkdir(parents=True, exist_ok=True)
    project_id = uuid.uuid4().hex[:12]
    project_dir = PROJECT_ROOT / project_id
    project_dir.mkdir(parents=True, exist_ok=False)

    try:
        for generated_file in files:
            normalized_path = normalize_generated_file_path(generated_file.path)
            if normalized_path is None:
                raise ValueError("Generated project contains an unsupported file.")
            relative = Path(normalized_path)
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

        now = _now()
        _write_metadata(
            project_dir,
            {
                "project_name": project_name.strip()[:60] or "Untitled website",
                "owner_id": owner_id,
                "prompt": prompt[:6000],
                "plan": plan,
                "created_at": now,
                "updated_at": now,
                "published_project": None,
                "published_outdated": False,
                "activity": [{
                    "event_type": "created",
                    "message": "Project created",
                    "occurred_at": now,
                }],
            },
        )
        return project_id
    except Exception:
        shutil.rmtree(project_dir, ignore_errors=True)
        raise


def get_project_directory(project_id: str) -> Path:
    """Resolve a project created by this application; reject traversal input."""
    if (
        not project_id
        or len(project_id) != 12
        or any(char not in "0123456789abcdef" for char in project_id)
    ):
        raise ValueError("Invalid project identifier.")

    unresolved_candidate = PROJECT_ROOT / project_id
    if unresolved_candidate.is_symlink():
        raise ProjectNotFoundError("Generated project was not found.")
    candidate = unresolved_candidate.resolve()
    try:
        candidate.relative_to(PROJECT_ROOT.resolve())
    except ValueError as exc:
        raise ValueError("Invalid project identifier.") from exc
    if not candidate.is_dir() or candidate.is_symlink():
        raise ProjectNotFoundError("Generated project was not found.")
    return candidate


def list_generated_projects(owner_id: str | None = None) -> list[dict[str, Any]]:
    """Return project cards, optionally restricted to one authenticated owner."""
    PROJECT_ROOT.mkdir(parents=True, exist_ok=True)
    projects: list[dict[str, Any]] = []
    for project_dir in PROJECT_ROOT.iterdir():
        if project_dir.is_symlink() or not project_dir.is_dir():
            continue
        project_id = project_dir.name
        if len(project_id) != 12 or any(char not in "0123456789abcdef" for char in project_id):
            continue
        if not (project_dir / "package.json").is_file():
            continue

        metadata = _project_metadata(project_dir)
        raw_metadata = _read_metadata(project_dir)
        if owner_id is not None and raw_metadata.get("owner_id") != owner_id:
            continue
        published = metadata.get("published_project")
        dist_index = project_dir / "dist" / "index.html"
        projects.append(
            {
                "project_id": project_id,
                "project_name": metadata["project_name"],
                "created_at": metadata["created_at"],
                "updated_at": metadata["updated_at"],
                "build_ready": dist_index.is_file(),
                "published": isinstance(published, dict) and bool(published.get("website_url")),
                "website_url": published.get("website_url") if isinstance(published, dict) else None,
                "repository_url": published.get("repository_url") if isinstance(published, dict) else None,
                "published_outdated": metadata["published_outdated"],
                "activity": metadata["activity"],
            }
        )
    projects.sort(key=lambda item: item["updated_at"], reverse=True)
    return projects


def assert_project_owner(project_id: str, owner_id: str) -> None:
    """Reject access unless the project metadata belongs to the authenticated user."""
    if not isinstance(owner_id, str) or not owner_id.strip():
        raise ValueError("A valid project owner is required.")
    project_dir = get_project_directory(project_id)
    metadata = _read_metadata(project_dir)
    if metadata.get("owner_id") != owner_id:
        raise ProjectNotFoundError("Generated project was not found.")


def get_generated_project(project_id: str, owner_id: str | None = None) -> dict[str, Any]:
    """Load a project record and its safe generated source files for reopening."""
    project_dir = get_project_directory(project_id)
    if owner_id is not None:
        assert_project_owner(project_id, owner_id)
    metadata = _project_metadata(project_dir)
    files: list[GeneratedFile] = []

    for current, directory_names, file_names in os.walk(
        project_dir,
        topdown=True,
        followlinks=False,
    ):
        current_path = Path(current)
        directory_names[:] = [
            name for name in directory_names
            if name.lower() not in {"node_modules", "dist", ".git", "__pycache__"}
            and not name.startswith(".")
        ]
        for file_name in file_names:
            file_path = current_path / file_name
            relative = file_path.relative_to(project_dir).as_posix()
            normalized = normalize_generated_file_path(relative)
            if normalized is None or file_path.is_symlink():
                continue
            try:
                content = file_path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                continue
            files.append(GeneratedFile(path=normalized, content=content))

    files.sort(key=lambda item: item.path)
    return {
        "project_id": project_id,
        **metadata,
        "build_ready": (project_dir / "dist" / "index.html").is_file(),
        "files": files,
    }


def update_generated_project_file(
    project_id: str,
    file_path: str,
    content: str,
) -> dict[str, Any]:
    """Update one existing source file without invoking any AI service."""
    if not isinstance(file_path, str) or not isinstance(content, str):
        raise ValueError("A valid source file path and text content are required.")

    normalized = normalize_generated_file_path(file_path)
    if normalized is None or not normalized.startswith("src/"):
        raise ValueError("Only existing source files under src/ can be edited.")
    if len(content) > 50_000:
        raise ValueError("A source file cannot exceed 50,000 characters.")
    if chr(0) in content:
        raise ValueError("Source content contains an unsupported null character.")

    project_dir = get_project_directory(project_id)
    relative = Path(normalized)
    target = project_dir / relative

    # Reject symlinks at every level, even if they resolve back inside this project.
    current = project_dir
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("Symbolic links cannot be edited.")

    resolved_target = target.resolve()
    try:
        resolved_target.relative_to(project_dir.resolve())
    except ValueError as exc:
        raise ValueError("The selected source path escapes the project directory.") from exc

    if not resolved_target.is_file() or resolved_target.is_symlink():
        raise ValueError("The selected source file does not exist.")

    project = get_generated_project(project_id)
    existing_file = next(
        (item for item in project["files"] if item.path == normalized),
        None,
    )
    if existing_file is None:
        raise ValueError("The selected source file is not part of this project.")

    total_characters = sum(len(item.content) for item in project["files"])
    if total_characters - len(existing_file.content) + len(content) > 180_000:
        raise ValueError("The project source exceeds the 180,000-character limit.")

    temporary_path = resolved_target.with_name(
        f".{resolved_target.name}.{uuid.uuid4().hex}.tmp"
    )
    try:
        temporary_path.write_text(content, encoding="utf-8")
        temporary_path.replace(resolved_target)
    finally:
        temporary_path.unlink(missing_ok=True)

    # A previous preview no longer represents the saved source.
    dist_dir = project_dir / "dist"
    if dist_dir.is_symlink():
        dist_dir.unlink(missing_ok=True)
    elif dist_dir.is_dir():
        shutil.rmtree(dist_dir)

    metadata = _read_metadata(project_dir)
    published = metadata.get("published_project")
    metadata["published_outdated"] = bool(
        isinstance(published, dict) and published.get("website_url")
    )
    _append_activity(
        project_dir,
        metadata,
        "file_updated",
        f"Updated {normalized}",
        update_timestamp=True,
    )
    return {
        "project_id": project_id,
        "file_path": normalized,
        "updated_at": metadata["updated_at"],
        "build_ready": False,
        "published_outdated": metadata["published_outdated"],
    }


def replace_project_text(
    project_id: str,
    find_text: str,
    replace_text: str,
) -> dict[str, Any]:
    """Replace an exact phrase in editable website content without using AI."""
    if not isinstance(find_text, str) or not isinstance(replace_text, str):
        raise ValueError("Find and replacement text must be strings.")
    if not find_text or not find_text.strip():
        raise ValueError("Enter the exact text you want to find.")
    if len(find_text) > 300 or len(replace_text) > 1000:
        raise ValueError("Find text is limited to 300 characters and replacement text to 1,000.")
    if chr(0) in find_text or chr(0) in replace_text:
        raise ValueError("Text contains an unsupported null character.")
    if find_text == replace_text:
        raise ValueError("The replacement text is identical to the original text.")

    project_dir = get_project_directory(project_id)
    project = get_generated_project(project_id)
    editable_files: list[GeneratedFile] = []
    total_replacements = 0
    for item in project["files"]:
        suffix = Path(item.path).suffix.lower()
        if not (
            item.path == "index.html"
            or (item.path.startswith("src/") and suffix in {".jsx", ".js"})
        ):
            continue
        count = item.content.count(find_text)
        if count:
            editable_files.append(
                GeneratedFile(
                    path=item.path,
                    content=item.content.replace(find_text, replace_text),
                )
            )
            total_replacements += count

    if not editable_files:
        return {
            "project_id": project_id,
            "replacements": 0,
            "files_changed": 0,
            "updated_at": _project_metadata(project_dir)["updated_at"],
            "build_ready": (project_dir / "dist" / "index.html").is_file(),
            "published_outdated": _project_metadata(project_dir)["published_outdated"],
            "files": [],
        }

    current_total = sum(len(item.content) for item in project["files"])
    updated_total = current_total
    for changed in editable_files:
        original = next(item for item in project["files"] if item.path == changed.path)
        updated_total += len(changed.content) - len(original.content)
    if updated_total > 180_000:
        raise ValueError("The updated project would exceed the 180,000-character source limit.")

    staged: list[tuple[Path, Path]] = []
    try:
        for item in editable_files:
            target = project_dir / Path(item.path)
            current = project_dir
            for part in Path(item.path).parts:
                current = current / part
                if current.is_symlink():
                    raise ValueError("Symbolic links cannot be edited.")
            resolved = target.resolve()
            try:
                resolved.relative_to(project_dir.resolve())
            except ValueError as exc:
                raise ValueError("A source path escapes the project directory.") from exc
            if not resolved.is_file() or resolved.is_symlink():
                raise ValueError(f"The source file {item.path} is no longer available.")
            temporary = resolved.with_name(f".{resolved.name}.{uuid.uuid4().hex}.tmp")
            temporary.write_text(item.content, encoding="utf-8")
            staged.append((temporary, resolved))
        for temporary, target in staged:
            temporary.replace(target)
    finally:
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)

    dist_dir = project_dir / "dist"
    if dist_dir.is_symlink():
        dist_dir.unlink(missing_ok=True)
    elif dist_dir.is_dir():
        shutil.rmtree(dist_dir)

    metadata = _read_metadata(project_dir)
    published = metadata.get("published_project")
    metadata["published_outdated"] = bool(
        isinstance(published, dict) and published.get("website_url")
    )
    _append_activity(
        project_dir,
        metadata,
        "text_replaced",
        f"Replaced text in {len(editable_files)} file(s) ({total_replacements} occurrence(s))",
        update_timestamp=True,
    )
    return {
        "project_id": project_id,
        "replacements": total_replacements,
        "files_changed": len(editable_files),
        "updated_at": metadata["updated_at"],
        "build_ready": False,
        "published_outdated": metadata["published_outdated"],
        "files": editable_files,
    }


def rename_generated_project(project_id: str, project_name: str) -> dict[str, Any]:
    """Rename a project without changing its generated source."""
    clean_name = project_name.strip()
    if not 2 <= len(clean_name) <= 60:
        raise ValueError("Project name must contain between 2 and 60 characters.")
    project_dir = get_project_directory(project_id)
    metadata = _read_metadata(project_dir)
    old_name = metadata.get("project_name") or _legacy_project_name(project_dir)
    metadata["project_name"] = clean_name
    metadata["updated_at"] = _now()
    _append_activity(
        project_dir,
        metadata,
        "renamed",
        f"Renamed from '{old_name}' to '{clean_name}'",
    )
    return {
        "project_id": project_id,
        "project_name": clean_name,
        "updated_at": metadata["updated_at"],
    }


def set_project_published(project_id: str, published_project: dict[str, Any]) -> None:
    """Persist repository and website links after a successful publish request."""
    project_dir = get_project_directory(project_id)
    metadata = _read_metadata(project_dir)
    metadata["published_project"] = published_project
    metadata["published_outdated"] = False
    metadata["updated_at"] = _now()
    _append_activity(
        project_dir,
        metadata,
        "publish_queued",
        "GitHub Pages deployment queued",
    )


def delete_generated_project(project_id: str) -> None:
    """Delete only the validated project directory."""
    project_dir = get_project_directory(project_id)
    shutil.rmtree(project_dir)
