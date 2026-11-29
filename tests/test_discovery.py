import tempfile
import unittest
from pathlib import Path

from src.scanner.discovery import discover_project_structure


class DiscoveryTests(unittest.TestCase):
    def test_includes_dependency_manifests_and_api_definitions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            service = root / "service"
            service.mkdir()
            for filename in ["package.json", "requirements.txt", "pom.xml", "openapi.json", "swagger.yaml"]:
                (service / filename).write_text("{}", encoding="utf-8")

            files = discover_project_structure(str(root))["analyzable_files"]
            names = {file_info["name"] for file_info in files}

        self.assertTrue({"package.json", "requirements.txt", "pom.xml", "openapi.json", "swagger.yaml"} <= names)


if __name__ == "__main__":
    unittest.main()
