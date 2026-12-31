import io
import os
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tools.contracts import ci, sources
from tools.contracts.runtime import ROOT, AuditError
from tools.contracts.snapshots import encode

SHA = "a" * 40


class AutomationTests(unittest.TestCase):
    def setUp(self):
        self.log = self.enterContext(redirect_stdout(io.StringIO()))
        self.enterContext(patch.dict(os.environ, {"GITHUB_ACTIONS": "false"}))

    def test_paths_rejected_without_leaking_names(self):
        for name in (
            ".env",
            "backend/.env.test",
            ".secrets/auth.key",
            r"a\.secrets\file",
            "user.PFX",
            "db.dump",
        ):
            self.assertTrue(ci.private_name(name))
        self.assertFalse(ci.private_name("backend/.env.example"))
        with patch.object(ci, "run", return_value=b"private/personal.key\x00"):
            self.assertEqual(ci.main(["guard"]), 2)
        self.assertNotIn("personal", self.log.getvalue())

    def test_unchanged_head_skips_comparator_and_download(self):
        with (
            patch.object(ci, "load", return_value=SimpleNamespace(manifest={"commit": SHA})),
            patch.object(sources, "download", return_value=encode({"sha": SHA})) as fetch,
            patch.object(sources, "archive") as install,
            patch.object(ci, "cli") as command,
        ):
            self.assertEqual(ci.main(["watch"]), 0)
            self.assertEqual(fetch.call_count, 1)
            install.assert_not_called()
            command.assert_not_called()

    def test_failed_sync_does_not_masquerade_as_application_failure(self):
        with patch.object(sources, "sync", side_effect=AuditError("private detail")):
            self.assertEqual(ci.main(["watch"]), 2)
        self.assertNotIn("private", self.log.getvalue())

    def test_check_propagates_block_and_sanitizes_summary(self):
        fixture = {
            "evidence": {"calls": []},
            "checks": [{"status": "confirmed", "observed": "private"}],
            "safeguards": {"local": False},
            "blocked": True,
        }
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(
                os.environ,
                {"GITHUB_ACTIONS": "true", "GITHUB_STEP_SUMMARY": str(Path(tmp) / "summary")},
            ),
            patch.object(ci, "cli", return_value=1),
            patch.object(ci, "read", return_value=encode(fixture)),
        ):
            self.assertEqual(ci.main(["check"]), 1)
            summary = (Path(tmp) / "summary").read_text("utf8")
            self.assertIn("bloqueios", summary)
            self.assertNotIn("private", summary)

    def test_candidate_reports_counts_without_remote_text(self):
        fake = SimpleNamespace(manifest={"commit": SHA})
        fixture = {"comparison": {"changes": [{"decision": "block", "text": "::error::private"}]}}
        with (
            patch.object(sources, "sync", return_value=fake),
            patch.object(sources, "archive"),
            patch.object(ci, "cli", return_value=0) as run,
            patch.object(ci, "read", return_value=encode(fixture)),
        ):
            self.assertEqual(ci.main(["watch"]), 0)
            run.assert_called_once_with(["audit", "--offline", "--candidate", SHA])
            self.assertIn("novos bloqueios 1", self.log.getvalue())
            self.assertNotIn("private", self.log.getvalue())

    def test_job_token_is_confined_to_public_commit_metadata(self):
        value = "synthetic-read-only"
        denied = SimpleNamespace(returncode=22, stdout=b"403")
        with (
            patch.dict(os.environ, {"GITHUB_ACTIONS": "true", "ORION_REFERENCE_TOKEN": value}),
            patch.object(sources, "execute", return_value=denied) as run,
            patch.object(sources.shutil, "which", return_value="curl"),
            patch.object(ci, "load", return_value=SimpleNamespace(manifest={"commit": SHA})),
        ):
            self.assertEqual(ci.main(["watch"]), 2)
            self.assertIn("HTTP 403", self.log.getvalue())
            self.assertNotIn(value, self.log.getvalue())
            self.assertNotIn(value, str(run.call_args.args))
            self.assertNotIn("--location", run.call_args.args[0])
            self.assertEqual(
                run.call_args.kwargs["payload"], f"Authorization: Bearer {value}\n".encode()
            )
            for route, release in (
                (sources.GITHUB + "/commits/main", True),
                (sources.GITHUB + "/commits/main?other", False),
                ("https://raw.githubusercontent.com/example", False),
            ):
                with self.assertRaises(sources.DownloadError):
                    sources.download(route, 100, release=release)
                self.assertIsNone(run.call_args.kwargs["payload"])

    def test_workflows_require_opt_in_and_use_pinned_actions(self):
        for name, gate in (
            ("contracts", "ORION_CONTRACT_CI"),
            ("contract-watch", "ORION_CONTRACT_WATCH"),
        ):
            yaml = (ROOT / f".github/workflows/{name}.yml").read_text("utf8")
            self.assertIn(f"vars.{gate} == 'true'", yaml)
            self.assertIn("contents: read", yaml)
            self.assertIn("persist-credentials: false", yaml)
            self.assertNotIn("pull_request_target", yaml)
            self.assertNotIn("secrets.", yaml)
            self.assertNotIn("write", yaml)
            yaml += (ROOT / ".github/actions/contracts/action.yml").read_text("utf8")
            for action in re.findall(r"uses: ([^\s]+)", yaml):
                if not action.startswith("./"):
                    self.assertRegex(action, r"@[a-f0-9]{40}$")
