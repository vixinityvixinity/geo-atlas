"""A small JSON Schema (draft-07 subset) validator. Standard library only.

Supported keywords: type, enum, const, required, properties,
additionalProperties (bool or schema), items (schema), minItems, maxItems,
uniqueItems, minLength, pattern, minimum, maximum, exclusiveMinimum,
anyOf, oneOf, $ref to "#/definitions/..." or "#/$defs/...".
Unknown keywords such as format, title and description are ignored.
"""
import json
import re

_TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


def _canon(v):
    return json.dumps(v, sort_keys=True, ensure_ascii=False)


def validate(instance, schema, root=None, path="$"):
    """Return a list of (path, message) problems. Empty list means valid."""
    root = schema if root is None else root
    out = []
    if schema is True or schema == {}:
        return out
    if schema is False:
        return [(path, "no value is allowed here")]
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            return [(path, f"unsupported $ref {ref}")]
        target = root
        for part in ref[2:].split("/"):
            target = target[part]
        out += validate(instance, target, root, path)
    t = schema.get("type")
    if t is not None:
        types = t if isinstance(t, list) else [t]
        if not any(_TYPES[x](instance) for x in types):
            return out + [(path, f"expected {'/'.join(types)}, got {type(instance).__name__}")]
    if "const" in schema and instance != schema["const"]:
        out.append((path, f"must equal {schema['const']!r}"))
    if "enum" in schema and instance not in schema["enum"]:
        out.append((path, f"{instance!r} not in {schema['enum']}"))
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            out.append((path, f"shorter than {schema['minLength']}"))
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            out.append((path, f"{instance!r} does not match {schema['pattern']}"))
    if _TYPES["number"](instance):
        if "minimum" in schema and instance < schema["minimum"]:
            out.append((path, f"{instance} < minimum {schema['minimum']}"))
        if "maximum" in schema and instance > schema["maximum"]:
            out.append((path, f"{instance} > maximum {schema['maximum']}"))
        if "exclusiveMinimum" in schema and instance <= schema["exclusiveMinimum"]:
            out.append((path, f"{instance} <= exclusiveMinimum {schema['exclusiveMinimum']}"))
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            out.append((path, f"fewer than {schema['minItems']} items"))
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            out.append((path, f"more than {schema['maxItems']} items"))
        if schema.get("uniqueItems"):
            seen = set()
            for i, item in enumerate(instance):
                k = _canon(item)
                if k in seen:
                    out.append((f"{path}[{i}]", "duplicate item"))
                seen.add(k)
        if isinstance(schema.get("items"), dict):
            for i, item in enumerate(instance):
                out += validate(item, schema["items"], root, f"{path}[{i}]")
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                out.append((path, f"missing required property {key!r}"))
        props = schema.get("properties", {})
        for key, value in instance.items():
            if key in props:
                out += validate(value, props[key], root, f"{path}.{key}")
            else:
                extra = schema.get("additionalProperties", True)
                if extra is False:
                    out.append((path, f"unexpected property {key!r}"))
                elif isinstance(extra, dict):
                    out += validate(value, extra, root, f"{path}.{key}")
    for keyword in ("anyOf", "oneOf"):
        if keyword in schema:
            passing = sum(1 for sub in schema[keyword] if not validate(instance, sub, root, path))
            if passing == 0 or (keyword == "oneOf" and passing > 1):
                out.append((path, f"must match {'exactly one' if keyword == 'oneOf' else 'at least one'} of {keyword}"))
    return out
