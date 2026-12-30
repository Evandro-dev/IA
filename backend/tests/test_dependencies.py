"""Keep the hashed Docker install in sync with the development lockfile."""

import shutil
import subprocess
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]


def requirements(text: str) -> list[str]:
    return [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]


class DependencyTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("uv"), "Install uv to verify the Docker export")
    def test_docker_requirements_match_the_locked_runtime(self):
        export = subprocess.run(
            [
                "uv",
                "export",
                "--offline",
                "--locked",
                "--no-dev",
                "--no-emit-project",
                "--no-header",
            ],
            cwd=BACKEND,
            check=True,
            capture_output=True,
            encoding="utf8",
            timeout=30,
        )
        committed = (BACKEND / "requirements.txt").read_text(encoding="utf8")
        self.assertEqual(requirements(committed), requirements(export.stdout))
