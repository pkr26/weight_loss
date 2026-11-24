#!/usr/bin/env python3
"""Validate synthetic P0 contract fixtures with a closed JSON Schema subset.

This offline fixture harness is not request authorization or a service runtime.
Unknown schema keywords fail closed. Diagnostics contain paths/keywords, not values.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
ANNOTATIONS = {"$schema", "$id", "title", "description", "$defs"}
SUPPORTED = ANNOTATIONS | {"$ref", "type", "properties", "required", "additionalProperties",
                           "enum", "const", "pattern", "format", "minimum", "maximum",
                           "minLength", "maxLength", "minItems", "maxItems", "minProperties",
                           "items", "oneOf", "uniqueItems"}
TYPES = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool}
FORMS = {"$schema": str, "$id": str, "title": str, "description": str,
         "$ref": str, "type": str, "format": str, "pattern": str,
         "properties": dict, "$defs": dict, "required": list, "enum": list,
         "oneOf": list, "additionalProperties": bool, "uniqueItems": bool,
         "minimum": int, "maximum": int, "minLength": int, "maxLength": int,
         "minItems": int, "maxItems": int, "minProperties": int}
SCALARS = (str, int, bool, type(None))


class ContractError(ValueError):
    """Safe contract failure; never includes the rejected document."""


def check_schema(schema: dict, root: dict) -> None:
    """Reject unsupported constraints rather than silently ignoring them."""
    if not isinstance(schema, dict) or set(schema) - SUPPORTED:
        raise ContractError("unsupported schema")
    for keyword, expected in FORMS.items():
        if keyword in schema and type(schema[keyword]) is not expected:
            raise ContractError("unsupported schema form")
    for keyword in ("minLength", "maxLength", "minItems", "maxItems", "minProperties"):
        if keyword in schema and schema[keyword] < 0:
            raise ContractError("negative schema size constraint")
    for keyword in ("properties", "$defs"):
        if any(type(key) is not str for key in schema.get(keyword, {})):
            raise ContractError("schema keys must be strings")
    required = schema.get("required", [])
    if any(type(key) is not str for key in required) or len(set(required)) != len(required):
        raise ContractError("invalid required schema fields")
    if "const" in schema and type(schema["const"]) not in SCALARS:
        raise ContractError("only scalar schema constants are supported")
    if "enum" in schema:
        if not schema["enum"] or any(type(item) not in SCALARS for item in schema["enum"]):
            raise ContractError("only nonempty scalar schema enums are supported")
    if "oneOf" in schema and not schema["oneOf"]:
        raise ContractError("empty schema alternatives")
    if "pattern" in schema:
        try:
            re.compile(schema["pattern"])
        except re.error:
            raise ContractError("invalid schema pattern") from None
    if "$ref" in schema:
        resolve_reference(schema["$ref"], root)
        if set(schema) - ANNOTATIONS - {"$ref"}:
            raise ContractError("reference siblings are outside the supported subset")
    if "type" in schema and schema["type"] not in TYPES:
        raise ContractError("unsupported schema type")
    if "format" in schema and schema["format"] not in {"uuid", "date-time"}:
        raise ContractError("unsupported schema format")
    for keyword in ("properties", "$defs"):
        for child in schema.get(keyword, {}).values():
            check_schema(child, root)
    for child in schema.get("oneOf", []):
        check_schema(child, root)
    if "items" in schema:
        check_schema(schema["items"], root)


def resolve_reference(reference: str, root: dict) -> dict:
    prefix = "#/$defs/"
    if not isinstance(reference, str) or not reference.startswith(prefix):
        raise ContractError("only local definition references are supported")
    name = reference[len(prefix):]
    definitions = root.get("$defs", {})
    if not isinstance(definitions, dict) or name not in definitions:
        raise ContractError("unknown schema reference")
    if not isinstance(definitions[name], dict):
        raise ContractError("invalid schema reference target")
    return definitions[name]


def format_valid(value: str, kind: str) -> bool:
    if kind not in {"uuid", "date-time"}:
        raise ContractError("unsupported schema format")
    try:
        if kind == "uuid":
            UUID(value)
        else:
            datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ")
    except ValueError:
        return False
    return True


def validate(value: object, schema: dict, root: dict, path: str = "$") -> list[str]:
    """Return only safe field paths and violated keyword names."""
    if "$ref" in schema:
        return validate(value, resolve_reference(schema["$ref"], root), root, path)
    if "oneOf" in schema:
        matches = sum(not validate(value, candidate, root, path) for candidate in schema["oneOf"])
        if matches != 1:
            return [path + ": oneOf"]
    if "type" in schema and type(value) is not TYPES[schema["type"]]:
        return [path + ": type"]
    errors = []
    if "const" in schema and (type(value) is not type(schema["const"]) or value != schema["const"]):
        errors.append(path + ": const")
    if "enum" in schema and not any(type(value) is type(item) and value == item for item in schema["enum"]):
        errors.append(path + ": enum")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append(path + "." + key + ": required")
        if schema.get("additionalProperties") is False and set(value) - set(properties):
            errors.append(path + ": additionalProperties")
        if "minProperties" in schema and len(value) < schema["minProperties"]:
            errors.append(path + ": minProperties")
        for key in value.keys() & properties.keys():
            errors.extend(validate(value[key], properties[key], root, path + "." + key))
    if isinstance(value, list):
        for keyword, invalid in (("minItems", len(value) < schema.get("minItems", 0)),
                                 ("maxItems", len(value) > schema.get("maxItems", len(value)))):
            if invalid:
                errors.append(path + ": " + keyword)
        if schema.get("uniqueItems") and len({json.dumps(item, sort_keys=True) for item in value}) != len(value):
            errors.append(path + ": uniqueItems")
        for index, item in enumerate(value):
            if "items" in schema:
                errors.extend(validate(item, schema["items"], root, path + "[" + str(index) + "]"))
    if isinstance(value, str):
        for keyword, invalid in (("minLength", len(value) < schema.get("minLength", 0)),
                                 ("maxLength", len(value) > schema.get("maxLength", len(value)))):
            if invalid:
                errors.append(path + ": " + keyword)
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            errors.append(path + ": pattern")
        if "format" in schema and not format_valid(value, schema["format"]):
            errors.append(path + ": format")
    if type(value) is int:
        for keyword, invalid in (("minimum", value < schema.get("minimum", value)),
                                 ("maximum", value > schema.get("maximum", value))):
            if invalid:
                errors.append(path + ": " + keyword)
    return errors


def validate_suite(directory: Path) -> int:
    """Check all declared fixtures, including identical retry bytes."""
    schema = json.loads(contained_file(directory, "service.schema.json").read_text())
    manifest = json.loads(contained_file(directory, "manifest.json").read_text())
    check_schema(schema, schema)
    fixtures = manifest["fixtures"]
    if not fixtures or len({item["name"] for item in fixtures}) != len(fixtures):
        raise ContractError("missing or duplicate fixture names")
    for fixture in fixtures:
        document = json.loads(contained_file(directory, fixture["path"]).read_text())
        errors = validate(document, resolve_reference("#/$defs/" + fixture["schema_definition"], schema), schema)
        if errors:
            raise ContractError(fixture["name"] + ": " + "; ".join(errors))
    if contained_file(directory, "fixtures/fast-end.json").read_bytes() != contained_file(directory, "fixtures/fast-end-identical-retry.json").read_bytes():
        raise ContractError("identical retry fixture changed")
    return len(fixtures)


def contained_file(directory: Path, relative: str) -> Path:
    """Do not follow manifest/schema/fixture symlinks outside this suite."""
    candidate = Path(relative)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ContractError("unsafe fixture path")
    resolved = (directory / candidate).resolve()
    if directory.resolve() not in resolved.parents or not resolved.is_file():
        raise ContractError("fixture must be a regular contained file")
    return resolved


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=ROOT / "Contracts/v1")
    args = parser.parse_args(argv)
    try:
        count = validate_suite(args.directory)
    except (OSError, KeyError, TypeError, ValueError):
        print("FAIL: contract fixture validation (paths and schema must be reviewed)")
        return 1
    print(f"PASS: {count} synthetic contract fixtures; no runtime authorization verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
