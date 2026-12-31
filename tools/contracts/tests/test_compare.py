"""Exercise impact rules even when the comparator misses a construct."""

import unittest
from copy import deepcopy
from typing import Literal
from unittest.mock import patch

from pydantic import TypeAdapter, ValidationError
from tools.contracts.compare import compare, fields, reachable
from tools.contracts.snapshots import encode, snapshot
from tools.contracts.sources import CACHE

KEY = "POST /uploads"
DATE = "2026-12-29T07:15:55Z"
OBSERVED = {
    "calls": [{"operation": KEY}],
    "uploads": {"operation": KEY, "fields": ["purpose"]},
    "samples": [],
}


def fixture():
    return {
        "openapi": "3.1.0",
        "info": {"title": "Fixture", "license": {"name": "MIT"}, "version": "1.0.0"},
        "paths": {
            "/uploads": {
                "post": {
                    "requestBody": {
                        "content": {
                            "application/json": {"schema": {"$ref": "#/components/schemas/Input"}}
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "ok",
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Output"}
                                }
                            },
                        }
                    },
                }
            }
        },
        "components": {
            "schemas": {
                "Input": {
                    "type": "object",
                    "properties": {"purpose": {"type": "string"}, "unused": {"type": "string"}},
                },
                "Output": {"type": "string", "enum": ["done"]},
            }
        },
    }


def pair(doc):
    return (
        snapshot(encode(fixture()), "a" * 40, DATE, DATE, "approved"),
        snapshot(encode(doc), "b" * 40, DATE, DATE),
    )


def result(doc, *entries):
    with patch("tools.contracts.compare.changelog", return_value=list(entries)):
        return compare(*pair(doc), OBSERVED)


