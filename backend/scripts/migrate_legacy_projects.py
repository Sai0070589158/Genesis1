"""Safely assign legacy local Genesis projects to an authenticated owner.

Dry-run by default. Pass --apply only after reviewing the proposed changes.
"""
import argparse
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from app.services.project_store import METADATA_FILE, PROJECT_ROOT


def project_name(project_dir: Path, metadata: dict) -> str:
    current = metadata.get("project_name")
    if isinstance(current, str) and current.strip():
        return current.strip()[:60]
    readme = project_dir / "README.md"
    try:
        first = readme.read_text(encoding="utf-8").splitlines()[0].strip()
        if first.startswith("# ") and first[2:].strip():
            return first[2:].strip()[:60]
    except (OSError, UnicodeError, IndexError):
        pass
    try:
        package = json.loads((project_dir / "package.json").read_text(encoding="utf-8"))
        name = package.get("name")
        if isinstance(name, str) and name.strip():
            return name.strip().replace("-", " ").title()[:60]
    except (OSError, UnicodeError, json.JSONDecodeError, AttributeError):
        pass
    return "Untitled website"


def load_metadata(project_dir: Path) -> dict:
    path = project_dir / METADATA_FILE
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{project_dir.name}: metadata must be a JSON object")
    return data


def migrate(owner_id: str, apply: bool) -> int:
    if not PROJECT_ROOT.is_dir():
        raise SystemExit(f"Project storage folder not found: {PROJECT_ROOT}")

    changed = 0
    for project_dir in sorted(PROJECT_ROOT.iterdir()):
        if not project_dir.is_dir():
            continue
        if len(project_dir.name) != 12 or not all(c in "0123456789abcdef" for c in project_dir.name):
            print(f"SKIP {project_dir.name}: unexpected folder name")
            continue
        package_path = project_dir / "package.json"
        if not package_path.is_file():
            print(f"SKIP {project_dir.name}: package.json missing")
            continue

        try:
            metadata = load_metadata(project_dir)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            print(f"ERROR {project_dir.name}: {exc}")
            continue

        existing_owner = metadata.get("owner_id")
        if existing_owner and existing_owner != owner_id:
            print(f"CONFLICT {project_dir.name}: already assigned to another owner; unchanged")
            continue
        if existing_owner == owner_id:
            print(f"UNCHANGED {project_dir.name}: already assigned to this account")
            continue

        stat = project_dir.stat()
        created = metadata.get("created_at") or datetime.fromtimestamp(stat.st_ctime, timezone.utc).isoformat()
        updated = metadata.get("updated_at") or datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat()
        metadata.setdefault("project_name", project_name(project_dir, metadata))
        if not isinstance(metadata.get("project_name"), str) or not metadata["project_name"].strip():
            metadata["project_name"] = project_name(project_dir, metadata)
        metadata.setdefault("prompt", "")
        metadata.setdefault("plan", None)
        metadata.setdefault("created_at", created)
        metadata.setdefault("updated_at", updated)
        metadata.setdefault("published_project", None)
        metadata.setdefault("published_outdated", False)
        metadata.setdefault("activity", [])
        metadata["owner_id"] = owner_id

        print(f"{'APPLY' if apply else 'DRY-RUN'} {project_dir.name}: {metadata['project_name']}")
        if apply:
            target = project_dir / METADATA_FILE
            fd, temporary_name = tempfile.mkstemp(prefix=METADATA_FILE + ".", suffix=".tmp", dir=project_dir)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    json.dump(metadata, handle, ensure_ascii=False, indent=2)
                    handle.write("\\n")
                os.replace(temporary_name, target)
            finally:
                if os.path.exists(temporary_name):
                    os.unlink(temporary_name)
        changed += 1

    print(f"Projects {'updated' if apply else 'ready to update'}: {changed}")
    return changed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner-id", required=True, help="Supabase user UUID")
    parser.add_argument("--apply", action="store_true", help="Write metadata changes; otherwise dry-run")
    args = parser.parse_args()
    migrate(args.owner_id.strip(), args.apply)
