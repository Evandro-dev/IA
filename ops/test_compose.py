"""Check the Compose configuration without starting services or reading local credentials."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ops.compose_cli import EXAMPLE, ROOT, compose_args


class ComposeTests(unittest.TestCase):
    def test_validation_uses_example_even_with_private_settings_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIn(EXAMPLE, compose_args(root))
            (root / "backend").mkdir()
            (root / "backend/.env").touch()
            self.assertIn("backend/.env", compose_args(root))
            test = compose_args(root, validation=True)
            self.assertIn(EXAMPLE, test)
            self.assertIn("ia-validation", test)

    @unittest.skipUnless(shutil.which("docker"), "Requires Docker Compose")
    def test_only_public_tuning_values_reach_the_local_services(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = Path(tmp) / "settings.env"
            env.write_text(
                "SESSION_HOURS=11\nSTORAGE_USER_MIB=1024\nOPENAI_ENABLED=true\n"
                "AI_PROVIDER=openai\nOPENAI_API_KEY=synthetic-secret\n"
                "DATABASE_URL=synthetic-secret\nREDIS_URL=synthetic-secret\n"
                "GOOGLE_CLIENT_SECRET=synthetic-secret\nSMTP_PASSWORD=synthetic-secret\n",
                encoding="utf8",
            )
            with patch.dict(os.environ):
                for name in ("SESSION_HOURS", "STORAGE_USER_MIB"):
                    os.environ.pop(name, None)
                result = subprocess.run(
                    [
                        "docker",
                        "compose",
                        "--env-file",
                        str(env),
                        "-f",
                        "compose.yaml",
                        "config",
                        "--format",
                        "json",
                    ],
                    cwd=ROOT,
                    check=True,
                    capture_output=True,
                    timeout=25,
                )
        self.assertFalse(b"synthetic-secret" in result.stdout)
        services = json.loads(result.stdout)["services"]
        for service in ("api", "worker", "migrate"):
            environment = services[service]["environment"]
            self.assertEqual(environment["SESSION_HOURS"], "11")
            self.assertEqual(environment["STORAGE_USER_MIB"], "1024")
            self.assertEqual(environment["OPENAI_ENABLED"], "false")
            self.assertEqual(environment["AI_PROVIDER"], "mock")
            self.assertNotIn("DATABASE_URL", environment)
            self.assertNotIn("REDIS_URL", environment)
            self.assertNotIn("OPENAI_API_KEY", environment)
