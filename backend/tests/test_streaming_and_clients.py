import os
import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

os.environ["OPENAI_API_KEY"] = "test-key-local-only"

from app.api.openai.allowed_tools import build_allowed_tools_choice  # noqa: E402
from app.api.openai.streaming.tool_outputs import build_tool_outputs  # noqa: E402
from app.routes.platform_APIs.files_API.validation import (  # noqa: E402
    validate_extension_for_purpose as validate_file_extension,
    validate_mime_type_for_purpose as validate_file_mime_type,
    validate_purpose as validate_file_purpose,
)
from app.routes.platform_APIs.uploads_API.validation import (  # noqa: E402
    MAX_UPLOAD_SIZE,
    validate_extension_for_purpose as validate_upload_extension,
    validate_mime_type_for_purpose as validate_upload_mime_type,
)
from app.routes.responses.streaming.metadata import annotation_context_snippet  # noqa: E402
from app.routes.responses.streaming.metadata import artifact_key_from_entry  # noqa: E402
from app.routes.responses.streaming.metadata import build_metadata_payload  # noqa: E402
from app.routes.responses.streaming.metadata import extract_sandbox_paths  # noqa: E402
from app.routes.responses.streaming.metadata import (  # noqa: E402
    conversation_id_from_response,
    serialize_response_event,
)
from app.routes.telemetry.backend import format_backend_payload  # noqa: E402
from app.routes.telemetry.http import build_frontend_telemetry_message  # noqa: E402


class StreamingMetadataTests(unittest.TestCase):
    def test_dict_response_preserves_id_and_conversation(self):
        payload = {
            "id": "resp_test",
            "conversation": {"id": "conv_test"},
            "status": "completed",
            "model": "model_test",
        }

        self.assertEqual(conversation_id_from_response(payload), "conv_test")
        self.assertEqual(
            serialize_response_event(payload),
            {
                "response_id": "resp_test",
                "conversation_id": "conv_test",
                "status": "completed",
                "model": "model_test",
            },
        )

    def test_generated_artifact_filters_duplicate_container_file_source(self):
        payload = build_metadata_payload(
            output_items=[
                {
                    "type": "message",
                    "content": [{"type": "output_text", "text": "Arquivo gerado."}],
                }
            ],
            annotations=[
                {
                    "type": "CONTAINER_FILE_CITATION",
                    "file_id": "file_test",
                    "container_id": "cntr_test",
                }
            ],
        )

        self.assertEqual(payload["sources"], [])
        self.assertEqual(len(payload["generated_artifacts"]), 1)
        self.assertEqual(payload["generated_artifacts"][0]["file_id"], "file_test")

    def test_artifact_key_prefers_file_id_when_filename_is_absent(self):
        entry = {"file_id": "file_test", "container_id": "cntr_test", "label": "file_test"}

        self.assertEqual(artifact_key_from_entry(entry), "artifact:file:file_test")

    def test_nested_response_event_uses_response_payload(self):
        event = {
            "id": "evt_test",
            "type": "response.completed",
            "response": {
                "id": "resp_test",
                "conversation": {"id": "conv_test"},
                "status": "completed",
                "model": "model_test",
            },
        }

        self.assertEqual(
            serialize_response_event(event),
            {
                "response_id": "resp_test",
                "conversation_id": "conv_test",
                "status": "completed",
                "model": "model_test",
            },
        )

    def test_annotation_snippet_uses_original_indices(self):
        text = "inicio\n\nalvo importante para citar"
        start = text.index("alvo")
        end = start + len("alvo importante")

        snippet = annotation_context_snippet(text, start, end)

        self.assertIsNotNone(snippet)
        self.assertIn("alvo importante", snippet or "")

    def test_metadata_tolerates_malformed_stream_shapes(self):
        payload = build_metadata_payload(
            output_items=[
                None,
                {"type": "web_search_call", "action": "unexpected"},
                {"type": "file_search_call", "results": {"bad": "shape"}},
                {"type": "message", "content": {"bad": "shape"}},
            ],
            annotations=[
                None,
                {
                    "type": "URL_CITATION",
                    "url": "https://example.com",
                    "start_index": {"unexpected": "shape"},
                },
            ],
        )

        self.assertEqual(len(payload["output_items"]), 3)
        self.assertEqual(payload["sources"][0]["url"], "https://example.com")

    def test_sandbox_paths_trim_sentence_punctuation(self):
        self.assertEqual(
            extract_sandbox_paths("Arquivo em sandbox:/mnt/data/resultado.csv."),
            ["/mnt/data/resultado.csv"],
        )


