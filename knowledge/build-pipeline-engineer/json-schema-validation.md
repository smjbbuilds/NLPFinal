# Validating build output with jsonschema (Draft 2020-12)

Source (fetched 2026-12-04; jsonschema 4.26.0 docs):
- https://python-jsonschema.readthedocs.io/en/stable/
- https://python-jsonschema.readthedocs.io/en/stable/validate/
- https://json-schema.org/understanding-json-schema (redirected to the reference index)
- https://json-schema.org/understanding-json-schema/reference/object

## Package facts

- `pip install jsonschema`; full support for Draft 2020-12, 2019-09, 7, 6, 4, 3.
- Extras `format` / `format-nongpl` add deps for format checks, but "the mere presence of these dependencies - or even the specification of `format` checks in a schema - do *not* activate format checks".

## `jsonschema.validate(instance, schema, cls=None, *args, **kwargs)`

- Raises `ValidationError` if the instance is invalid, `SchemaError` if the schema is invalid.
- "will first verify that the provided schema is itself valid".
- Without `cls`: uses the validator matching the schema's `$schema`; if there is no `$schema`, "the default validator class is the latest released draft". -> Always put `$schema` in our schemas.
- For many instances with one schema, prefer a validator object: `Draft202012Validator(schema).validate(x)`.

## Validator object API

```python
from jsonschema import Draft202012Validator
Draft202012Validator.check_schema(schema)       # raises SchemaError for a bad schema
v = Draft202012Validator(schema)                 # schema "assumed to be valid"
v.is_valid(instance)                             # bool
v.validate(instance)                             # raises first error
for err in sorted(v.iter_errors(instance), key=str):   # lazily ALL errors
    print(list(err.absolute_path), err.message)
```
Format checks only with `format_checker=Draft202012Validator.FORMAT_CHECKER`.

## JSON Schema object keywords (json-schema.org)

- `properties`: per-key subschemas; "By default, leaving out properties is valid" -> use `required`.
- "By default, providing additional properties is valid" -> `additionalProperties: false` to forbid typos/unexpected keys. It only "recognizes" properties declared in the same subschema (careful with `allOf` composition; `unevaluatedProperties` exists for that case).
- `additionalProperties` can also be a schema (e.g. all extras must be strings); combine with `patternProperties`.

## Schema for `dist/data/tickets.json` (example)

```python
TICKETS_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["generated_from", "tickets"],
    "additionalProperties": False,
    "properties": {
        "generated_from": {"type": "string"},
        "tickets": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["ticket_id", "subject", "priority", "category", "sentiment", "entities"],
                "additionalProperties": False,
                "properties": {
                    "ticket_id": {"type": "string", "pattern": "^TCK-[0-9]{4}$"},
                    "subject": {"type": "string"},
                    "priority": {"enum": ["low", "medium", "high"]},
                    "category": {"type": "string"},
                    "sentiment": {"type": "number", "minimum": -1, "maximum": 1},
                    "entities": {
                        "type": "array",
                        "items": {"type": "array", "prefixItems": [{"type": "string"}, {"type": "string"}],
                                  "items": False},
                    },
                },
            },
        },
    },
}
```
(`prefixItems` + `"items": false` is the 2020-12 way to describe a fixed tuple. The enum values are placeholders - match the real triage labels.)

## Wire it into the build

```python
import json, sys
from jsonschema import Draft202012Validator

def validate_file(path, schema) -> None:
    Draft202012Validator.check_schema(schema)
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema).iter_errors(data), key=lambda e: list(e.absolute_path))
    for e in errors[:20]:
        print(f"{path}: {'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}", file=sys.stderr)
    if errors:
        sys.exit(1)          # non-zero -> Netlify build fails -> bad data never deploys
```
Validate the file **as written** (re-read from disk) so serialization bugs are caught too. Optionally ship the schema to `dist/data/schema/` so the front end and tests use the same contract.

## Gotchas

- No `$schema` -> latest draft is assumed; fine today, surprising after an upgrade.
- `format: "date-time"` etc. is ignored unless a format checker is passed.
- `items` changed meaning in 2020-12 (tuple form moved to `prefixItems`); old Draft-7 examples mislead.
- `jsonschema` is build-only; don't ship it to Pyodide.