class ImpactTests(unittest.TestCase):
    def test_sent_multipart_fields_are_bound_to_files_only(self):
        base = fixture()
        op = base["paths"]["/files"] = base["paths"].pop("/uploads")
        media = op["post"]["requestBody"]["content"]
        media["multipart/form-data"] = media.pop("application/json")
        updated = deepcopy(base)
        del updated["components"]["schemas"]["Input"]["properties"]["purpose"]
        observed = {
            "calls": [{"operation": "POST /files"}],
            "uploads": {"operation": "POST /files", "fields": ["purpose"]},
            "samples": [],
        }
        with patch("tools.contracts.compare.changelog", return_value=[]):
            changes = compare(
                snapshot(encode(base), "a" * 40, DATE, DATE, "approved"),
                snapshot(encode(updated), "b" * 40, DATE, DATE),
                observed,
            )["changes"]
        self.assertTrue(
            any(row.get("field") == "purpose" and row["decision"] == "block" for row in changes)
        )

    def test_examples_are_documentation_but_example_property_is_data(self):
        doc = fixture()
        field = doc["components"]["schemas"]["Input"]["properties"]["purpose"]
        field["example"] = "synthetic-private"
        change = result(doc)
        self.assertEqual(change["changes"][0]["kind"], "behavioral")
        self.assertNotIn("synthetic-private", str(change["prose"]))
        doc["components"]["schemas"]["Input"]["properties"]["example"] = {"type": "number"}
        self.assertEqual(result(doc)["prose"], [])

    def test_path_variable_rename_is_not_route_removal(self):
        old, new = fixture(), fixture()
        old["paths"]["/files/{id}"] = old["paths"].pop("/uploads")
        new["paths"]["/files/{file_id}"] = new["paths"].pop("/uploads")
        observed = OBSERVED | {"calls": [{"operation": "POST /files/{id}"}]}
        with patch("tools.contracts.compare.changelog", return_value=[]):
            change = compare(pair(old)[1], pair(new)[1], observed)["changes"][0]
        self.assertEqual(change["decision"], "review")

    def test_referenced_query_parameter_keyword_without_wire_evidence(self):
        doc = fixture()
        doc["components"]["parameters"] = {
            "Limit": {"in": "query", "name": "limit", "schema": {"type": "integer"}}
        }
        doc["paths"]["/uploads"]["parameters"] = [{"$ref": "#/components/parameters/Limit"}]
        observed = OBSERVED | {"calls": [{"operation": KEY, "keywords": ["limit"]}]}
        with patch("tools.contracts.compare.changelog", return_value=[]):
            changes = compare(pair(doc)[1], pair(fixture())[1], observed)["changes"]
        self.assertEqual(changes[0]["field"], "limit")
        self.assertEqual(changes[0]["decision"], "review")

    def test_equal_references(self):
        self.assertEqual(result(fixture())["changes"], [])

    def test_unused_addition_is_informational(self):
        doc = fixture()
        doc["paths"]["/unused"] = {"get": {"responses": {"200": {"description": "ok"}}}}
        changes = result(
            doc,
            {
                "id": "new-endpoint",
                "level": 1,
                "operation": "GET",
                "path": "/unused",
                "text": "private",
                "revisionSource": {"file": "private"},
            },
        )["changes"]
        self.assertNotIn("private", str(changes))
        self.assertEqual(changes[0]["decision"], "info")
        self.assertEqual(changes[0]["kind"], "additive")

    def test_removed_operation_is_a_block_and_beta_is_distinct(self):
        doc = fixture()
        doc["paths"]["/uploads?beta=true"] = doc["paths"].pop("/uploads")
        changes = result(doc)["changes"]
        self.assertEqual(changes[0]["decision"], "block")
        self.assertEqual(changes[0]["operation"], KEY)

    def test_sent_and_unused_properties_have_different_impact(self):
        for name, decision in (("purpose", "block"), ("unused", "review")):
            doc = fixture()
            del doc["components"]["schemas"]["Input"]["properties"][name]
            change = result(doc)["changes"][0]
            self.assertEqual(change["decision"], decision)
            if decision == "block":
                self.assertEqual(change["field"], name)

    def test_new_required_property_only_blocks_when_missing(self):
        for name, decision in (("purpose", "review"), ("unused", "block")):
            doc = fixture()
            doc["components"]["schemas"]["Input"]["required"] = [name]
            change = result(doc)["changes"][0]
            self.assertEqual(change["decision"], decision)

    def test_output_expansion_does_not_assume_consumer_strictness(self):
        doc = fixture()
        doc["components"]["schemas"]["Output"]["enum"].append("new")
        change = result(
            doc,
            {
                "id": "response-property-enum-value-added",
                "level": 3,
                "operation": "POST",
                "path": "/uploads",
            },
        )["changes"][0]
        self.assertEqual(change["decision"], "review")
        added = doc["components"]["schemas"]["Output"]["enum"][-1]
        self.assertEqual(TypeAdapter(str).validate_python(added), "new")
        with self.assertRaises(ValidationError):
            TypeAdapter(Literal["done"]).validate_python(added)

    def test_deprecation_and_unknown_scope_are_reviews(self):
        for entry in (
            {"id": "endpoint-deprecated", "level": 1, "operation": "POST", "path": "/uploads"},
            {"id": "changed-security", "level": 2},
        ):
            self.assertEqual(result(fixture(), entry)["changes"][0]["decision"], "review")

    def test_documentation_never_implies_compatibility_or_breakage(self):
        doc = fixture()
        doc["info"]["description"] = "before"
        before = deepcopy(doc)
        doc["info"]["description"] = "after"
        with patch("tools.contracts.compare.changelog", return_value=[]):
            outcome = compare(pair(before)[1], pair(doc)[1], OBSERVED)
        self.assertEqual(outcome["prose"], ["#/info/description"])
        self.assertEqual(outcome["changes"][0]["decision"], "review")

    def test_ref_cycle_is_finite_and_union_is_not_flattened(self):
        doc = fixture()
        schema = doc["components"]["schemas"]["Input"]
        op = doc["paths"]["/uploads"]["post"]
        schema["allOf"] = [{"$ref": "#/components/schemas/Input"}]
        self.assertEqual(len(reachable(doc, op["requestBody"])), 1)
        self.assertIsNotNone(fields(doc, op))
        schema["oneOf"] = [{"const": "x"}, {"type": "null"}]
        self.assertIsNone(fields(doc, op))

    def test_ambiguous_structural_edits_require_review(self):
        for edit in (
            {"oneOf": [{"const": "a"}, {"type": "null"}]},
            {"anyOf": [{"type": "number"}, {"type": "string"}]},
            {"type": "object", "additionalProperties": {"type": "integer"}},
        ):
            doc = fixture()
            doc["components"]["schemas"]["Output"] = edit
            self.assertEqual(result(doc)["changes"][0]["decision"], "review")
        doc = fixture()
        media = doc["paths"]["/uploads"]["post"]["responses"]["200"]["content"]
        media["application/octet-stream"] = media.pop("application/json")
        self.assertEqual(result(doc)["changes"][0]["decision"], "review")

    @unittest.skipUnless(
        any((CACHE / "bin").glob("oasdiff_*.tar.gz")), "Execute setup para oasdiff"
    )
    def test_real_comparator_on_synthetic_document(self):
        doc = fixture()
        schema = doc["components"]["schemas"]["Input"]
        schema["required"] = ["unused"]
        del schema["properties"]["purpose"]
        doc["paths"]["/uploads"]["post"]["deprecated"] = True
        doc["paths"]["/unused"] = {"get": {"responses": {"200": {"description": "ok"}}}}
        changes = compare(*pair(doc), OBSERVED)["changes"]
        self.assertTrue(any(c["kind"] == "deprecation" for c in changes))
        self.assertTrue(any(c["kind"] == "additive" and not c["used"] for c in changes))
        self.assertEqual(
            {c["field"] for c in changes if c["decision"] == "block"}, {"purpose", "unused"}
        )
        self.assertNotIn("Source", str(changes))