class ClientHelperTests(unittest.TestCase):
    def test_allowed_tools_accepts_mcp_and_function_shorthand(self):
        self.assertEqual(
            build_allowed_tools_choice(
                allowed_tools=["mcp:server:tool", "custom_fn"],
                tool_index={},
                mode="auto",
            ),
            {
                "type": "allowed_tools",
                "mode": "auto",
                "tools": [
                    {"type": "mcp", "server_label": "server", "name": "tool"},
                    {"type": "function", "name": "custom_fn"},
                ],
            },
        )

    def test_allowed_tools_invalid_mode_falls_back_to_auto(self):
        payload = build_allowed_tools_choice(
            allowed_tools=["custom_fn"],
            tool_index={},
            mode="invalid",
        )

        self.assertIsNotNone(payload)
        self.assertEqual(payload["mode"], "auto")

    def test_file_and_upload_validation_stays_exported(self):
        self.assertTrue(validate_file_extension(" Assistants ", "SCRIPT.PY"))
        self.assertTrue(validate_upload_extension("vision", " photo.PNG "))
        self.assertTrue(validate_file_purpose(" BATCH "))
        self.assertTrue(validate_file_mime_type("assistants", "Text/Plain; charset=utf-8"))
        self.assertTrue(validate_upload_mime_type("vision", "Image/PNG; charset=utf-8"))
        self.assertEqual(MAX_UPLOAD_SIZE, 8 * 1024 * 1024 * 1024)


class ToolOutputHelperTests(unittest.IsolatedAsyncioTestCase):
    async def test_build_tool_outputs_supports_dict_required_action(self):
        async def run_tool(name, payload, kind):
            self.assertEqual(name, "calc")
            self.assertEqual(payload, {"x": 1})
            self.assertEqual(kind, "function")
            return "ok-calc"

        event = {
            "response": {
                "required_action": {
                    "type": "submit_tool_outputs",
                    "submit_tool_outputs": {
                        "tool_calls": [
                            {
                                "id": "call_1",
                                "function": {
                                    "name": "calc",
                                    "arguments": "{\"x\": 1}",
                                },
                            }
                        ]
                    },
                }
            }
        }

        self.assertEqual(
            await build_tool_outputs(event, run_tool),
            [{"tool_call_id": "call_1", "output": "ok-calc"}],
        )


class TelemetryHelperTests(unittest.TestCase):
    def test_backend_payload_classifies_openai_events(self):
        payload = format_backend_payload("openai.files.list.start", {"ok": True})

        self.assertEqual(payload["flow"], "BE -> OPENAI")
        self.assertEqual(payload["source"], "OPENAI")
        self.assertEqual(payload["payload"], {"ok": True})

    def test_frontend_message_shape(self):
        payload = build_frontend_telemetry_message(
            {
                "event": "upload.started",
                "payload": {"file": "a.csv"},
                "timestamp": "2026-01-01T00:00:00Z",
            }
        )

        self.assertEqual(payload["type"], "telemetry")
        self.assertEqual(payload["source"], "FRONTEND")
        self.assertEqual(payload["flow"], "FE -> BE")


if __name__ == "__main__":
    unittest.main()
