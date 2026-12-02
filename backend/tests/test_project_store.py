import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.schemas import GeneratedFile
from app.services import project_store


class ProjectStoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.root_patcher = patch.object(project_store, "PROJECT_ROOT", self.root)
        self.root_patcher.start()
        self.files = [
            GeneratedFile(path="package.json", content=json.dumps({
                "type": "module",
                "scripts": {"build": "vite build"},
                "name": "azure-bay-retreat",
            })),
            GeneratedFile(path="index.html", content="<div id='root'></div>"),
            GeneratedFile(path="vite.config.js", content="export default {};"),
            GeneratedFile(path="src/main.jsx", content="import App from './App.jsx';"),
            GeneratedFile(path="src/App.jsx", content="export default function App() { return null; }"),
            GeneratedFile(path="src/styles.css", content="body { margin: 0; }"),
        ]
        self.plan = {
            "project_name": "Azure Bay Retreat",
            "site_type": "Hotel website",
            "tagline": "Experience Oceanic Elegance",
            "summary": "A sample resort website.",
            "target_audience": "Travelers",
            "content_tone": "Elegant",
            "pages": [],
            "key_features": ["Rooms", "Gallery", "Contact"],
            "design_direction": {
                "visual_style": "Luxury",
                "color_palette": ["navy", "white", "gold"],
                "typography": "Modern",
                "layout_description": "Wide layouts",
                "motion_and_interactions": ["Hover"],
            },
            "responsive_requirements": ["Mobile", "Desktop"],
        }

    def tearDown(self):
        self.root_patcher.stop()
        self.temporary.cleanup()

    def test_save_and_reopen_preserves_metadata_and_source(self):
        project_id = project_store.save_generated_project(
            self.files,
            "Azure Bay Retreat",
            "Create a luxury resort website.",
            self.plan,
        )

        project = project_store.get_generated_project(project_id)

        self.assertEqual(project["project_name"], "Azure Bay Retreat")
        self.assertEqual(project["prompt"], "Create a luxury resort website.")
        self.assertEqual(project["plan"]["project_name"], "Azure Bay Retreat")
        self.assertEqual(project["activity"][0]["event_type"], "created")
        self.assertEqual(project["activity"][0]["message"], "Project created")
        self.assertEqual({item.path for item in project["files"]}, {
            "package.json", "index.html", "vite.config.js",
            "src/main.jsx", "src/App.jsx", "src/styles.css",
        })
        self.assertFalse(project["build_ready"])

    def test_list_projects_includes_metadata_and_build_status(self):
        project_id = project_store.save_generated_project(
            self.files, "Azure Bay Retreat", "A resort website.", self.plan
        )
        project_dir = project_store.get_project_directory(project_id)
        (project_dir / "dist").mkdir()
        (project_dir / "dist" / "index.html").write_text("<html></html>", encoding="utf-8")

        projects = project_store.list_generated_projects()

        self.assertEqual(len(projects), 1)
        self.assertEqual(projects[0]["project_id"], project_id)
        self.assertEqual(projects[0]["project_name"], "Azure Bay Retreat")
        self.assertTrue(projects[0]["build_ready"])
        self.assertFalse(projects[0]["published"])
        self.assertEqual(projects[0]["activity"][0]["event_type"], "created")

    def test_rename_project_updates_name_and_timestamp(self):
        project_id = project_store.save_generated_project(
            self.files, "Old name", "A site.", self.plan
        )

        result = project_store.rename_generated_project(project_id, "New project name")
        project = project_store.get_generated_project(project_id)

        self.assertEqual(result["project_name"], "New project name")
        self.assertEqual(project["project_name"], "New project name")
        self.assertEqual(project["activity"][0]["event_type"], "renamed")
        self.assertIn("Old name", project["activity"][0]["message"])

    def test_activity_is_recorded_newest_first_and_limited_to_40(self):
        project_id = project_store.save_generated_project(
            self.files, "Activity site", "A site.", self.plan
        )

        project_store.record_project_activity(project_id, "opened", "Project opened")
        for number in range(45):
            project_store.record_project_activity(
                project_id, "build_succeeded", f"Build {number}"
            )

        project = project_store.get_generated_project(project_id)

        self.assertEqual(len(project["activity"]), 40)
        self.assertEqual(project["activity"][0]["message"], "Build 44")
        self.assertEqual(project["activity"][-1]["message"], "Build 5")

    def test_publish_metadata_records_queued_event(self):
        project_id = project_store.save_generated_project(
            self.files, "Publish site", "A site.", self.plan
        )
        project_store.set_project_published(project_id, {
            "repository_url": "https://github.com/example/site",
            "website_url": "https://example.github.io/site/",
        })

        project = project_store.get_generated_project(project_id)

        self.assertEqual(project["activity"][0]["event_type"], "publish_queued")
        self.assertEqual(project["activity"][0]["message"], "GitHub Pages deployment queued")
        self.assertTrue(project["activity"][1]["event_type"] == "created")

    def test_update_source_file_persists_content_invalidates_preview_and_records_history(self):
        project_id = project_store.save_generated_project(
            self.files, "Editable site", "A site.", self.plan
        )
        project_dir = project_store.get_project_directory(project_id)
        dist_dir = project_dir / "dist"
        dist_dir.mkdir()
        (dist_dir / "index.html").write_text("<html></html>", encoding="utf-8")

        result = project_store.update_generated_project_file(
            project_id,
            "src/App.jsx",
            "export default function App() { return <h1>Updated</h1>; }",
        )
        reopened = project_store.get_generated_project(project_id)

        updated_file = next(item for item in reopened["files"] if item.path == "src/App.jsx")
        self.assertIn("Updated", updated_file.content)
        self.assertFalse(result["build_ready"])
        self.assertFalse((dist_dir / "index.html").exists())
        self.assertEqual(reopened["activity"][0]["event_type"], "file_updated")
        self.assertEqual(reopened["activity"][0]["message"], "Updated src/App.jsx")

    def test_source_editor_rejects_package_and_unsafe_paths(self):
        project_id = project_store.save_generated_project(
            self.files, "Editable site", "A site.", self.plan
        )

        for path in ("package.json", "../outside.jsx", "src/missing.jsx"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    project_store.update_generated_project_file(project_id, path, "changed")

    def test_source_editor_rejects_excessive_file_and_project_sizes(self):
        project_id = project_store.save_generated_project(
            self.files, "Editable site", "A site.", self.plan
        )
        with self.assertRaises(ValueError):
            project_store.update_generated_project_file(project_id, "src/App.jsx", "x" * 50_001)

    def test_editing_marks_an_existing_published_site_as_outdated(self):
        project_id = project_store.save_generated_project(
            self.files, "Published site", "A site.", self.plan
        )
        project_store.set_project_published(project_id, {
            "repository_url": "https://github.com/example/site",
            "website_url": "https://example.github.io/site/",
        })

        project_store.update_generated_project_file(
            project_id, "src/styles.css", "body { color: navy; }"
        )
        self.assertTrue(project_store.get_generated_project(project_id)["published_outdated"])

        project_store.set_project_published(project_id, {
            "repository_url": "https://github.com/example/site",
            "website_url": "https://example.github.io/site/",
        })
        self.assertFalse(project_store.get_generated_project(project_id)["published_outdated"])

    def test_replace_project_text_updates_jsx_and_html_and_records_one_event(self):
        project_files = [
            GeneratedFile(
                path="src/App.jsx",
                content='export default function App() { return <><h1>Old Hotel</h1><p>Old Hotel</p></>; }',
            ),
            GeneratedFile(
                path="index.html",
                content="<html><head><title>Old Hotel</title></head></html>",
            ),
        ]
        project_id = project_store.save_generated_project(
            self.files + project_files, "Text site", "A site.", self.plan
        )
        project_dir = project_store.get_project_directory(project_id)
        dist_dir = project_dir / "dist"
        dist_dir.mkdir()
        (dist_dir / "index.html").write_text("<html>old build</html>", encoding="utf-8")

        result = project_store.replace_project_text(
            project_id, "Old Hotel", "New Resort"
        )
        reopened = project_store.get_generated_project(project_id)
        by_path = {item.path: item.content for item in reopened["files"]}

        self.assertEqual(result["replacements"], 3)
        self.assertEqual(result["files_changed"], 2)
        self.assertIn("New Resort", by_path["src/App.jsx"])
        self.assertIn("<title>New Resort</title>", by_path["index.html"])
        self.assertFalse(result["build_ready"])
        self.assertFalse((dist_dir / "index.html").exists())
        self.assertEqual(reopened["activity"][0]["event_type"], "text_replaced")

    def test_replace_project_text_returns_zero_when_no_phrase_matches(self):
        project_id = project_store.save_generated_project(
            self.files, "Text site", "A site.", self.plan
        )
        result = project_store.replace_project_text(project_id, "No such text", "Replacement")
        self.assertEqual(result["replacements"], 0)
        self.assertEqual(result["files_changed"], 0)
        self.assertEqual(len(project_store.get_generated_project(project_id)["activity"]), 1)

    def test_replace_project_text_rejects_empty_or_oversized_find_text(self):
        project_id = project_store.save_generated_project(
            self.files, "Text site", "A site.", self.plan
        )
        for phrase in ("", " " * 301):
            with self.subTest(phrase_length=len(phrase)):
                with self.assertRaises(ValueError):
                    project_store.replace_project_text(project_id, phrase, "Replacement")

    def test_delete_project_removes_its_directory(self):
        project_id = project_store.save_generated_project(
            self.files, "A project", "A site.", self.plan
        )
        project_dir = project_store.get_project_directory(project_id)

        project_store.delete_generated_project(project_id)

        self.assertFalse(project_dir.exists())
        with self.assertRaises(project_store.ProjectNotFoundError):
            project_store.get_generated_project(project_id)

    def test_legacy_project_without_metadata_is_still_listed(self):
        project_id = "abc123def456"
        project_dir = self.root / project_id
        project_dir.mkdir()
        (project_dir / "README.md").write_text("# Older Resort Site\n", encoding="utf-8")
        (project_dir / "package.json").write_text(
            json.dumps({"scripts": {"build": "vite build"}}), encoding="utf-8"
        )

        projects = project_store.list_generated_projects()

        self.assertEqual(len(projects), 1)
        self.assertEqual(projects[0]["project_name"], "Older Resort Site")

    def test_invalid_project_id_is_rejected(self):
        with self.assertRaises(ValueError):
            project_store.get_project_directory("../outside")


if __name__ == "__main__":
    unittest.main()
