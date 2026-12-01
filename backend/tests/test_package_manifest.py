import json
import unittest

from app.agents.code_generator import (
    APPROVED_DEV_DEPENDENCIES,
    APPROVED_RUNTIME_DEPENDENCIES,
    _normalize_package_manifest,
)
from app.agents.planner import PlannerResponseError
from app.schemas import GeneratedFile


class GeneratedPackageManifestTests(unittest.TestCase):
    def make_package(self, dependencies=None, dev_dependencies=None):
        return json.dumps(
            {
                "type": "module",
                "scripts": {"dev": "vite", "build": "vite build", "preview": "vite preview"},
                "dependencies": dependencies or {
                    "react": "^18.3.1",
                    "react-dom": "^18.3.1",
                    "lucide-react": "^0.468.0",
                    "framer-motion": "^11.0.0",
                },
                "devDependencies": dev_dependencies or {
                    "vite": "^6.0.5",
                    "@vitejs/plugin-react": "^4.3.4",
                    "some-unused-tool": "^1.0.0",
                },
            }
        )

    def test_removes_unused_unapproved_dependencies_and_pins_versions(self):
        result = _normalize_package_manifest(
            self.make_package(),
            [
                GeneratedFile(
                    path="src/App.jsx",
                    content='import React from "react"; import { ArrowRight } from "lucide-react";',
                ),
                GeneratedFile(
                    path="vite.config.js",
                    content='import { defineConfig } from "vite"; import react from "@vitejs/plugin-react";',
                ),
            ],
        )
        package = json.loads(result)

        self.assertEqual(package["dependencies"], APPROVED_RUNTIME_DEPENDENCIES)
        self.assertEqual(package["devDependencies"], APPROVED_DEV_DEPENDENCIES)
        self.assertEqual(
            package["scripts"],
            {"dev": "vite", "build": "vite build", "preview": "vite preview"},
        )

    def test_rejects_unapproved_package_imports_with_package_name(self):
        with self.assertRaisesRegex(PlannerResponseError, "framer-motion"):
            _normalize_package_manifest(
                self.make_package(),
                [
                    GeneratedFile(
                        path="src/App.jsx",
                        content='import { motion } from "framer-motion";',
                    )
                ],
            )

    def test_allows_react_deep_imports_and_dynamic_import_of_approved_packages(self):
        result = _normalize_package_manifest(
            self.make_package(),
            [
                GeneratedFile(
                    path="src/App.jsx",
                    content=(
                        'import { createRoot } from "react-dom/client";'
                        'const loadIcons = () => import("lucide-react");'
                    ),
                )
            ],
        )
        package = json.loads(result)
        self.assertEqual(package["dependencies"], APPROVED_RUNTIME_DEPENDENCIES)

    def test_rejects_invalid_dependency_sections(self):
        with self.assertRaisesRegex(PlannerResponseError, "dependencies"):
            _normalize_package_manifest(
                json.dumps({"dependencies": [], "devDependencies": {}}),
                [],
            )


if __name__ == "__main__":
    unittest.main()
