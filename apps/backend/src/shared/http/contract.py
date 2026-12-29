"""Every request against the rules of the contract (operations.json, made from it by gen_request_checks.py).

A flat request, as every question and the order of the list, is checked here; every other body is checked by the
library. The library takes a second to load on a phone, so the first list comes without it (NFR-PERF-004)."""

import json
import re
import threading
import time
from collections.abc import Iterable, Mapping, Sequence
from functools import cache, lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

from backend.src.shared import logging as log
from backend.src.shared.errors import ValidationFailed

if TYPE_CHECKING:
    from openapi_schema_validator import OAS31Validator

FILE = Path(__file__).with_name("operations.json")
MAX_ERRORS = 50
Broken = tuple[str, str]  # the place in the request, and the name of the rule
TYPES: Mapping[object, type | tuple[type, ...]] = {
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
}
NO_RULE = {"default", "format"}  # the library does not refuse for these two either
OF_A_REQUEST = {"type", "additionalProperties", "properties", "required"}
OF_A_VALUE = {"type", "enum", "minimum", "maximum", "minLength", "maxLength", "pattern"} | NO_RULE
LOAD_JOB, LOAD_AFTER_S = "loadRequestChecks", 2.0
_load_begun = threading.Lock()


@lru_cache(maxsize=1)
def operations() -> dict[str, Any]:
    found: dict[str, Any] = json.loads(FILE.read_text(encoding="utf-8"))
    return found


@cache
def checker(operation: str, part: str) -> "OAS31Validator | None":
    schema = operations().get(operation, {}).get(part)
    if not schema:
        return None
    from openapi_schema_validator import OAS31Validator

    return OAS31Validator(schema)


def check(operation: str, part: str, value: object) -> None:
    lead = "" if part == "body" else f"{part}:"
    errors = [
        (f"{lead}{place or '/'}", f"does not meet the rule: {rule}") for place, rule in broken(operation, part, value)
    ]
    if errors:
        raise ValidationFailed(errors=sorted(errors)[:MAX_ERRORS])


def broken(operation: str, part: str, value: object) -> Iterable[Broken]:
    rules = operations().get(operation, {}).get(part)
    if rules and isinstance(value, dict) and is_flat(rules):
        return broken_here(rules, value)
    return broken_by_library(operation, part, value)


def broken_by_library(operation: str, part: str, value: object) -> list[Broken]:
    validator = checker(operation, part)
    if validator is None:
        return []
    return [
        ("".join(f"/{step}" for step in error.absolute_path), str(error.validator))
        for error in validator.iter_errors(value)
    ]


def is_flat(rules: Mapping[str, Any]) -> bool:
    """Whether every rule of the request is known here. A new kind of rule goes to the library by itself."""
    return (
        rules.keys() <= OF_A_REQUEST
        and rules.get("additionalProperties") is False
        and all(
            one.keys() <= OF_A_VALUE
            and isinstance(one.get("type"), str)
            and one["type"] in TYPES
            and all(isinstance(word, str) for word in one.get("enum", ()))
            for one in rules.get("properties", {}).values()
        )
    )


def broken_here(rules: Mapping[str, Any], values: Mapping[str, object]) -> list[Broken]:
    known = rules.get("properties", {})
    found = [("", "additionalProperties")] if values.keys() - known.keys() else []
    found += [("", "required") for name in rules.get("required", ()) if name not in values]
    found += [
        (f"/{name}", rule) for name, value in values.items() for rule in broken_by_value(known.get(name, {}), value)
    ]
    return found


def broken_by_value(rules: Mapping[str, Any], value: object) -> list[str]:
    """The names of the broken rules. A rule for texts says nothing about a number, and the other way round."""
    is_flag = isinstance(value, bool)
    if isinstance(value, float) and value.is_integer():  # 5.0 is a whole number too
        value = int(value)
    found = []
    if "type" in rules and not (isinstance(value, TYPES[rules["type"]]) and is_flag == (rules["type"] == "boolean")):
        found.append("type")
    if "enum" in rules and value not in rules["enum"]:
        found.append("enum")
    if isinstance(value, str):
        found += ["minLength"] if len(value) < rules.get("minLength", 0) else []
        found += ["maxLength"] if len(value) > rules.get("maxLength", len(value)) else []
        found += ["pattern"] if not re.search(rules.get("pattern", ""), value) else []
    elif isinstance(value, (int, float)) and not is_flag:
        found += ["minimum"] if value < rules.get("minimum", value) else []
        found += ["maximum"] if value > rules.get("maximum", value) else []
    return found


def load_later() -> None:
    """Loads the library once, a moment after the first list, so that the first Save does not wait for it.

    A write that comes earlier loads it itself, or waits for the rest of this loading."""
    if _load_begun.acquire(blocking=False):
        timer = threading.Timer(LOAD_AFTER_S, load_library)
        timer.daemon = True
        timer.start()


def load_library() -> None:
    began = time.monotonic()
    try:
        for name in operations():
            checker(name, "body")
    except Exception as error:  # noqa: BLE001 - the log tells it, and the next write tries again and fails openly
        log.event("job_failed", jobType=LOAD_JOB, code="internalError", **log.error_fields(error))
        return
    log.event("job_finished", jobType=LOAD_JOB, durationMs=int((time.monotonic() - began) * 1000), counts={})


def check_body(operation: str, body: object) -> None:
    check(operation, "body", body)


def typed(name: str, value: str, kind: object) -> object:
    if kind == "integer" and re.fullmatch(r"-?[0-9]{1,18}", value):
        return int(value)
    if kind == "number" and re.fullmatch(r"[0-9]{1,9}([.][0-9]{1,9})?", value):
        return float(value)
    if kind == "boolean" and value in ("true", "false"):
        return value == "true"
    return value.upper() if name == "isin" else value


def check_query(operation: str, query: Mapping[str, Sequence[str]]) -> dict[str, Any]:
    twice = [(f"query:/{name}", "does not meet the rule: once") for name, sent in query.items() if len(sent) != 1]
    if twice:
        raise ValidationFailed(errors=sorted(twice)[:MAX_ERRORS])
    rules = operations().get(operation, {}).get("query", {})
    if not query and not rules.get("required"):
        return {}
    known = rules.get("properties", {})
    values = {name: typed(name, sent[0], known.get(name, {}).get("type")) for name, sent in query.items()}
    check(operation, "query", values)
    return values
