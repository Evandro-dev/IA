"""No network. Candidate directories are temporary even on Windows."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.contracts import snapshots, sources
from tools.contracts.runtime import AuditError, isolated_env, run
from tools.contracts.snapshots import decode, encode, load, snapshot

SHA = "a" * 40
DATE = "2026-12-29T07:15:55Z"


def example():
    return {
        "openapi": "3.1.0",
        "info": {"title": "Local", "version": "1.0", "license": {"name": "MIT"}},
        "paths": {"/sample": {"get": {"responses": {"200": {"description": "ok"}}}}},
        "components": {"schemas": {"Item": {"$ref": "#/components/schemas/Item"}}},
    }


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.cache = Path(temp) / "candidates"
        self.enterContext(patch.object(snapshots, "CANDIDATES", self.cache))
        self.enterContext(patch.object(sources, "CACHE", Path(temp)))
        self.download = self.enterContext(patch.object(sources, "download"))
        self.meta = encode({"sha": SHA, "commit": {"committer": {"date": DATE}}})
        self.license = (snapshots.APPROVED / "LICENSE").read_bytes()
        self.download.side_effect = [self.meta, encode(example()), self.license]

    def test_approved_matches_manifest_and_license(self):
        current = load()
        self.assertEqual(current.manifest["state"], "approved")
        self.assertIn("POST /responses", snapshots.operations(current.doc))
        self.assertEqual(current.manifest["sha256"], snapshots.digest(current.raw))

    def test_sync_is_idempotent_and_uses_sha_for_both_downloads(self):
        candidate = sources.sync()
        self.assertEqual(candidate.manifest["state"], "candidate")
        self.assertEqual(
            self.download.call_args_list[1].args[0], f"{snapshots.RAW}/{SHA}/openapi.json"
        )
        self.assertEqual(self.download.call_args_list[2].args[0], f"{snapshots.RAW}/{SHA}/LICENSE")
        self.assertEqual(sources.sync(SHA), candidate)
        self.assertEqual(sources.sync(SHA), candidate)
        self.assertEqual(self.download.call_count, 3)
        self.assertEqual([p.name for p in self.cache.iterdir()], [SHA])

    def test_disallow_traversal_before_network(self):
        for commit in ("../x", "main", "a" * 41, SHA + "\n", "", "C:\\private"):
            with self.subTest(commit=commit), self.assertRaises(AuditError):
                sources.sync(commit)
        self.download.assert_not_called()

    def test_bad_integrity_preserves_reference(self):
        baseline = (snapshots.APPROVED / "manifest.json").read_bytes()
        sources.sync(SHA)
        path = self.cache / SHA / "openapi.json"
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaisesRegex(AuditError, "Integridade"):
            sources.sync(SHA)
        self.assertEqual(baseline, (snapshots.APPROVED / "manifest.json").read_bytes())

    def test_manifest_cannot_promote_itself(self):
        candidate = sources.sync(SHA)
        for key, value in (
            ("state", "approved"),
            ("url", "https://example.invalid"),
            ("size", 1),
            ("commit", "0" * 40),
            ("license", "unknown"),
        ):
            (self.cache / SHA / "manifest.json").write_bytes(
                encode(candidate.manifest | {key: value})
            )
            with self.subTest(key=key), self.assertRaises(AuditError):
                load(SHA)

    def test_bad_download_leaves_no_partial_candidate(self):
        for data in (
            [self.meta, b"{", self.license],
            [self.meta, encode(example()), b"other"],
            [self.meta, AuditError("rede")],
        ):
            self.download.side_effect = data
            with self.assertRaises(AuditError):
                sources.sync(SHA)
            self.assertFalse((self.cache / SHA).exists())
        self.download.side_effect = [self.meta]
        with self.assertRaises(AuditError):
            sources.sync("b" * 40)

    def test_parser_limits(self):
        for raw in (
            b'{"k":1,"k":2}',
            b'{"x":NaN}',
            b'{"x":1e3000}',
            b'{"x":Infinity}',
            b"\xff",
            b"{}{}",
            b"[" * 1024,
        ):
            with self.subTest(raw=raw[:15]), self.assertRaises(AuditError):
                decode(raw)
        with patch.object(snapshots, "MAX_SPEC", 6), self.assertRaises(AuditError):
            snapshot(encode(example()), SHA, DATE, DATE)

    def test_dialect_path_and_references(self):
        for ref in ("file:///secret", "https://example.invalid", "other.yaml#/x", "#/missing"):
            doc = example()
            doc["components"]["schemas"]["Item"]["$ref"] = ref
            with self.subTest(ref=ref), self.assertRaises(AuditError):
                snapshot(encode(doc), SHA, DATE, DATE)
        for update in (
            {"openapi": "3.0.2"},
            {"jsonSchemaDialect": "https://example.invalid/unknown"},
            {"paths": {}},
            {"$dynamicRef": "#x"},
            {"$id": "file:x"},
        ):
            with self.assertRaises(AuditError):
                snapshot(encode(example() | update), SHA, DATE, DATE)
        self.assertEqual(snapshots.pointer({"a/b": {"~": ["x"]}}, "#/a~1b/~0/0"), "x")

    def test_comparator_missing_and_corrupt(self):
        with self.assertRaises(AuditError):
            sources.archive()
        self.download.side_effect = [b"corrupt"]
        with self.assertRaises(AuditError):
            sources.archive(install=True)
        self.assertFalse((self.cache.parent / "bin").exists())

    def test_no_secrets_or_subprocess_output_in_failures(self):
        with patch.dict(
            os.environ,
            {
                "OPENAI_API_KEY": "fixture",
                "GITHUB_TOKEN": "fixture",
                "IA_SECRETS_DIR": "fixture",
                "PYTHONPATH": "fixture",
            },
        ):
            self.assertNotIn("fixture", isolated_env().values())
            self.assertEqual(isolated_env()["WORK_MODE"], "test")
        for exc in (
            subprocess.TimeoutExpired("private", 1),
            subprocess.CalledProcessError(1, "private"),
        ):
            with (
                patch("subprocess.run", side_effect=exc),
                self.assertRaisesRegex(AuditError, "^rede$"),
            ):
                run([], self.cache, "rede")
