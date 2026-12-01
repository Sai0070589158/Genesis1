import base64
import os
import re
import stat
from pathlib import Path

import httpx

from app.schemas import normalize_generated_file_path
from app.services.project_store import get_project_directory

GITHUB_API = "https://api.github.com"
API_VERSION = "2022-11-28"

DEPLOY_WORKFLOW = """name: Build and deploy to GitHub Pages

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: true

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Check out source
        uses: actions/checkout@v7
      - name: Set up Node.js
        uses: actions/setup-node@v7
        with:
          node-version: 22
      - name: Configure GitHub Pages
        uses: actions/configure-pages@v6
      - name: Install dependencies
        run: npm install --no-audit --no-fund
      - name: Build website
        run: npm run build
      - name: Add SPA route fallback
        run: cp dist/index.html dist/404.html
      - name: Upload website artifact
        uses: actions/upload-pages-artifact@v5
        with:
          path: dist

  deploy:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    needs: build
    steps:
      - name: Deploy to GitHub Pages
        id: deployment
        uses: actions/deploy-pages@v5
"""


class GitHubPublishError(Exception):
    """Raised when GitHub repository creation or Pages deployment setup fails."""


def _api_request(
    client: httpx.Client,
    method: str,
    path: str,
    *,
    expected: tuple[int, ...] = (200,),
    payload: dict | None = None,
    return_status: bool = False,
) -> dict | tuple[dict, int]:
    try:
        response = client.request(
            method,
            GITHUB_API + path,
            json=payload,
        )
    except httpx.HTTPError as exc:
        raise GitHubPublishError(
            "Could not reach GitHub. Check your internet connection and try again."
        ) from exc

    try:
        data = response.json() if response.content else {}
    except ValueError:
        data = {}

    if response.status_code not in expected:
        message = data.get("message") if isinstance(data, dict) else None
        if response.status_code == 401:
            message = (
                "GitHub rejected GITHUB_TOKEN. Check that the token is valid, "
                "has not expired, and belongs to the selected resource owner."
            )
        elif response.status_code == 403:
            api_message = message or "GitHub denied the requested operation."
            accepted_permissions = response.headers.get(
                "X-Accepted-GitHub-Permissions", ""
            )
            if method == "POST" and path == "/user/repos":
                required = "Repository creation: write (or Administration: write)."
            elif path.endswith("/pages"):
                required = (
                    "Pages: write AND Administration: write are both required "
                    "to create a GitHub Pages site."
                )
            elif path.endswith("/git/trees"):
                workflow_tree = any(
                    str(item.get("path", "")).startswith(".github/workflows/")
                    for item in (payload or {}).get("tree", [])
                    if isinstance(item, dict)
                )
                required = (
                    "Contents: write AND Workflows: write are required to add "
                    "the GitHub Actions workflow."
                    if workflow_tree
                    else "Contents: write is required to upload the generated source."
                )
            elif path.endswith("/git/commits"):
                required = "Contents: write is required to create a source commit."
            elif "/git/refs/" in path or path.endswith("/git/refs"):
                required = (
                    "Contents: write is required; Workflows: write is also needed "
                    "to update the ref after adding a workflow file."
                )
            else:
                required = (
                    "Check Repository creation, Contents, Workflows, Pages and "
                    "Administration permissions for this publishing operation."
                )
            message = (
                f"GitHub denied {method} {path} (HTTP 403): {api_message} "
                f"Required permission: {required}"
            )
            if accepted_permissions:
                message += f" GitHub accepted permissions: {accepted_permissions}."
        elif response.status_code == 404:
            message = (
                "GitHub could not find the requested resource or your token cannot "
                "access it. Check the resource owner and repository access scope."
            )
        elif not message:
            message = f"GitHub API returned HTTP {response.status_code}."
        raise GitHubPublishError(str(message))

    result = data if isinstance(data, dict) else {}
    return (result, response.status_code) if return_status else result


