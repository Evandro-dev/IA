import os
import sys
import tempfile
import unittest
import json
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

os.environ["OPENAI_API_KEY"] = "test-key-local-only"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.routes.responses.policies import (  # noqa: E402
    decide_code_interpreter_policy,
    decide_web_search_policy,
    extract_public_domains,
    get_embedding_backend_status,
    predict_local_label,
    run_policy_evaluation,
)
from app.routes.responses.policies.evaluation import EVAL_CASES  # noqa: E402
from app.routes.responses.policies.modeling.learning import (  # noqa: E402
    record_policy_decision,
    record_policy_feedback,
)
from app.routes.responses.policies.modeling.local_model import clear_local_classifier_cache  # noqa: E402
from app.routes.responses.policies.modeling.training_data import LOCAL_MODEL_EXAMPLES  # noqa: E402


class WebSearchPolicyTests(unittest.TestCase):
    def test_current_docs_with_domain_uses_high_context_and_domain_filter(self):
        policy = decide_web_search_policy(
            user_text="pesquise a documentacao atual da OpenAI em openai.com"
        )

        self.assertEqual(policy["search_context_size"], "high")
        self.assertEqual(policy["allowed_domains"], ["openai.com"])

    def test_recent_news_in_spanish_uses_high_context(self):
        policy = decide_web_search_policy(
            user_text="Busca noticias recientes sobre regulacion de IA"
        )

        self.assertEqual(policy["search_context_size"], "high")

    def test_short_definition_question_uses_low_context(self):
        policy = decide_web_search_policy(user_text="o que e DNS?")

        self.assertEqual(policy["search_context_size"], "low")
        self.assertEqual(policy["allowed_domains"], [])

    def test_accented_price_query_uses_folded_terms(self):
        policy = decide_web_search_policy(user_text="qual o pre\u00e7o atual do GPT?")

        self.assertEqual(policy["search_context_size"], "high")

    def test_cjk_current_docs_uses_unicode_escape_terms(self):
        policy = decide_web_search_policy(
            user_text="OpenAI API \u306e\u6700\u65b0\u30c9\u30ad\u30e5\u30e1\u30f3\u30c8\u3092\u8abf\u3079\u3066"
        )

        self.assertEqual(policy["search_context_size"], "high")

    def test_code_filenames_are_not_treated_as_domains(self):
        self.assertEqual(extract_public_domains("abra app.py e main.js"), [])

    def test_paraphrased_freshness_check_uses_semantic_signal(self):
        policy = decide_web_search_policy(user_text="confere se isso ainda procede")

        self.assertEqual(policy["search_context_size"], "high")
        self.assertIn("semantic_freshness_check", policy["reason"])

    def test_weather_query_uses_high_context(self):
        policy = decide_web_search_policy(user_text="clima amanha em sao paulo")

        self.assertEqual(policy["search_context_size"], "high")

    def test_events_query_uses_high_context(self):
        policy = decide_web_search_policy(user_text="eventos hoje em sao paulo")

        self.assertEqual(policy["search_context_size"], "high")

    def test_media_availability_query_uses_at_least_medium_context(self):
        policy = decide_web_search_policy(user_text="onde assistir esse filme")

        self.assertIn(policy["search_context_size"], {"medium", "high"})

    def test_youtube_lookup_adds_platform_domain_filter(self):
        policy = decide_web_search_policy(
            user_text="procure essa musica aqui pra mim no youtube: Nome da musica"
        )

        self.assertIn(policy["search_context_size"], {"medium", "high"})
        self.assertEqual(policy["allowed_domains"], ["youtube.com"])

    def test_multi_link_research_uses_high_context_without_domain_lock(self):
        policy = decide_web_search_policy(
            user_text="quero varios links de pesquisas sobre energia solar"
        )

        self.assertEqual(policy["search_context_size"], "high")
        self.assertEqual(policy["allowed_domains"], [])

    def test_creative_youtube_script_does_not_force_youtube_domain(self):
        policy = decide_web_search_policy(user_text="criar roteiro ficticio para youtube")

        self.assertEqual(policy["search_context_size"], "low")
        self.assertEqual(policy["allowed_domains"], [])

    def test_general_history_topic_stays_light(self):
        policy = decide_web_search_policy(user_text="historia do brasil")

        self.assertEqual(policy["search_context_size"], "low")

    def test_live_sports_score_uses_high_context(self):
        policy = decide_web_search_policy(user_text="placar do jogo agora")

        self.assertEqual(policy["search_context_size"], "high")

    def test_flight_status_uses_high_context(self):
        policy = decide_web_search_policy(user_text="status do voo hoje")

        self.assertEqual(policy["search_context_size"], "high")

    def test_opening_hours_uses_high_context(self):
        policy = decide_web_search_policy(user_text="essa loja esta aberta agora?")

        self.assertEqual(policy["search_context_size"], "high")

    def test_medical_update_uses_high_context(self):
        policy = decide_web_search_policy(user_text="efeitos colaterais desse medicamento")

        self.assertEqual(policy["search_context_size"], "high")


