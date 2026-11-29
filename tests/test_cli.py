import unittest
from unittest.mock import patch

from src.cli import run_scan


class CliTests(unittest.TestCase):
    @patch("src.cli.VulnerabilityClassifierEngine")
    @patch("src.cli.extract_code_candidates", return_value=[])
    @patch("src.cli.discover_project_structure")
    def test_invalid_standard_is_rejected(self, discover, extract, classifier):
        discover.return_value = {
            "project_name": "project", "root_path": ".", "total_services": 0,
            "microservices": {}, "analyzable_files": [], "total_files": 0,
        }
        with self.assertRaises(ValueError):
            run_scan(".", "invalid", "json", "reports")
        classifier.return_value.predict_candidates.assert_not_called()


if __name__ == "__main__":
    unittest.main()