def _repository_name(project_name: str, project_id: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", project_name.lower()).strip("-")
    slug = slug[:72].strip("-") or "genesis-website"
    return f"{slug}-{project_id[:6]}"


def _read_project_source(project_dir: Path) -> list[dict]:
    """Read only publishable project sources without traversing build/dependency folders."""
    entries: list[dict] = []
    total_bytes = 0
    excluded_directories = {
        "node_modules",
        "dist",
        ".git",
        ".npm-cache",
        ".venv",
        "__pycache__",
    }

    def raise_walk_error(error: OSError) -> None:
        raise GitHubPublishError(
            "Could not inspect the generated source folder. Close applications "
            "that may be locking project files and try publishing again."
        ) from error

    for current, directory_names, file_names in os.walk(
        project_dir,
        topdown=True,
        followlinks=False,
        onerror=raise_walk_error,
    ):
        current_path = Path(current)
        relative_directory = current_path.relative_to(project_dir)

        # Only root-level generated files and src/ are part of the published app.
        # Prune dependency/build folders before os.walk can inspect their contents.
        allowed_directories: list[str] = []
        for directory_name in directory_names:
            if directory_name.lower() in excluded_directories:
                continue
            if not relative_directory.parts and directory_name != "src":
                continue
            if directory_name.startswith("."):
                continue

            directory_path = current_path / directory_name
            try:
                if directory_path.is_symlink():
                    continue
            except OSError:
                continue
            allowed_directories.append(directory_name)
        directory_names[:] = allowed_directories

        for file_name in file_names:
            file_path = current_path / file_name
            relative = file_path.relative_to(project_dir).as_posix()
            normalized = normalize_generated_file_path(relative)
            if normalized is None:
                continue

            try:
                file_mode = file_path.lstat().st_mode
            except OSError as exc:
                raise GitHubPublishError(
                    f"Could not read generated source file: {relative}"
                ) from exc

            # lstat() checks the entry itself, so a symlink is never followed.
            if not stat.S_ISREG(file_mode):
                continue

            try:
                content = file_path.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                raise GitHubPublishError(
                    f"Could not read generated source file: {relative}"
                ) from exc

            total_bytes += len(content.encode("utf-8"))
            if total_bytes > 180_000:
                raise GitHubPublishError("The source project is too large to publish.")
            entries.append(
                {
                    "path": normalized,
                    "mode": "100644",
                    "type": "blob",
                    "content": content,
                }
            )

    if not any(item["path"] == "package.json" for item in entries):
        raise GitHubPublishError("The generated project is missing package.json.")
    if not any(item["path"] == "src/App.jsx" for item in entries):
        raise GitHubPublishError("The generated project is missing src/App.jsx.")
    if len(entries) > 20:
        raise GitHubPublishError("The generated project contains too many source files.")

    return entries


def publish_project(
    project_id: str,
    project_name: str,
    github_token: str,
    default_visibility: str = "public",
) -> dict[str, str]:
    """Create a GitHub repository, push source, and queue GitHub Pages deployment."""
    token = github_token.strip()
    if not token:
        raise GitHubPublishError(
            "GitHub publishing is not configured. Add GITHUB_TOKEN to backend/.env and restart the API."
        )

    try:
        project_dir = get_project_directory(project_id)
    except (ValueError, FileNotFoundError) as exc:
        raise GitHubPublishError("The generated project was not found. Generate it again.") from exc

    if not (project_dir / "dist" / "index.html").is_file():
        raise GitHubPublishError("Build and preview the website successfully before publishing.")

    source_entries = _read_project_source(project_dir)
    repo_name = _repository_name(project_name, project_id)
    is_private = default_visibility.strip().lower() == "private"

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": API_VERSION,
        "User-Agent": "GENESIS-AI-Website-Generator",
    }

    with httpx.Client(headers=headers, timeout=40.0) as client:
        user = _api_request(client, "GET", "/user")
        owner = user.get("login")
        if not owner:
            raise GitHubPublishError("GitHub did not return the authenticated account name.")

        repo_full_name = f"{owner}/{repo_name}"
        expected_description = f"{project_name} - generated with GENESIS"
        existing_repository = _api_request(
            client,
            "GET",
            f"/repos/{repo_full_name}",
            expected=(200, 404),
        )
        if existing_repository.get("full_name"):
            # A previous publish attempt may have created the repository and
            # then stopped before pushing source. Reuse only Genesis-marked repos.
            if existing_repository.get("description") != expected_description:
                raise GitHubPublishError(
                    f"The repository {repo_full_name} already exists and is not "
                    "marked as a GENESIS project. Rename the project and try again."
                )
            repository = existing_repository
        else:
            repository = _api_request(
                client,
                "POST",
                "/user/repos",
                expected=(201,),
                payload={
                    "name": repo_name,
                    "description": expected_description,
                    "private": is_private,
                    "auto_init": True,
                    "has_issues": False,
                    "has_projects": False,
                    "has_wiki": False,
                },
            )
            repo_full_name = repository.get("full_name") or repo_full_name

        branch_name = repository.get("default_branch") or "main"

        # GitHub returns HTTP 409 from Git Database endpoints when a repository
        # has no commits. Initialize it through the Contents API as GitHub documents.
        main_ref, ref_status = _api_request(
            client,
            "GET",
            f"/repos/{repo_full_name}/git/ref/heads/{branch_name}",
            expected=(200, 404, 409),
            return_status=True,
        )
        parent_commit_sha = None
        base_tree_sha = None

        if ref_status == 409:
            starter_readme = (
                f"# {project_name}\n\n"
                "This repository was initialized by GENESIS so the generated "
                "website source can be published.\n"
            )
            bootstrap = _api_request(
                client,
                "PUT",
                f"/repos/{repo_full_name}/contents/README.md",
                expected=(201,),
                payload={
                    "message": "Initialize repository for GENESIS publishing",
                    "content": base64.b64encode(
                        starter_readme.encode("utf-8")
                    ).decode("ascii"),
                },
            )
            parent_commit_sha = bootstrap.get("commit", {}).get("sha")
            if not parent_commit_sha:
                raise GitHubPublishError(
                    "GitHub initialized the repository but did not return its first commit."
                )
            refreshed_repository = _api_request(
                client,
                "GET",
                f"/repos/{repo_full_name}",
            )
            branch_name = refreshed_repository.get("default_branch") or branch_name
            current_commit = _api_request(
                client,
                "GET",
                f"/repos/{repo_full_name}/git/commits/{parent_commit_sha}",
            )
            base_tree_sha = current_commit.get("tree", {}).get("sha")
            if not base_tree_sha:
                raise GitHubPublishError(
                    "GitHub initialized the repository but did not return its root tree."
                )
        elif ref_status == 200 and isinstance(main_ref.get("object"), dict):
            parent_commit_sha = main_ref["object"].get("sha")
            if parent_commit_sha:
                current_commit = _api_request(
                    client,
                    "GET",
                    f"/repos/{repo_full_name}/git/commits/{parent_commit_sha}",
                )
                base_tree_sha = current_commit.get("tree", {}).get("sha")

        source_tree_payload = {"tree": source_entries}
        if base_tree_sha:
            source_tree_payload["base_tree"] = base_tree_sha
        source_tree = _api_request(
            client,
            "POST",
            f"/repos/{repo_full_name}/git/trees",
            expected=(201,),
            payload=source_tree_payload,
        )
        source_commit = _api_request(
            client,
            "POST",
            f"/repos/{repo_full_name}/git/commits",
            expected=(201,),
            payload={
                "message": "Add or update generated website source",
                "tree": source_tree["sha"],
                "parents": [parent_commit_sha] if parent_commit_sha else [],
            },
        )

        if parent_commit_sha:
            _api_request(
                client,
                "PATCH",
                f"/repos/{repo_full_name}/git/refs/heads/{branch_name}",
                expected=(200,),
                payload={"sha": source_commit["sha"], "force": False},
            )
        else:
            _api_request(
                client,
                "POST",
                f"/repos/{repo_full_name}/git/refs",
                expected=(201,),
                payload={
                    "ref": f"refs/heads/{branch_name}",
                    "sha": source_commit["sha"],
                },
            )

        # Pages may already exist if a previous attempt got past configuration.
        pages = _api_request(
            client,
            "GET",
            f"/repos/{repo_full_name}/pages",
            expected=(200, 404),
        )
        if not pages.get("html_url"):
            pages = _api_request(
                client,
                "POST",
                f"/repos/{repo_full_name}/pages",
                expected=(201,),
                payload={
                    "build_type": "workflow",
                    "source": {"branch": branch_name, "path": "/"},
                },
            )

        workflow_tree = _api_request(
            client,
            "POST",
            f"/repos/{repo_full_name}/git/trees",
            expected=(201,),
            payload={
                "base_tree": source_tree["sha"],
                "tree": [
                    {
                        "path": ".github/workflows/deploy.yml",
                        "mode": "100644",
                        "type": "blob",
                        "content": DEPLOY_WORKFLOW.replace(
                            "branches: [main]",
                            f"branches: [{branch_name}]",
                        ),
                    }
                ],
            },
        )
        workflow_commit = _api_request(
            client,
            "POST",
            f"/repos/{repo_full_name}/git/commits",
            expected=(201,),
            payload={
                "message": "Add or update GitHub Pages deployment workflow",
                "tree": workflow_tree["sha"],
                "parents": [source_commit["sha"]],
            },
        )
        _api_request(
            client,
            "PATCH",
            f"/repos/{repo_full_name}/git/refs/heads/{branch_name}",
            expected=(200,),
            payload={"sha": workflow_commit["sha"], "force": False},
        )

    html_url = repository.get("html_url") or f"https://github.com/{repo_full_name}"
    pages_url = pages.get("html_url") or f"https://{owner}.github.io/{repo_name}/"
    return {
        "status": "queued",
        "owner": owner,
        "repository_name": repo_name,
        "repository_url": html_url,
        "website_url": pages_url,
        "actions_url": f"https://github.com/{repo_full_name}/actions",
        "workflow_path": ".github/workflows/deploy.yml",
        "commit_sha": workflow_commit["sha"],
    }