class CodeInterpreterPolicyTests(unittest.TestCase):
    def test_small_csv_analysis_uses_moderate_memory(self):
        policy = decide_code_interpreter_policy(
            user_text="analise este csv e faca um grafico",
            attachment_hints=[
                {
                    "file_id": "file_fake",
                    "filename": "dados.csv",
                    "extension": ".csv",
                    "bytes": 2048,
                }
            ],
        )

        self.assertEqual(policy["memory_limit"], "4g")
        self.assertFalse(policy["reuse_container"])

    def test_large_parquet_analysis_uses_heavy_memory(self):
        policy = decide_code_interpreter_policy(
            user_text="analise um dataset grande em parquet",
            attachment_hints=[
                {
                    "file_id": "file_fake",
                    "filename": "base.parquet",
                    "extension": ".parquet",
                    "bytes": 900_000_000,
                }
            ],
        )

        self.assertEqual(policy["memory_limit"], "16g")

    def test_continuation_reuses_previous_container(self):
        policy = decide_code_interpreter_policy(
            user_text="continue a analise do mesmo arquivo anterior",
            previous_container_id="cntr_fake",
        )

        self.assertEqual(policy["container_mode"], "explicit")
        self.assertTrue(policy["reuse_container"])

    def test_plain_continue_reuses_previous_container(self):
        policy = decide_code_interpreter_policy(
            user_text="continue",
            previous_container_id="cntr_fake",
        )

        self.assertEqual(policy["container_mode"], "explicit")
        self.assertTrue(policy["reuse_container"])

    def test_new_analysis_does_not_reuse_previous_container(self):
        policy = decide_code_interpreter_policy(
            user_text="nova analise em outro arquivo",
            previous_container_id="cntr_fake",
        )

        self.assertEqual(policy["container_mode"], "auto")
        self.assertFalse(policy["reuse_container"])

    def test_invalid_attachment_bytes_are_treated_as_zero(self):
        policy = decide_code_interpreter_policy(
            user_text="analise este csv",
            attachment_hints=[
                {
                    "file_id": "file_fake",
                    "filename": "dados.csv",
                    "extension": ".csv",
                    "bytes": "not-a-number",
                }
            ],
        )

        self.assertEqual(policy["memory_limit"], "4g")

    def test_paraphrased_continuation_reuses_previous_container(self):
        policy = decide_code_interpreter_policy(
            user_text="continua de onde parou",
            previous_container_id="cntr_fake",
        )

        self.assertEqual(policy["container_mode"], "explicit")
        self.assertTrue(policy["reuse_container"])
        self.assertIn("reuse_previous_container", policy["reason"])

    def test_paraphrased_heavy_workload_uses_heavy_memory(self):
        policy = decide_code_interpreter_policy(
            user_text="process multiple large files",
        )

        self.assertEqual(policy["memory_limit"], "16g")


