import unittest

from pydantic import ValidationError

from app.schemas import (
    GeneratedFilesPayload,
    normalize_generated_file_path,
)


class GeneratedProjectPathTests(unittest.TestCase):
    def test_all_required_root_paths_are_supported(self):
        for path in (
            "package.json",
            "index.html",
            "vite.config.js",
            "src/main.jsx",
            "src/App.jsx",
            "src/styles.css",
            "README.md",
        ):
            with self.subTest(path=path):
                self.assertEqual(normalize_generated_file_path(path), path)

    def test_supports_react_pages_components_and_data_modules(self):
        for path in (
            "src/pages/About.jsx",
            "src/components/Navbar.jsx",
            "src/components/ui/HeroCard.jsx",
            "src/data/menu.json",
            "src/styles/theme.css",
            "src/assets/brand.svg",
        ):
            with self.subTest(path=path):
                self.assertEqual(normalize_generated_file_path(path), path)

    def test_normalizes_windows_separators(self):
        self.assertEqual(
            normalize_generated_file_path(r"src\\pages\\About.jsx"),
            "src/pages/About.jsx",
        )

    def test_rejects_paths_outside_src_and_the_root_allowlist(self):
        for path in (
            "../secret.py",
            "public/redirect.html",
            "backend/app/main.py",
            "package-lock.json",
        ):
            with self.subTest(path=path):
                self.assertIsNone(normalize_generated_file_path(path))

    def test_rejects_traversal_hidden_and_runtime_directories(self):
        for path in (
            "src/../secret.jsx",
            "src/pages/../../secret.jsx",
            "src/.env.jsx",
            "src/node_modules/library.js",
            "src/dist/bundle.js",
        ):
            with self.subTest(path=path):
                self.assertIsNone(normalize_generated_file_path(path))

    def test_rejects_unsupported_extensions_and_excessive_depth(self):
        for path in (
            "src/pages/About.tsx",
            "src/assets/photo.png",
            "src/a/b/c/d/e/f/TooDeep.jsx",
        ):
            with self.subTest(path=path):
                self.assertIsNone(normalize_generated_file_path(path))

    def test_payload_accepts_eleven_generated_files(self):
        paths = [
            "package.json",
            "index.html",
            "vite.config.js",
            "src/main.jsx",
            "src/App.jsx",
            "src/styles.css",
            "README.md",
            "src/pages/Home.jsx",
            "src/pages/About.jsx",
            "src/components/Navbar.jsx",
            "src/components/Footer.jsx",
        ]
        payload = GeneratedFilesPayload.model_validate(
            {
                "files": [
                    {"path": path, "content": "export default {}; "}
                    for path in paths
                ]
            }
        )
        self.assertEqual(len(payload.files), 11)

    def test_payload_still_rejects_more_than_twenty_files(self):
        files = [
            {"path": f"src/pages/Page{i}.jsx", "content": "export default {}; "}
            for i in range(21)
        ]
        with self.assertRaises(ValidationError):
            GeneratedFilesPayload.model_validate({"files": files})


if __name__ == "__main__":
    unittest.main()
