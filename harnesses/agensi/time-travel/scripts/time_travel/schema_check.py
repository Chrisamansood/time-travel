"""Minimal JSON Schema validator (stdlib only).

Supports exactly the keywords used by schemas/claims-v1.json: type, const,
enum, required, properties, additionalProperties (false), items, minItems,
maxItems, minimum, maximum, maxLength, pattern. Unknown keywords (e.g.
$comment, default) are ignored.
"""
from __future__ import annotations

import re
from typing import Any

_TYPES: dict[str, tuple[type, ...]] = {
    "object": (dict,),
    "array": (list,),
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
}


def _is_type(value: Any, name: str) -> bool:
    if name in ("integer", "number") and isinstance(value, bool):
        return False
    return isinstance(value, _TYPES[name])


def _path(path: list[Any]) -> str:
    return "/".join(str(p) for p in path) or "<root>"


def validate(instance: Any, schema: dict[str, Any], path: list[Any] | None = None) -> list[str]:
    """Return a list of human-readable error strings (empty list = valid)."""
    path = path or []
    errors: list[str] = []

    if "const" in schema and instance != schema["const"]:
        errors.append(f"{_path(path)}: {instance!r} was expected to be {schema['const']!r}")
        return errors
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{_path(path)}: {instance!r} is not one of {schema['enum']!r}")
        return errors
    if "type" in schema and not _is_type(instance, schema["type"]):
        errors.append(f"{_path(path)}: {instance!r} is not of type '{schema['type']}'")
        return errors

    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{_path(path)}: '{key}' is a required property")
        props = schema.get("properties", {})
        for key, sub in props.items():
            if key in instance:
                errors.extend(validate(instance[key], sub, path + [key]))
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in props:
                    errors.append(f"{_path(path)}: unexpected property '{key}'")
    elif isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{_path(path)}: has fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{_path(path)}: has more than {schema['maxItems']} items")
        if "items" in schema:
            for i, item in enumerate(instance):
                errors.extend(validate(item, schema["items"], path + [i]))
    elif isinstance(instance, str):
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{_path(path)}: is longer than {schema['maxLength']} characters")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errors.append(f"{_path(path)}: {instance!r} does not match '{schema['pattern']}'")
    elif isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{_path(path)}: {instance} is less than the minimum of {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{_path(path)}: {instance} is greater than the maximum of {schema['maximum']}")
    return errors
