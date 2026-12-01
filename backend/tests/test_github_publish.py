import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from app.services import github_publish


class GitHubPublishTests(unittest.TestCase):
    def make_project(self, root: Path):
        (root / "src").mkdir()
        (root / "dist").mkdir()
        (root / "package.json").write_text(
            json.dumps({"type": "module", "scripts": {"build": "vite build"}}),
            encoding="utf-8",
        )
        (root / "index.html").write_text("<div id='root'></div>", encoding="utf-8")
        (root / "vite.config.js").write_text("export default {};", encoding="utf-8")
        (root / "src" / "main.jsx").write_text("import App from './App.jsx';", encoding="utf-8")
        (root / "src" / "App.jsx").write_text("export default function App() {}", encoding="utf-8")
        (root / "src" / "styles.css").write_text("body { margin: 0; }", encoding="utf-8")
        (root / "dist" / "index.html").write_text("<html></html>", encoding="utf-8")
        (root / "node_modules" / ".bin").mkdir(parents=True)
        (root / "node_modules" / "ignored.js").write_text("ignored", encoding="utf-8")
        (root / "node_modules" / ".bin" / "baseline-browser-mapping").write_text(
            "dependency shim that must never be inspected", encoding="utf-8"
        )

    def test_repository_name_is_safe_and_unique(self):
        name = github_publish._repository_name("Azure Bay Retreat!", "d6d45927221f")
        self.assertEqual(name, "azure-bay-retreat-d6d459")

    def test_source_reader_excludes_build_and_dependency_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.make_project(root)
            entries = github_publish._read_project_source(root)
            paths = {entry["path"] for entry in entries}

        self.assertIn("package.json", paths)
        self.assertIn("src/App.jsx", paths)
        self.assertNotIn("dist/index.html", paths)
        self.assertNotIn("node_modules/ignored.js", paths)

    def test_publish_resumes_empty_repo_and_adds_pages_workflow(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.make_project(root)
            requests_seen = []

            def handler(request):
                requests_seen.append(request)
                path = request.url.path
                method = request.method

                if method == "GET" and path == "/user":
                    return httpx.Response(200, json={"login": "testuser"})
                if method == "GET" and path == "/repos/testuser/azure-bay-retreat-abc123":
                    return httpx.Response(
                        200,
                        json={
                            "full_name": "testuser/azure-bay-retreat-abc123",
                            "description": "Azure Bay Retreat - generated with GENESIS",
                            "size": 0,
                            "default_branch": "main",
                        },
                    )
                if method == "GET" and path.endswith("/git/ref/heads/main"):
                    return httpx.Response(409, json={"message": "Git Repository is empty."})
                if method == "PUT" and path.endswith("/contents/README.md"):
                    payload = json.loads(request.content.decode("utf-8"))
                    self.assertEqual(payload["message"], "Initialize repository for GENESIS publishing")
                    self.assertTrue(payload["content"])
                    return httpx.Response(
                        201,
                        json={"commit": {"sha": "commit-initial"}},
                    )
                if method == "GET" and path.endswith("/git/commits/commit-initial"):
                    return httpx.Response(
                        200,
                        json={"tree": {"sha": "tree-initial"}},
                    )
                if method == "GET" and path.endswith("/pages"):
                    return httpx.Response(404, json={"message": "Not Found"})
                if method == "POST" and path == "/user/repos":
                    return httpx.Response(
                        201,
                        json={
                            "full_name": "testuser/azure-bay-retreat-abc123",
                            "html_url": "https://github.com/testuser/azure-bay-retreat-abc123",
                        },
                    )
                if method == "POST" and path.endswith("/git/trees"):
                    payload = json.loads(request.content.decode("utf-8"))
                    names = [item["path"] for item in payload["tree"]]
                    if ".github/workflows/deploy.yml" in names:
                        self.assertIn("actions/configure-pages@v6", payload["tree"][0]["content"])
                        self.assertIn("actions/upload-pages-artifact@v5", payload["tree"][0]["content"])
                        self.assertIn("actions/deploy-pages@v5", payload["tree"][0]["content"])
                        return httpx.Response(201, json={"sha": "tree-workflow"})
                    self.assertIn("src/App.jsx", names)
                    self.assertEqual(payload["base_tree"], "tree-initial")
                    return httpx.Response(201, json={"sha": "tree-source"})
                if method == "POST" and path.endswith("/git/commits"):
                    payload = json.loads(request.content.decode("utf-8"))
                    if payload["message"] == "Add or update generated website source":
                        return httpx.Response(201, json={"sha": "commit-source"})
                    self.assertEqual(payload["parents"], ["commit-source"])
                    return httpx.Response(201, json={"sha": "commit-workflow"})
                if method == "POST" and path.endswith("/git/refs"):
                    return httpx.Response(201, json={"ref": "refs/heads/main"})
                if method == "POST" and path.endswith("/pages"):
                    payload = json.loads(request.content.decode("utf-8"))
                    self.assertEqual(payload["build_type"], "workflow")
                    return httpx.Response(
                        201,
                        json={"html_url": "https://testuser.github.io/azure-bay-retreat-abc123/"},
                    )
                if method == "PATCH" and path.endswith("/git/refs/heads/main"):
                    return httpx.Response(200, json={"ref": "refs/heads/main"})
                return httpx.Response(404, json={"message": f"Unexpected request: {method} {path}"})

            real_client = httpx.Client
            transport = httpx.MockTransport(handler)
            with (
                patch.object(github_publish, "get_project_directory", return_value=root),
                patch.object(
                    github_publish.httpx,
                    "Client",
                    side_effect=lambda **kwargs: real_client(transport=transport, **kwargs),
                ),
            ):
                result = github_publish.publish_project(
                    "d6d45927221f",
                    "Azure Bay Retreat",
                    "test-token",
                    "public",
                )

        self.assertEqual(result["status"], "queued")
        self.assertEqual(result["owner"], "testuser")
        self.assertEqual(result["commit_sha"], "commit-workflow")
        self.assertIn("/actions", result["actions_url"])
        self.assertTrue(any(req.method == "PUT" and req.url.path.endswith("/contents/README.md") for req in requests_seen))
        self.assertTrue(any(req.method == "POST" and req.url.path.endswith("/pages") for req in requests_seen))
        self.assertTrue(any(req.method == "PATCH" and req.url.path.endswith("/git/refs/heads/main") for req in requests_seen))
        self.assertFalse(any(req.method == "POST" and req.url.path == "/user/repos" for req in requests_seen))


    def test_403_error_reports_exact_github_endpoint_and_required_permissions(self):
        def handler(request):
            return httpx.Response(
                403,
                json={"message": "Resource not accessible by personal access token"},
                headers={
                    "X-Accepted-GitHub-Permissions": "pages=write, administration=write"
                },
            )

        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            with self.assertRaises(github_publish.GitHubPublishError) as caught:
                github_publish._api_request(
                    client,
                    "POST",
                    "/repos/testuser/test-site/pages",
                    expected=(201,),
                    payload={"build_type": "workflow"},
                )

        message = str(caught.exception)
        self.assertIn("POST /repos/testuser/test-site/pages", message)
        self.assertIn("Resource not accessible by personal access token", message)
        self.assertIn("Pages: write AND Administration: write", message)
        self.assertIn("pages=write, administration=write", message)

    def test_publish_requires_token(self):
        with self.assertRaisesRegex(github_publish.GitHubPublishError, "GITHUB_TOKEN"):
            github_publish.publish_project("d6d45927221f", "Test Site", "")


if __name__ == "__main__":
    unittest.main()
