"""Failure-oriented tests for the P0 shared wire/fixture boundary only."""
from __future__ import annotations

import contextlib
import copy
import io
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from unittest.mock import patch

from cli_subject import CLIEntrypointChecks, load_cli_subject

PROJECT = Path(__file__).resolve().parents[2]
contracts = load_cli_subject("validate_contracts")
DIRECTORY = PROJECT / "Contracts/v1"
SCHEMA = json.loads((DIRECTORY / "service.schema.json").read_text())
COMMAND = json.loads((DIRECTORY / "fixtures/fast-end.json").read_text())


class ContractEntrypointTests(CLIEntrypointChecks, unittest.TestCase):
    module_name = "validate_contracts"


class ContractBoundaryTests(unittest.TestCase):

    def check(self, value, name="fast_end_command"):
        return contracts.validate(value, SCHEMA["$defs"][name], SCHEMA)

    def rejected(self, key, value, keyword=None):
        candidate = copy.deepcopy(COMMAND)
        candidate[key] = value
        errors = self.check(candidate)
        self.assertTrue(errors, (key, value))
        if keyword:
            self.assertIn(keyword, ";".join(errors))

    def test_all_synthetic_fixtures_pass(self):
        self.assertEqual(contracts.validate_suite(DIRECTORY), 19)

    def test_proposed_profile_version_matches_all_contract_metadata(self):
        manifest = json.loads((DIRECTORY / "manifest.json").read_text())
        openapi = json.loads((DIRECTORY / "openapi.json").read_text())
        version = manifest["contract_version"]
        self.assertEqual(version, "0.4.0")
        self.assertEqual(openapi["info"]["version"], version)
        self.assertTrue(SCHEMA["title"].endswith(" " + version))

    def test_canonical_revision_and_local_dependency_pass(self):
        self.assertEqual(self.check(COMMAND), [])
        dependent = copy.deepcopy(COMMAND)
        dependent["precondition"] = {"kind": "after_command", "command_id": COMMAND["command_id"]}
        self.assertEqual(self.check(dependent), [])
        # Dependency cycles/order are service-domain invariants, not schema authorization.

    def test_uuid_version_variant_and_encoding(self):
        for candidate in ("", "not-a-uuid", COMMAND["command_id"].upper(),
                          "3e1471aa-ce01-1df8-b3d0-ea80be764925",
                          "3e1471aa-ce01-4df8-73d0-ea80be764925",
                          "{3e1471aa-ce01-4df8-b3d0-ea80be764925}", 3, None):
            with self.subTest(candidate=candidate):
                self.rejected("command_id", candidate)

    def test_all_identity_fields_required_and_typed(self):
        for key in ("command_id", "device_id", "account_generation", "aggregate_id"):
            with self.subTest(key=key):
                candidate = copy.deepcopy(COMMAND)
                del candidate[key]
                self.assertIn("$." + key + ": required", self.check(candidate))
                self.rejected(key, None, "type")

    def test_exact_utc_milliseconds_and_real_calendar_date(self):
        for candidate in ("2026-11-14T16:00:00Z", "2026-11-14T16:00:00.000000Z",
                          "2026-11-14T16:00:00.000+00:00", "2026-02-30T16:00:00.000Z",
                          "2026-11-14T24:00:00.000Z", "2026-11-14T16:00:60.000Z",
                          "2026-11-14T16:00:00.000Z\n"):
            with self.subTest(candidate=candidate):
                self.rejected("occurred_at", candidate)
        leap = copy.deepcopy(COMMAND)
        leap["occurred_at"] = "2028-02-29T23:59:59.999Z"
        self.assertEqual(self.check(leap), [])

    def test_instant_schema_excludes_leap_seconds_and_year_zero(self):
        pattern = SCHEMA["$defs"]["instant"]["pattern"]
        for candidate in ("2016-12-31T23:59:60.000Z", "0000-01-01T00:00:00.000Z"):
            with self.subTest(candidate=candidate):
                self.assertIsNone(re.search(pattern, candidate))
                self.rejected("occurred_at", candidate)
        for candidate in ("2016-12-31T23:59:59.999Z", "0001-01-01T00:00:00.000Z"):
            with self.subTest(candidate=candidate):
                self.assertIsNotNone(re.search(pattern, candidate))
                command = copy.deepcopy(COMMAND)
                command["occurred_at"] = candidate
                self.assertEqual(self.check(command), [])

    def test_revision_int64_boundaries(self):
        for revision in (0, 1, 9223372036854775807):
            candidate = copy.deepcopy(COMMAND)
            candidate["precondition"]["revision"] = revision
            self.assertEqual(self.check(candidate), [])
        for revision in (-1, 9223372036854775808, True, 1.0, "4", None):
            candidate = copy.deepcopy(COMMAND)
            candidate["precondition"]["revision"] = revision
            self.assertTrue(self.check(candidate), revision)

    def test_schema_version_never_coerces_future_or_bool(self):
        for candidate in (0, 2, True, 1.0, "1", None):
            self.rejected("schema_version", candidate, "const")

    def test_unknown_command_and_aggregate_rejected(self):
        self.rejected("type", "table.update", "const")
        self.rejected("aggregate_type", "meal", "const")
        self.rejected("type", "fast.delete", "const")
        for value in ("table.update", None, 1):
            document = copy.deepcopy(COMMAND)
            document["type"] = value
            self.assertTrue(self.check(document, "command_envelope"))

    def test_local_only_medication_mode_cannot_enter_wire_envelope(self):
        candidate = copy.deepcopy(COMMAND)
        candidate.update(type="medicationMode.setEnabled", aggregate_type="medication_mode",
                         payload={"enabled": True})
        self.assertIn("$.type: enum", self.check(candidate, "command_envelope"))

    def test_client_owner_or_scope_not_authorization(self):
        for key in ("owner_id", "workspace_id", "consent", "server_revision"):
            document = copy.deepcopy(COMMAND)
            document[key] = "UNTRUSTED_SECRET_CANARY"
            errors = self.check(document)
            self.assertEqual(errors, ["$: additionalProperties"])
            self.assertNotIn("UNTRUSTED_SECRET_CANARY", str(errors))
        nested = copy.deepcopy(COMMAND)
        nested["payload"]["owner_id"] = COMMAND["command_id"]
        self.assertEqual(self.check(nested), ["$.payload: additionalProperties"])

    def test_invalid_precondition_union_and_nested_fields(self):
        for precondition in ({}, {"kind": "revision"}, {"kind": "after_command"},
                             {"kind": "timestamp", "revision": 4},
                             {"kind": "revision", "revision": 4, "command_id": COMMAND["command_id"]},
                             {"kind": "after_command", "command_id": "bad"}, None):
            self.rejected("precondition", precondition, "oneOf")

    def test_payload_closed_and_required(self):
        for payload in ({}, {"end_at": COMMAND["occurred_at"], "end_reason": None},
                        {"end_at": COMMAND["occurred_at"], "end_reason": "push_harder"},
                        {"end_at": "bad", "end_reason": "goal"}, None, []):
            self.rejected("payload", payload)
        absent = copy.deepcopy(COMMAND)
        del absent["payload"]["end_reason"]
        self.assertEqual(self.check(absent), [])
        for reason in (True, 1, [], {}, "", "push_harder"):
            candidate = copy.deepcopy(absent)
            candidate["payload"]["end_reason"] = reason
            self.assertTrue(self.check(candidate))
        for reason in ("goal", "choseToEat", "wellbeing", "correction", "other"):
            candidate = copy.deepcopy(COMMAND)
            candidate["payload"]["end_reason"] = reason
            self.assertEqual(self.check(candidate), [])

    def test_no_reason_fixture_and_retry_are_identical(self):
        fixture = DIRECTORY / "fixtures/fast-end-no-reason.json"
        retry = DIRECTORY / "fixtures/fast-end-no-reason-identical-retry.json"
        self.assertEqual(fixture.read_bytes(), retry.read_bytes())
        document = contracts.parse_wire_json(fixture.read_bytes())
        self.assertNotIn("end_reason", document["payload"])
        self.assertEqual(self.check(document), [])
        with self.assertRaises(contracts.ContractError):
            contracts.parse_wire_json(r'{"payload":{"end_reason":"goal","\u0065nd_reason":null}}')

    def test_accepted_requires_positive_int64_and_snapshot(self):
        accepted = json.loads((DIRECTORY / "fixtures/accepted.json").read_text())
        for key in ("server_revision", "commit_seq"):
            for value in (0, -1, 9223372036854775808, True):
                candidate = copy.deepcopy(accepted)
                candidate[key] = value
                self.assertTrue(self.check(candidate, "push_result"))
        candidate = copy.deepcopy(accepted)
        candidate["snapshot"] = {}
        self.assertTrue(self.check(candidate, "push_result"))
        del candidate["snapshot"]
        self.assertTrue(self.check(candidate, "push_result"))

    def test_erased_retry_contains_only_replay_facts(self):
        candidate = json.loads((DIRECTORY / "fixtures/erased-retry.json").read_text())
        self.assertEqual(self.check(candidate, "push_result"), [])
        for key in ("snapshot", "food_description", "old_value"):
            changed = copy.deepcopy(candidate)
            changed[key] = {"data": "PRIVATE_CANARY"}
            self.assertTrue(self.check(changed, "push_result"))
        candidate["tombstone"]["old_value"] = "PRIVATE_CANARY"
        self.assertTrue(self.check(candidate, "push_result"))

    def test_conflict_bounds_and_duplicate_related_ids(self):
        conflict = json.loads((DIRECTORY / "fixtures/conflict.json").read_text())
        for value in ([COMMAND["aggregate_id"]] * 2, [COMMAND["aggregate_id"]] * 51,
                      [None], "all_records"):
            changed = copy.deepcopy(conflict)
            changed["conflicting_record_ids"] = value
            self.assertTrue(self.check(changed, "push_result"))
        conflict["conflicting_record_ids"] = [COMMAND["aggregate_id"]]
        self.assertEqual(self.check(conflict, "push_result"), [])

    def test_per_command_partial_business_results(self):
        for status in ("invalid", "blocked_dependency", "consent_required", "generation_mismatch", "account_unavailable"):
            candidate = {"status": status, "command_id": COMMAND["command_id"], "reason": status}
            self.assertEqual(self.check(candidate, "push_result"), [])
        for status in ("success", "acknowledged", "accepted", "conflict", "already_applied", None):
            candidate = {"status": status, "command_id": COMMAND["command_id"], "reason": "safe_reason"}
            self.assertTrue(self.check(candidate, "push_result"))

    def test_consent_shape_binding_and_no_boolean_grant(self):
        consent = json.loads((DIRECTORY / "fixtures/consent-grant.json").read_text())
        for key, value in (("disclosure_sha256", "a" * 63), ("disclosure_sha256", "A" * 64),
                           ("disclosure_version", ""), ("disclosure_version", "x" * 65),
                           ("kind", "health_permission"), ("decision", True), ("decision", "yes")):
            changed = copy.deepcopy(consent)
            changed[key] = value
            self.assertTrue(self.check(changed, "consent_request"))
        consent["cloud_ai"] = True
        self.assertTrue(self.check(consent, "consent_request"))
        for kind in ("cloud_sync", "health_import_sync", "cloud_ai", "cloud_photo_processing",
                     "private_journal_sync", "social_progress", "medication_sync"):
            consent.pop("cloud_ai", None)
            consent["kind"] = kind
            self.assertEqual(self.check(consent, "consent_request"), [])

    def test_disclosure_hash_and_safe_keys_reject_trailing_newlines(self):
        for suffix in ("\n", "\r", "\r\n", " ", "\t"):
            consent = json.loads((DIRECTORY / "fixtures/consent-grant.json").read_text())
            consent["disclosure_sha256"] += suffix
            self.assertTrue(self.check(consent, "consent_request"))
            self.assertTrue(contracts.validate("validation" + suffix, SCHEMA["$defs"]["safe_key"], SCHEMA))
        self.assertEqual(contracts.validate("validation", SCHEMA["$defs"]["safe_key"], SCHEMA), [])

    def test_safe_error_rejects_raw_exception_and_bool_type(self):
        error = json.loads((DIRECTORY / "fixtures/safe-retryable-error.json").read_text())
        for key, value in (("code", "SQL private canary"), ("message_key", "private value"),
                           ("retryable", 1), ("retryable", None)):
            candidate = copy.deepcopy(error)
            candidate["error"][key] = value
            errors = self.check(candidate, "error")
            self.assertTrue(errors)
            self.assertNotIn("private", str(errors))
        error["error"]["exception"] = "PRIVATE"
        self.assertTrue(self.check(error, "error"))


