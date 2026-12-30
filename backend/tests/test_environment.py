"""Validate configuration with the public template and synthetic credentials only."""

import os
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from pydantic import ValidationError

from app.core.config import Settings

BACKEND = Path(__file__).resolve().parents[1]
EXAMPLE = BACKEND / ".env.example"


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, clear=True))
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.local = self.root / ".env"
        self.local.write_text(
            "AI_PROVIDER=mock\nOPENAI_API_KEY=local-only\nOBJECTS_DIR=data/objects\n"
            "DATABASE_URL=local-database\nREDIS_URL=local-cache\n",
            encoding="utf8",
        )

    def test_example_documents_each_setting_once(self):
        self.assertEqual(Settings.model_config["env_file"], BACKEND / ".env")
        names = re.findall(
            r"^(?:# )?([A-Z0-9_]+)=", EXAMPLE.read_text(encoding="utf8"), re.MULTILINE
        )
        self.assertCountEqual(names, [name.upper() for name in Settings.model_fields])

    def test_example_keeps_paid_and_external_services_off(self):
        cfg = Settings(_env_file=EXAMPLE, _secrets_dir=())
        self.assertEqual(cfg.work_mode, "development")
        self.assertTrue(cfg.simulated)
        self.assertFalse(cfg.openai_enabled)
        self.assertIsNone(cfg.openai_api_key)
        self.assertIsNone(cfg.database_url)
        self.assertIsNone(cfg.redis_url)
        self.assertEqual(cfg.mail_backend, "disabled")
        self.assertEqual(cfg.signup_mode, "closed")
        self.assertIn(cfg.public_origin, cfg.origins)
        self.assertEqual(cfg.objects_dir, BACKEND / "data/objects")
        for provider in ("google", "microsoft", "github"):
            self.assertIsNone(getattr(cfg, f"{provider}_client_secret"))

    def test_mount_overrides_development_file_and_process_overrides_mount(self):
        folder = self.root / "private"
        folder.mkdir()
        (folder / "database_url").write_text("mounted", encoding="utf8")
        cfg = Settings(_env_file=self.local, _secrets_dir=folder)
        self.assertTrue(cfg.database_url and cfg.database_url.get_secret_value() == "mounted")
        os.environ["DATABASE_URL"] = "process"
        cfg = Settings(_env_file=self.local, _secrets_dir=folder)
        self.assertTrue(cfg.database_url and cfg.database_url.get_secret_value() == "process")

    def test_test_mode_is_independent_of_developer_resources(self):
        explicit = Settings(work_mode="test", _env_file=self.local, _secrets_dir=())
        os.environ["WORK_MODE"] = "test"
        inherited = Settings(_env_file=self.local, _secrets_dir=())
        for cfg in (explicit, inherited):
            self.assertIsNone(cfg.database_url)
            self.assertIsNone(cfg.redis_url)
            self.assertIsNone(cfg.openai_api_key)
            self.assertIsNone(cfg.objects_dir)
            self.assertFalse(cfg.simulated)

    def test_production_requires_its_own_connections(self):
        os.environ.update(WORK_MODE="production", AI_PROVIDER="disabled")
        with self.assertRaisesRegex(ValidationError, "Produção requer PostgreSQL"):
            Settings(origins=["https://example.org"], _env_file=self.local, _secrets_dir=())
