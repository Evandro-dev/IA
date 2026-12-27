import unittest

from app.ai.functions import build_tool_outputs
from app.ai.metadata import (
    annotation_context_snippet,
    artifact_key_from_entry,
    build_metadata_payload,
    conversation_id_from_response,
    extract_sandbox_paths,
    serialize_response_event,
)
from app.ai.tools import build_allowed_tools_choice
from app.domain.formats import MAX_UPLOAD_SIZE
from app.domain.formats import validate_extension_for_purpose as validate_file_extension
from app.domain.formats import validate_extension_for_purpose as validate_upload_extension
from app.domain.formats import validate_mime_type_for_purpose as validate_file_mime_type
from app.domain.formats import validate_mime_type_for_purpose as validate_upload_mime_type
from app.domain.formats import validate_purpose as validate_file_purpose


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
                {"type": "message", "content": [{"type": "output_text", "text": "Arquivo gerado."}]}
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
                allowed_tools=["mcp:server:tool", "custom_fn"], tool_index={}, mode="auto"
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
            allowed_tools=["custom_fn"], tool_index={}, mode="invalid"
        )
        self.assertIsNotNone(payload)
        if payload is None:
            self.fail("Missing tool choice")
        self.assertEqual(payload["mode"], "auto")

    def test_file_and_upload_validation_stays_exported(self):
        self.assertTrue(validate_file_extension(" Assistants ", "SCRIPT.PY"))
        self.assertTrue(validate_upload_extension("vision", " photo.PNG "))
        self.assertTrue(validate_file_purpose(" BATCH "))
        self.assertTrue(validate_file_mime_type("assistants", "Text/Plain; charset=utf-8"))
        self.assertTrue(validate_upload_mime_type("vision", "Image/PNG; charset=utf-8"))
        self.assertEqual(MAX_UPLOAD_SIZE, 8 * 1024 * 1024 * 1024)


class ToolOutputHelperTests(unittest.IsolatedAsyncioTestCase):
    async def test_build_tool_outputs_supports_responses(self):

        async def run_tool(name, payload, kind):
            self.assertEqual(name, "calc")
            self.assertEqual(payload, {"x": 1})
            self.assertEqual(kind, "function")
            return "ok-calc"

        event = {
            "response": {
                "output": [
                    {
                        "type": "function_call",
                        "call_id": "call_1",
                        "name": "calc",
                        "arguments": '{"x":1}',
                    }
                ]
            }
        }
        self.assertEqual(
            await build_tool_outputs(event, run_tool),
            [{"type": "function_call_output", "call_id": "call_1", "output": "ok-calc"}],
        )


if __name__ == "__main__":
    unittest.main()
