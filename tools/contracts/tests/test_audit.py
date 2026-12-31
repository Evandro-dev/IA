"""Exercise the actual offline probe, not a prebuilt finding list."""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tools.contracts import audit, report
from tools.contracts.__main__ import main
from tools.contracts.probe import deny_network
from tools.contracts.runtime import ROOT, AuditError
from tools.contracts.snapshots import encode, load
from tools.contracts.usage import scan


class RuleTests(unittest.TestCase):
    def test_purpose_disagreement_is_not_a_remote_failure(self):
        self.assertEqual(audit.purpose_status("user_data", ["user_data"], ["vision"]), "review")
        self.assertEqual(audit.purpose_status("a", [], ["a"]), "review")
        self.assertEqual(audit.purpose_status("a", [], []), "confirmed")
        self.assertEqual(audit.purpose_status("a", ["a"], ["a"]), "pass")

    def test_guide_boundaries_scope_and_sums(self):
        for sizes, expected in (([49], False), ([50], True), ([25, 25], False), ([25, 26], True)):
            sample = {
                "sizes": [s * 1_000_000 for s in sizes],
                "accepted": True,
                "types": ["input_file"] * len(sizes),
            }
            self.assertEqual(audit.oversized(sample), expected)
            self.assertFalse(audit.oversized(sample | {"accepted": False}))
            self.assertFalse(audit.oversized(sample | {"types": ["input_image"]}))

    def test_ast_signature_and_unknown_dynamic_usage(self):
        client = SimpleNamespace(responses=SimpleNamespace(create=lambda *, model: None))
        code = """client.responses.create(model='a')
client.responses.create(misspelled=1)
client.responses.create(**args)
getattr(client, method)()
client.unknown()
other.responses.create(model='b')
"""
        calls = list(scan(client, code, "fixture.py"))
        self.assertEqual(
            [c["signature"] for c in calls],
            ["bound", "invalid", "indeterminate", "missing", "indeterminate"],
        )
        self.assertEqual(calls[0]["operation"], "POST /responses")
        self.assertNotIn("model='a'", str(calls))

    def test_socket_guard(self):
        for event in ("socket.connect", "socket.getaddrinfo", "socket.bind", "socket.sendto"):
            with self.assertRaises(RuntimeError):
                deny_network(event, ())
        deny_network("other", ())

    def test_wrong_sdk_version_is_an_operational_failure(self):
        with (
            patch.object(audit, "run", return_value=b'{"sdk":"0.0.0"}'),
            self.assertRaises(AuditError),
        ):
            audit.probe()


class OfflineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(
            os.environ,
            {
                "OPENAI_API_KEY": "never-return-this",
                "MAX_UPLOAD_MB": "2",
                "WORK_MODE": "production",
            },
        ):
            cls.result = audit.audit()

    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.output = Path(temp)
        self.enterContext(patch.object(report, "REPORTS", self.output))

    def test_repeated_audit_is_byte_stable_and_sanitized(self):
        first = encode(self.result)
        self.assertEqual(first, encode(audit.audit()))
        self.assertNotIn(b"never-return-this", first)
        self.assertNotIn(str(ROOT).encode(), first)
        self.assertNotIn(b"file-test", first)
        self.assertNotIn(b"mock.invalid", first)
        self.assertNotIn(b"upload_test", first)

    def test_real_internal_and_sdk_probes(self):
        evidence = self.result["evidence"]
        self.assertGreaterEqual(evidence["internal_tests"], 3)
        self.assertEqual(evidence["failed_tests"], [])
        self.assertTrue(all(self.result["safeguards"].values()))
        self.assertTrue(
            all(c["signature"] == "bound" and c["documented"] for c in evidence["calls"])
        )
        self.assertIn("POST /files", {c["operation"] for c in evidence["calls"]})
        self.assertNotIn("POST /uploads", {c["operation"] for c in evidence["calls"]})
        self.assertTrue(all(row["status"] == "pass" for row in self.result["checks"]))
        self.assertFalse(self.result["blocked"])
        self.assertEqual(evidence["internal"]["received"], "application/octet-stream")
        self.assertEqual(evidence["internal"]["actual"], ["code", "message"])
        scenarios = {s["case"]: s for s in evidence["samples"]}
        self.assertEqual(scenarios["image"]["types"], ["input_image"])
        self.assertNotIn("input_file", scenarios["tool"]["types"])
        self.assertEqual(scenarios["small"]["types"], ["input_file"])
        self.assertFalse(scenarios["over_local"]["accepted"])

    def test_cross_language_uses_real_schemas_without_exporting_wire_data(self):
        data = self.result["evidence"]
        exchange = data["exchange"]
        zod = exchange["zod"]
        self.assertTrue(
            all(zod[k] for k in ("present", "guest", "invalidId", "projected", "badMode"))
        )
        self.assertTrue(data["types"]["compiled"])
        self.assertEqual(
            next(row["status"] for row in self.result["checks"] if row["id"] == "OCA-005"),
            "pass",
        )
        self.assertFalse(zod["nullable"] or zod["omitted"])
        for value in (
            b"sample.pdf",
            b"mock.invalid",
            b'"csrf"',
            b'"lookup"',
            b'"sent": {',
            b"60b7e043-",
        ):
            self.assertNotIn(value, encode(exchange))

    def test_real_server_streams_fragmented_in_node(self):
        exchange = self.result["evidence"]["exchange"]
        frames = exchange["producer"]
        self.assertEqual(
            frames["normal"]["events"], ["ready", "ping", "activity", "delta", "completed"]
        )
        self.assertTrue(exchange["parser"]["normal"]["unicode"])
        self.assertTrue(exchange["parser"]["refusal"]["refusal"])
        self.assertEqual(frames["recovery"]["attempts"], 2)
        self.assertEqual(frames["partial"]["attempts"], 1)
        for name in (
            "credentials",
            "quota",
            "rate_limit",
            "transient",
            "timeout",
            "interrupted",
            "incomplete",
        ):
            self.assertEqual(frames[name]["code"], name)
            self.assertFalse(exchange["parser"][name]["completed"])
        self.assertEqual(frames["abort"]["status"], "cancelled")
        for case in ("noTerminal", "malformed", "noReady", "doubleReady", "doubleTerminal"):
            self.assertFalse(exchange["parser"][case]["completed"])

    def test_coordinator_recovers_request_without_double_answer(self):
        cases = self.result["evidence"]["exchange"]["coordinator"]
        self.assertTrue(cases["reconcile"]["recovered"])
        self.assertTrue(cases["reconcile"]["valid"])
        for case in ("abort", "quota", "noTerminal", "noReady", "doubleReady", "doubleTerminal"):
            self.assertTrue(cases[case]["failed"])
            self.assertFalse(cases[case]["accepted"])
        for case in ("normal", "next", "doubleReady", "doubleTerminal"):
            self.assertLessEqual(cases[case]["answers"], 1)
            self.assertLessEqual(cases[case]["accepts"], 1)

    def test_transfer_skips_valid_remote_and_rejects_corrupt_local(self):
        provider = self.result["evidence"]["provider"]
        self.assertTrue(
            all(provider["static"][k] for k in ("sent", "protected", "refreshed", "reused"))
        )
        self.assertFalse(provider["animated"]["sent"])
        events = provider["events"]
        self.assertIn("response.completed", events["consumed"])
        self.assertNotIn("response.completed", events["unhandled"])
        self.assertEqual(events["spec"], len(events["unhandled"]) + len(events["consumed"]))

    def test_rules_can_clear_and_regress_with_observations(self):
        base = load()
        data = deepcopy(self.result["evidence"])
        data["uploads"]["purpose"] = "vision"
        data["purposes"] = ["vision"]
        for sample in data["samples"]:
            if audit.oversized(sample):
                sample["accepted"] = False
        http = data["internal"]
        http.update(declared=http["actual"], media=[http["received"]])
        self.assertEqual([r["status"] for r in audit.rules(base, data)], ["pass"] * 4)
        data["uploads"]["purpose"] = "unknown"
        data["samples"].append(
            {
                "case": "reuse",
                "types": ["input_file"] * 2,
                "accepted": True,
                "sizes": [32000000] * 2,
            }
        )
        http.update(declared=["detail"], media=["application/json"])
        self.assertEqual([r["status"] for r in audit.rules(base, data)], ["confirmed"] * 4)

    def test_cli_codes_and_no_network_on_audit_or_render(self):
        with (
            patch("tools.contracts.__main__.ROOT", self.output),
            patch(
                "tools.contracts.__main__.audit", return_value=self.result | {"blocked": True}
            ) as runner,
            patch("tools.contracts.sources.download") as download,
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(main(["audit", "--offline"]), 0)
            self.assertEqual(main(["check", "--offline"]), 1)
            runner.return_value = self.result | {"blocked": False}
            self.assertEqual(main(["check", "--offline"]), 0)
            self.assertEqual(main(["report", "--format", "html,md"]), 0)
            self.assertEqual(runner.call_count, 3)
            download.assert_not_called()
        with redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(["check", "--candidate", "../private"]), 2)
            self.assertEqual(main(["report", "--format", "../leak"]), 2)
        self.assertNotIn("private", err.getvalue())

    def test_no_export_when_secret_detected(self):
        value = "sk-" + "x" * 33
        unsafe = self.result | {"fixture": value}
        with self.assertRaises(AuditError) as exc:
            report.render(None, ["json", "md", "html"], unsafe)
        self.assertNotIn(value, str(exc.exception))
        self.assertFalse(list(self.output.iterdir()))

    def test_offline_html_escapes_content(self):
        fixture = deepcopy(self.result)
        fixture["checks"][0]["title"] = "<script>alert(1)</script>"
        page = report.html(fixture)
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("default-src 'none'", page)

    def test_saved_report_round_trip(self):
        formats = ["html", "md", "json"]
        directory = report.render(None, formats, self.result)
        before = {file.name: file.read_bytes() for file in directory.iterdir()}
        report.render(None, formats)
        self.assertEqual(before, {file.name: file.read_bytes() for file in directory.iterdir()})
        for output in before.values():
            for i in range(1, 10):
                self.assertIn(f"OCA-{i:03}".encode(), output)
