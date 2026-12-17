"""Zero-dependency strict JSON Schema Draft 2020-12 validator for task/workflow contracts."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .config import SCHEMAS_DIR


class SchemaValidationError(ValueError):
    """Raised when a contract payload fails JSON Schema validation."""

    def __init__(self, schema_name: str, errors: list[str]) -> None:
        self.schema_name = schema_name
        self.errors = errors
        super().__init__(f"Schema '{schema_name}' validation failed: {'; '.join(errors)}")


_SCHEMA_CACHE: dict[str, dict[str, Any]] = {}


def load_schema(schema_name: str) -> dict[str, Any]:
    if schema_name not in _SCHEMA_CACHE:
        path = SCHEMAS_DIR / schema_name
        if not path.is_file():
            raise FileNotFoundError(f"Schema not found: {path}")
        _SCHEMA_CACHE[schema_name] = json.loads(path.read_text(encoding="utf-8"))
    return _SCHEMA_CACHE[schema_name]


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "null":
        return value is None
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "string":
        return isinstance(value, str)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    return True


def _validate_node(value: Any, schema: dict[str, Any], path: str, errors: list[str]) -> None:
    expected_type = schema.get("type")
    if expected_type is not None:
        allowed = expected_type if isinstance(expected_type, list) else [expected_type]
        if not any(_matches_type(value, t) for t in allowed):
            errors.append(f"{path}: expected type {allowed}, got {type(value).__name__}")
            return

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: value {value!r} not in enum {schema['enum']}")

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append(f"{path}: length {len(value)} < minLength {schema['minLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: value {value!r} does not match pattern {schema['pattern']!r}")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: value {value} < minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: value {value} > maximum {schema['maximum']}")

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errors.append(f"{path}: len {len(value)} < minItems {schema['minItems']}")
        if schema.get("uniqueItems"):
            seen: list[Any] = []
            for item in value:
                if item in seen:
                    errors.append(f"{path}: duplicate item {item!r} violates uniqueItems")
                    break
                seen.append(item)
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(value):
                _validate_node(item, item_schema, f"{path}[{idx}]", errors)

    if isinstance(value, dict):
        for req in schema.get("required", []):
            if req not in value:
                errors.append(f"{path}: missing required key '{req}'")
        props = schema.get("properties", {})
        add_props = schema.get("additionalProperties", True)
        for k, v in value.items():
            if k in props:
                _validate_node(v, props[k], f"{path}.{k}", errors)
            elif add_props is False:
                errors.append(f"{path}: unexpected additional property '{k}'")
            elif isinstance(add_props, dict):
                _validate_node(v, add_props, f"{path}.{k}", errors)


def validate_payload(payload: Any, schema_name: str) -> None:
    schema = load_schema(schema_name)
    errors: list[str] = []
    _validate_node(payload, schema, "$", errors)
    if errors:
        raise SchemaValidationError(schema_name, errors)


def validate_task_contract(task: dict[str, Any]) -> None:
    validate_payload(task, "task-contract.schema.json")


def validate_agent_definition(agent_def: dict[str, Any]) -> None:
    validate_payload(agent_def, "agent-definition.schema.json")


def validate_workflow(workflow: dict[str, Any]) -> None:
    validate_payload(workflow, "production-workflow.schema.json")


def validate_quality_report(report: dict[str, Any]) -> None:
    validate_payload(report, "quality-report.schema.json")
