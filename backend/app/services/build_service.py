import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from app.services.project_store import get_project_directory

NODE_IMAGE = "node:22-alpine"
EXPECTED_DEPENDENCIES = {
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "lucide-react": "^0.468.0",
}
EXPECTED_DEV_DEPENDENCIES = {
    "vite": "^6.0.5",
    "@vitejs/plugin-react": "^4.3.4",
}
EXPECTED_SCRIPTS = {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview",
}


class BuildEnvironmentError(Exception):
    """Raised when the local Docker build environment is unavailable."""


class BuildInputError(Exception):
    """Raised when a generated project is missing or unsafe to build."""


class BuildFailedError(Exception):
    """Raised when dependency installation or the production build fails."""


def _tail(value: str, limit: int = 8000) -> str:
    return (value or "")[-limit:].strip()


def _validate_project(project_dir: Path) -> None:
    required = (
        "package.json",
        "index.html",
        "vite.config.js",
        "src/main.jsx",
        "src/App.jsx",
        "src/styles.css",
    )
    for relative in required:
        path = project_dir / relative
        if not path.is_file() or path.is_symlink():
            raise BuildInputError(f"Required project file is missing or invalid: {relative}")

    try:
        package = json.loads((project_dir / "package.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BuildInputError("The generated package.json is not valid JSON.") from exc

    if not isinstance(package, dict):
        raise BuildInputError("The generated package.json must be a JSON object.")
    if package.get("type") != "module":
        raise BuildInputError('The generated package.json must set "type": "module".')
    if package.get("scripts") != EXPECTED_SCRIPTS:
        raise BuildInputError("The generated project has unsupported npm scripts.")
    if package.get("dependencies") != EXPECTED_DEPENDENCIES:
        raise BuildInputError("The generated project contains unapproved runtime dependencies.")
    if package.get("devDependencies") != EXPECTED_DEV_DEPENDENCIES:
        raise BuildInputError("The generated project contains unapproved build dependencies.")

    allowed_keys = {
        "name", "version", "private", "type", "scripts",
        "dependencies", "devDependencies",
    }
    if set(package) - allowed_keys:
        raise BuildInputError("The generated package.json contains unsupported configuration.")


def _docker_command(project_dir: Path, network: str, command: str) -> list[str]:
    source_path = str(project_dir.resolve())
    return [
        "docker", "run", "--rm",
        "--network", network,
        "--memory", "1g",
        "--cpus", "1.0",
        "--pids-limit", "128",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--user", "1000:1000",
        "--read-only",
        "--tmpfs", "/tmp:rw,nosuid,nodev,size=512m",
        "--mount", f"type=bind,source={source_path},target=/workspace",
        "--workdir", "/workspace",
        "--env", "HOME=/tmp",
        NODE_IMAGE,
        "sh", "-lc", command,
    ]


def _run_docker(project_dir: Path, network: str, command: str, timeout: int) -> str:
    try:
        result = subprocess.run(
            _docker_command(project_dir, network, command),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise BuildFailedError(
            f"The isolated build exceeded its {timeout}-second time limit. "
            "Try building again after closing other heavy applications."
        ) from exc
    except OSError as exc:
        raise BuildEnvironmentError("Docker could not be started on this computer.") from exc

    output = "\n".join(part for part in (result.stdout, result.stderr) if part).strip()
    if result.returncode != 0:
        raise BuildFailedError(_tail(output) or "The isolated build process failed.")
    return _tail(output, 4000)


def _dependency_installation_is_current(project_dir: Path) -> bool:
    """Reuse installed packages when they match this project's package.json."""
    package_path = project_dir / "package.json"
    lock_path = project_dir / "package-lock.json"
    installed_lock_path = project_dir / "node_modules" / ".package-lock.json"
    marker_path = project_dir / ".genesis-dependencies.sha256"

    try:
        expected_hash = hashlib.sha256(package_path.read_bytes()).hexdigest()
        installed_hash = marker_path.read_text(encoding="utf-8").strip()
    except OSError:
        return False

    return (
        installed_hash == expected_hash
        and lock_path.is_file()
        and installed_lock_path.is_file()
        and not lock_path.is_symlink()
        and not installed_lock_path.is_symlink()
    )


def _validate_build_output(project_dir: Path) -> None:
    dist_dir = (project_dir / "dist").resolve()
    try:
        dist_dir.relative_to(project_dir.resolve())
    except ValueError as exc:
        raise BuildFailedError("The build output path is unsafe.") from exc

    index_file = dist_dir / "index.html"
    if not index_file.is_file() or index_file.is_symlink():
        raise BuildFailedError("Vite finished without creating dist/index.html.")

    file_count = 0
    total_bytes = 0
    for path in dist_dir.rglob("*"):
        if path.is_symlink():
            raise BuildFailedError("The build produced an unsupported symbolic link.")
        if path.is_file():
            file_count += 1
            total_bytes += path.stat().st_size
            if file_count > 500 or total_bytes > 40 * 1024 * 1024:
                raise BuildFailedError("The generated website is too large to preview safely.")


def build_generated_project(project_id: str) -> dict[str, str]:
    """Install approved packages and build the app in a restricted Docker container."""
    try:
        project_dir = get_project_directory(project_id)
    except (ValueError, FileNotFoundError) as exc:
        raise BuildInputError("The generated project was not found. Generate it again.") from exc

    _validate_project(project_dir)

    docker = shutil.which("docker")
    if not docker:
        raise BuildEnvironmentError(
            "Docker Desktop is required for safe build validation. Install Docker Desktop, "
            "start it, and retry the build."
        )

    try:
        info = subprocess.run(
            [docker, "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise BuildEnvironmentError(
            "Docker Desktop is not responding. Start Docker Desktop and retry."
        ) from exc
    if info.returncode != 0:
        raise BuildEnvironmentError(
            "Docker Desktop is not running. Start Docker Desktop and retry."
        )

    if _dependency_installation_is_current(project_dir):
        install_output = "Reusing previously installed project dependencies."
    else:
        # Keep the npm cache and generated lockfile so retries do not have to
        # download the same packages again. node_modules is rebuilt only when
        # the package.json fingerprint changes or the prior install is incomplete.
        install_output = _run_docker(
            project_dir,
            "bridge",
            "rm -rf node_modules package-lock.json && npm install --ignore-scripts --no-audit --no-fund --cache /workspace/.npm-cache",
            300,
        )
        package_hash = hashlib.sha256(
            (project_dir / "package.json").read_bytes()
        ).hexdigest()
        (project_dir / ".genesis-dependencies.sha256").write_text(
            package_hash,
            encoding="utf-8",
        )

    build_output = _run_docker(
        project_dir,
        "none",
        "npm run build",
        180,
    )
    _validate_build_output(project_dir)

    combined = "\n".join(part for part in (install_output, build_output) if part)
    return {
        "status": "built",
        "project_id": project_id,
        "preview_path": f"/api/projects/{project_id}/preview/",
        "build_output": _tail(combined, 6000),
    }
