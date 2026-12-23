import json
import re
from collections.abc import Mapping
from functools import cache, lru_cache
from pathlib import Path
from typing import Any

from openapi_schema_validator import OAS31Validator

from backend.src.shared.errors import ValidationFailed

FILE = Path(__file__).with_name("operations.json")
MAX_ERRORS = 50


@lru_cache(maxsize=1)
def operations() -> dict[str, Any]:
    found: dict[str, Any] = json.loads(FILE.read_text(encoding="utf-8"))
    return found


@cache
def checker(operation: str, part: str) -> OAS31Validator | None:
    schema = operations().get(operation, {}).get(part)
    return OAS31Validator(schema) if schema else None


def check(operation: str, part: str, value: object) -> None:
    validator = checker(operation, part)
    if validator is None:
        return
    lead = "" if part == "body" else f"{part}:"
    errors = []
    for error in validator.iter_errors(value):
        place = "".join(f"/{step}" for step in error.absolute_path)
        errors.append((f"{lead}{place or '/'}", f"does not meet the rule: {error.validator}"))
    if errors:
        raise ValidationFailed(errors=sorted(errors)[:MAX_ERRORS])


def check_body(operation: str, body: object) -> None:
    check(operation, "body", body)


def typed(name: str, value: str, kind: object) -> object:
    if kind == "integer" and re.fullmatch(r"-?[0-9]{1,18}", value):
        return int(value)
    if kind == "boolean" and value in ("true", "false"):
        return value == "true"
    return value.upper() if name == "isin" else value


def check_query(operation: str, query: Mapping[str, str]) -> dict[str, Any]:
    known = operations().get(operation, {}).get("query", {}).get("properties", {})
    values = {name: typed(name, value, known.get(name, {}).get("type")) for name, value in query.items()}
    check(operation, "query", values)
    return values
