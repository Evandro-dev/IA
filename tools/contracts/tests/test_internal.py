import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from tools.contracts import internal
from tools.contracts.__main__ import main
from tools.contracts.runtime import AuditError
from tools.contracts.snapshots import decode, encode


class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.target = self.path / "orion.d.ts"
        self.enterContext(patch.object(internal, "CONTRACTS", self.path))
        self.enterContext(patch.object(internal, "TARGET", self.target))

    def test_reproducible_generation_and_no_provider_types(self):
        self.assertEqual(internal.generate(), self.target)
        content = self.target.read_bytes()
        self.assertIn(b"/api/v1/conversations/responses", content)
        self.assertNotIn(b"CreateUploadRequest", content)
        self.assertNotIn(b"\r", content)
        internal.generate()
        self.assertEqual(content, self.target.read_bytes())

    def test_tamper_is_reported_without_compilation_or_repair(self):
        self.target.write_bytes(b"untrusted")
        with patch.object(internal, "execute") as compiler:
            result = internal.verify_types()
        self.assertFalse(result["matches"])
        self.assertFalse(result["compiled"])
        compiler.assert_not_called()
        self.assertEqual(self.target.read_bytes(), b"untrusted")

    def test_external_ref_stops_before_node(self):
        schema = decode(internal.internal_schema())
        schema["paths"]["/api/v1/new"] = {"$ref": "https://example.invalid/x.json"}
        path = self.path / "schema.json"
        path.write_bytes(encode(schema))
        with patch.object(internal, "SCHEMA", path), patch.object(internal, "run") as invoke:
            with self.assertRaises(AuditError):
                internal.declarations()
            invoke.assert_not_called()

    def test_cli_only_generates_on_explicit_action(self):
        with (
            patch(
                "tools.contracts.__main__.generate", return_value=internal.ROOT / "example"
            ) as write,
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(main(["generate", "--internal"]), 0)
            write.assert_called_once_with()