class LocalModelPolicyTests(unittest.TestCase):
    def test_training_dataset_is_non_trivial(self):
        self.assertGreaterEqual(len(LOCAL_MODEL_EXAMPLES), 500)

    def test_embedding_backend_defaults_to_local_hashing(self):
        status = get_embedding_backend_status()

        self.assertEqual(status.active_backend, "hashing")
        self.assertGreaterEqual(status.dimensions, 64)

    def test_empty_prediction_has_no_label(self):
        prediction = predict_local_label(kind="web", text="")

        self.assertEqual(prediction.label, "")
        self.assertEqual(prediction.confidence, 0.0)

    def test_local_model_predicts_web_high_for_weather(self):
        prediction = predict_local_label(kind="web", text="weather forecast for tomorrow")

        self.assertEqual(prediction.label, "web_high")
        self.assertGreater(prediction.confidence, 0.2)

    def test_local_model_predicts_ci_heavy_for_large_files(self):
        prediction = predict_local_label(kind="ci", text="process multiple large files")

        self.assertEqual(prediction.label, "ci_heavy")
        self.assertGreater(prediction.confidence, 0.2)

    def test_policy_telemetry_writes_only_when_enabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp)
            record_policy_decision(
                kind="web",
                text="clima amanha",
                decision={"search_context_size": "high"},
                enabled=False,
                data_dir=data_dir,
            )
            self.assertFalse((data_dir / "decisions.jsonl").exists())

            record_policy_decision(
                kind="web",
                text="clima amanha",
                decision={"search_context_size": "high"},
                enabled=True,
                data_dir=data_dir,
            )
            self.assertTrue((data_dir / "decisions.jsonl").exists())
            item = json.loads((data_dir / "decisions.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(item["text"], "")
            self.assertTrue(item["text_hash"])

    def test_policy_telemetry_can_include_limited_text_when_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp)
            record_policy_decision(
                kind="web",
                text="abcdef",
                decision={"search_context_size": "high"},
                enabled=True,
                data_dir=data_dir,
                include_text=True,
                text_limit=3,
            )

            item = json.loads((data_dir / "decisions.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(item["text"], "abc")

    def test_policy_feedback_writes_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp)
            record_policy_feedback(
                kind="web",
                label="web_high",
                text="eventos hoje",
                data_dir=data_dir,
            )

            payload = (data_dir / "feedback.jsonl").read_text(encoding="utf-8")
            self.assertIn('"label": "web_high"', payload)

    def test_policy_feedback_ignores_invalid_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp)
            record_policy_feedback(
                kind="web",
                label="not_a_real_label",
                text="eventos hoje",
                data_dir=data_dir,
            )

            self.assertFalse((data_dir / "feedback.jsonl").exists())

    def test_policy_feedback_clears_classifier_cache(self):
        get_before = predict_local_label(kind="web", text="weather forecast for tomorrow")
        with tempfile.TemporaryDirectory() as tmp:
            record_policy_feedback(
                kind="web",
                label="web_high",
                text="custom feedback example",
                data_dir=Path(tmp),
            )
        clear_local_classifier_cache()
        get_after = predict_local_label(kind="web", text="weather forecast for tomorrow")

        self.assertEqual(get_before.label, get_after.label)


class PolicyEvaluationTests(unittest.TestCase):
    def test_eval_dataset_is_broad_enough(self):
        self.assertGreaterEqual(len(EVAL_CASES), 180)

    def test_eval_suite_passes_with_high_accuracy(self):
        result = run_policy_evaluation(include_cases=False)

        self.assertGreaterEqual(result["accuracy"], 0.85)
        self.assertIn("web", result["by_kind"])
        self.assertIn("ci", result["by_kind"])
        self.assertEqual(result["embedding_backend"]["active_backend"], "hashing")


class PolicyAdminRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, base_url="http://localhost")

    def test_preview_route_uses_local_policy_without_openai_call(self):
        response = self.client.post(
            "/api/ai/policy/preview",
            json={"kind": "web", "input": "clima amanha em sao paulo"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["policy"]["search_context_size"], "high")
        self.assertEqual(payload["embedding_backend"]["active_backend"], "hashing")

    def test_eval_route_is_available(self):
        response = self.client.get("/api/ai/policy/eval?kind=web&limit=5")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 5)
        self.assertNotIn("cases", payload)

    def test_feedback_route_rejects_invalid_label(self):
        response = self.client.post(
            "/api/ai/policy/feedback",
            json={"kind": "web", "label": "invalid", "input": "clima amanha"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["accepted"])


if __name__ == "__main__":
    unittest.main()