class SchemaSubsetTests(unittest.TestCase):
    def test_references_must_be_known_local_definitions(self):
        self.assertIs(contracts.resolve_reference("#/$defs/instant", SCHEMA), SCHEMA["$defs"]["instant"])
        for reference in ("https://example.com/schema", "#/other", "#/$defs/missing", None, 5):
            with self.assertRaises(contracts.ContractError):
                contracts.resolve_reference(reference, SCHEMA)

    def test_schema_rejects_unknown_keywords_types_and_formats(self):
        for schema in ([], None, {"maximumItems": 1}, {"type": "number"}, {"format": "email"},
                       {"$ref": "#/$defs/missing"}, {"items": {"type": "number"}},
                       {"$ref": "#/$defs/instant", "type": "integer"},
                       {"properties": {"nested": {"type": "number"}}},
                       {"$defs": {"nested": {"type": "number"}}},
                       {"oneOf": [{"format": "email"}]}):
            with self.subTest(schema=schema), self.assertRaises(contracts.ContractError):
                contracts.check_schema(schema, SCHEMA)
        contracts.check_schema(SCHEMA, SCHEMA)
        contracts.check_schema({"title": "annotation", "description": "docs"}, {})

    def test_supported_keywords_require_supported_value_forms(self):
        wrong_values = {
            "$schema": {}, "$id": None, "title": 1, "description": [],
            "$ref": [], "type": ["string", "integer"], "format": [], "pattern": 1,
            "properties": [], "$defs": [], "required": {}, "enum": {},
            "oneOf": {}, "additionalProperties": {"type": "integer"}, "uniqueItems": 1,
            "minimum": True, "maximum": "1", "minLength": 1.0, "maxLength": None,
            "minItems": False, "maxItems": {}, "minProperties": []
        }
        for keyword, value in wrong_values.items():
            with self.subTest(keyword=keyword), self.assertRaises(contracts.ContractError):
                contracts.check_schema({keyword: value}, {})
        # Optional unconstrained additional fields and explicitly disabled uniqueness are supported.
        valid = {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": "fixture",
                 "title": "title", "description": "description", "type": "object",
                 "properties": {}, "additionalProperties": True, "required": [],
                 "minimum": -1, "maximum": 1, "minLength": 0, "maxLength": 0,
                 "minItems": 0, "maxItems": 0, "minProperties": 0, "uniqueItems": False}
        contracts.check_schema(valid, valid)
        self.assertEqual(contracts.validate({"extra": "allowed"}, {"additionalProperties": True}, {}), [])

    def test_negative_size_constraints_and_malformed_nested_shapes_rejected(self):
        for keyword in ("minLength", "maxLength", "minItems", "maxItems", "minProperties"):
            with self.subTest(keyword=keyword), self.assertRaisesRegex(contracts.ContractError, "negative schema size"):
                contracts.check_schema({keyword: -1}, {})
            contracts.check_schema({keyword: 0}, {})
        invalid = ({"properties": {1: {}}}, {"$defs": {1: {}}},
                   {"required": [1]}, {"required": [["nested"]]}, {"required": ["x", "x"]},
                   {"const": {"value": True}}, {"const": [1]}, {"const": 1.5},
                   {"enum": []}, {"enum": [{"value": True}]}, {"enum": [[1]]}, {"enum": [1.5]},
                   {"oneOf": []}, {"oneOf": [True]}, {"pattern": "["})
        for schema in invalid:
            with self.subTest(schema=schema), self.assertRaises(contracts.ContractError):
                contracts.check_schema(schema, schema)
        for value in (None, 0, True, "value"):
            contracts.check_schema({"const": value}, {})
        contracts.check_schema({"enum": [None, 0, True, "value"]}, {})
        contracts.check_schema({"required": ["a", "b"], "pattern": "^a"}, {})

    def test_reference_target_must_be_schema_object(self):
        for definitions in ([], "bad", None, {"bad": []}, {"bad": None}):
            with self.subTest(definitions=definitions), self.assertRaises(contracts.ContractError):
                contracts.resolve_reference("#/$defs/bad", {"$defs": definitions})

    def test_oneof_exactly_one_and_sibling_constraints(self):
        self.assertEqual(contracts.validate(1, {"oneOf": [{"const": 1}, {"const": 2}]}, {}), [])
        for alternatives in ([], [{}, {}], [{"const": 2}]):
            self.assertEqual(contracts.validate(1, {"oneOf": alternatives}, {}), ["$: oneOf"])
        self.assertEqual(contracts.validate(1, {"oneOf": [{}], "const": 2}, {}), ["$: const"])

    def test_json_types_do_not_coerce(self):
        for name, good, bad in (("object", {}, []), ("array", [], {}), ("string", "a", 3),
                                ("integer", 3, True), ("boolean", True, 1)):
            self.assertEqual(contracts.validate(good, {"type": name}, {}), [])
            self.assertEqual(contracts.validate(bad, {"type": name}, {}), ["$: type"])
        self.assertEqual(contracts.validate(None, {"const": None}, {}), [])
        self.assertEqual(contracts.validate(False, {"const": 0}, {}), ["$: const"])
        self.assertEqual(contracts.validate(False, {"enum": [0]}, {}), ["$: enum"])
        self.assertEqual(contracts.validate("a", {"enum": ["a", "b"]}, {}), [])

    def test_collection_bounds_and_paths(self):
        schema = {"type": "array", "minItems": 1, "maxItems": 2, "items": {"type": "integer"}}
        self.assertEqual(contracts.validate([], schema, {}), ["$: minItems"])
        self.assertEqual(contracts.validate([1, 2], schema, {}), [])
        self.assertEqual(contracts.validate([1, 2, 3], schema, {}), ["$: maxItems"])
        self.assertEqual(contracts.validate([1, "bad"], schema, {}), ["$[1]: type"])
        self.assertEqual(contracts.validate([1, 1], {"uniqueItems": True}, {}), ["$: uniqueItems"])
        self.assertEqual(contracts.validate([1, 1], {}, {}), [])
        # JSON object key order does not change the value for uniqueness checks.
        self.assertEqual(contracts.validate([{"a": 1, "b": 2}, {"b": 2, "a": 1}],
                                            {"uniqueItems": True}, {}), ["$: uniqueItems"])
        self.assertEqual(contracts.validate([1, True], {"uniqueItems": True}, {}), [])
        self.assertEqual(contracts.validate({}, {"minProperties": 1}, {}), ["$: minProperties"])
        self.assertEqual(contracts.validate({"x": 1}, {"minProperties": 1}, {}), [])
        schema = {"properties": {"nested": {"type": "boolean"}}, "required": ["nested"], "additionalProperties": False}
        self.assertEqual(contracts.validate({}, schema, {}), ["$.nested: required"])
        self.assertEqual(contracts.validate({"nested": 1}, schema, {}), ["$.nested: type"])
        self.assertEqual(contracts.validate({"unknown": "PRIVATE"}, schema, {}),
                         ["$.nested: required", "$: additionalProperties"])

    def test_string_bounds_and_numeric_limits(self):
        for value, errors in (("", ["$: minLength"]), ("a", []), ("ab", []), ("abc", ["$: maxLength"])):
            self.assertEqual(contracts.validate(value, {"minLength": 1, "maxLength": 2}, {}), errors)
        for value, errors in ((0, ["$: minimum"]), (1, []), (2, []), (3, ["$: maximum"])):
            self.assertEqual(contracts.validate(value, {"minimum": 1, "maximum": 2}, {}), errors)
        self.assertEqual(contracts.validate("abc", {"pattern": "^a"}, {}), [])
        self.assertEqual(contracts.validate("bc", {"pattern": "^a"}, {}), ["$: pattern"])
        self.assertEqual(contracts.validate(None, {}, {}), [])
        self.assertEqual(contracts.validate(False, {}, {}), [])

    def test_format_parser_and_safe_diagnostics(self):
        with self.assertRaisesRegex(contracts.ContractError, "unsupported schema format"):
            contracts.format_valid("anything", "email")
        self.assertTrue(contracts.format_valid(COMMAND["command_id"], "uuid"))
        self.assertFalse(contracts.format_valid("canary-secret", "uuid"))
        self.assertTrue(contracts.format_valid(COMMAND["occurred_at"], "date-time"))
        self.assertFalse(contracts.format_valid("2026-02-30T00:00:00.000Z", "date-time"))
        self.assertEqual(contracts.validate("private", {"format": "uuid"}, {}), ["$: format"])


class ContractSuiteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="contract-test-")
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name) / "contracts"
        shutil.copytree(DIRECTORY, self.directory)

    def manifest(self, mutate):
        path = self.directory / "manifest.json"
        manifest = json.loads(path.read_text())
        mutate(manifest)
        path.write_text(json.dumps(manifest))

    def test_empty_and_duplicate_manifest_fixtures_rejected(self):
        for operation in (lambda m: m.update(fixtures=[]),
                          lambda m: m["fixtures"].append(m["fixtures"][0])):
            original = (DIRECTORY / "manifest.json").read_text()
            (self.directory / "manifest.json").write_text(original)
            self.manifest(operation)
            with self.assertRaisesRegex(contracts.ContractError, "missing or duplicate fixture names"):
                contracts.validate_suite(self.directory)

    def test_raw_duplicate_members_and_nonfinite_constants_rejected(self):
        for raw in ('{"secret":"one","secret":"two"}',
                    r'{"type":1,"\u0074ype":2}',
                    '{"outer":[{"nested":1,"nested":2}]}',
                    '{"number":NaN}', '{"number":Infinity}',
                    '{"number":1e309}', '{"number":-1e309}'):
            with self.subTest(raw=raw), self.assertRaises(contracts.ContractError) as caught:
                contracts.parse_wire_json(raw)
            self.assertNotIn("secret", str(caught.exception))
        self.assertEqual(contracts.parse_wire_json('{"a":{"x":1},"b":{"x":2}}'),
                         {"a": {"x": 1}, "b": {"x": 2}})

    def test_suite_rejects_duplicate_members_before_schema_validation(self):
        for filename in ("service.schema.json", "manifest.json", "fixtures/fast-end.json"):
            with self.subTest(filename=filename):
                path = self.directory / filename
                original = path.read_text()
                path.write_text(original.replace("{", '{"sensitive":1,"sensitive":2,', 1))
                with self.assertRaisesRegex(contracts.ContractError, "duplicate JSON member"):
                    contracts.validate_suite(self.directory)
                path.write_text(original)

    def test_raw_invalid_encoding_and_syntax_do_not_expose_input(self):
        for raw in (b'{"SECRET_CANARY": "\xff"}', b'{"SECRET_CANARY": }'):
            with self.subTest(raw=raw), self.assertRaises(contracts.ContractError) as caught:
                contracts.parse_wire_json(raw)
            self.assertNotIn("SECRET_CANARY", repr(caught.exception))
            self.assertIsNone(caught.exception.__cause__)
            self.assertIsNone(caught.exception.__context__)

    def test_raw_strings_require_unicode_scalars(self):
        for raw in (r'{"x":"\ud800"}', r'{"\udc00":1}',
                    r'{"x":[{"nested":"\ud800X"}]}'):
            with self.subTest(raw=raw), self.assertRaises(contracts.ContractError):
                contracts.parse_wire_json(raw)
        self.assertEqual(contracts.parse_wire_json(r'{"\ud83d\ude00":"\ud83d\ude00"}'),
                         {"😀": "😀"})

    def test_raw_json_highest_surrogate_boundary(self):
        with self.assertRaisesRegex(contracts.ContractError, "invalid JSON string"):
            contracts.parse_wire_json(r'{"x":"\udfff"}')
        self.assertEqual(contracts.parse_wire_json(r'{"x":"\udbff\udfff"}'),
                         {"x": "\U0010ffff"})

    def test_raw_integer_digit_bound_is_independent_of_python_limit(self):
        for sign in ("", "-"):
            with self.subTest(sign=sign):
                value = contracts.parse_wire_json('{"x":' + sign + ('9' * 1024) + '}')
                self.assertIsInstance(value["x"], int)
                with self.assertRaisesRegex(contracts.ContractError, "integer too long"):
                    contracts.parse_wire_json('{"x":' + sign + ('9' * 1025) + '}')

    def test_unsafe_manifest_paths_rejected(self):
        for unsafe in ("/tmp/private.json", "../private.json", "fixtures/../../private.json"):
            self.manifest(lambda m: m["fixtures"][0].update(path=unsafe))
            with self.assertRaisesRegex(contracts.ContractError, "unsafe fixture path"):
                contracts.validate_suite(self.directory)

    def test_symlink_escape_and_directory_cannot_be_fixture(self):
        outside = Path(self.temp.name) / "outside.json"
        outside.write_text('{"sensitive":"CANARY"}')
        link = self.directory / "fixtures/escape.json"
        link.symlink_to(outside)
        self.manifest(lambda m: m["fixtures"][0].update(path="fixtures/escape.json"))
        with self.assertRaisesRegex(contracts.ContractError, "regular contained file"):
            contracts.validate_suite(self.directory)
        for path in ("fixtures", "missing.json", ""):
            self.manifest(lambda m: m["fixtures"][0].update(path=path))
            with self.assertRaisesRegex(contracts.ContractError, "regular contained file"):
                contracts.validate_suite(self.directory)

    def test_schema_and_manifest_symlink_escape_rejected(self):
        for filename in ("service.schema.json", "manifest.json"):
            path = self.directory / filename
            original = path.read_bytes()
            outside = Path(self.temp.name) / filename
            outside.write_bytes(original)
            path.unlink()
            path.symlink_to(outside)
            with self.assertRaisesRegex(contracts.ContractError, "regular contained file"):
                contracts.validate_suite(self.directory)
            path.unlink()
            path.write_bytes(original)

    def test_contained_regular_symlink_is_allowed(self):
        link = self.directory / "fixtures/alias.json"
        link.symlink_to(self.directory / "fixtures/fast-end.json")
        self.assertEqual(contracts.contained_file(self.directory, "fixtures/alias.json"),
                         (self.directory / "fixtures/fast-end.json").resolve())

    def test_bad_fixture_reports_only_safe_path_and_keyword(self):
        path = self.directory / "fixtures/fast-end.json"
        document = json.loads(path.read_text())
        document["schema_version"] = "PRIVATE_CANARY"
        path.write_text(json.dumps(document))
        with self.assertRaisesRegex(contracts.ContractError, r"fast-end: \$.schema_version: const") as caught:
            contracts.validate_suite(self.directory)
        self.assertNotIn("PRIVATE_CANARY", str(caught.exception))

    def test_mutated_identical_retry_bytes_rejected(self):
        path = self.directory / "fixtures/fast-end-identical-retry.json"
        path.write_text(path.read_text() + "\n")
        with self.assertRaisesRegex(contracts.ContractError, "identical retry fixture changed"):
            contracts.validate_suite(self.directory)

    def test_mutated_no_reason_retry_bytes_rejected(self):
        path = self.directory / "fixtures/fast-end-no-reason-identical-retry.json"
        path.write_text(path.read_text() + "\n")
        with self.assertRaisesRegex(contracts.ContractError, "no-reason identical retry fixture changed"):
            contracts.validate_suite(self.directory)

    def test_main_success_output_and_exit(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = contracts.main(["--directory", str(self.directory)])
        self.assertEqual(result, 0)
        self.assertEqual(output.getvalue(), "PASS: 19 synthetic contract fixtures; no runtime authorization verified\n")

    def test_main_failure_never_prints_raw_values_or_paths(self):
        for exception in (OSError("PRIVATE"), KeyError("PRIVATE"), TypeError("PRIVATE"), ValueError("PRIVATE")):
            output = io.StringIO()
            with patch.object(contracts, "validate_suite", side_effect=exception), contextlib.redirect_stdout(output):
                result = contracts.main(["--directory", str(self.directory)])
            self.assertEqual(result, 1)
            self.assertEqual(output.getvalue(), "FAIL: contract fixture validation (paths and schema must be reviewed)\n")


if __name__ == "__main__":
    unittest.main()
