"""Every request against the rules of the contract (operations.json, made from it by gen_request_checks.py).

The rules are checked here, because the library takes more than a second to load on a phone (NFR-PERF-004). It is the
judge in the tests, and the way out: a request with a kind of rule that is not known here goes to it by itself."""

import re
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from decimal import Decimal
from functools import cache, lru_cache
from types import NoneType
from typing import TYPE_CHECKING, Any

from backend.src.shared import packed
from backend.src.shared.errors import ValidationFailed

if TYPE_CHECKING:
    from openapi_schema_validator import OAS31Validator

FILE = packed.SOURCE / "shared/http/operations.json"
MAX_ERRORS = 50
Rules = Mapping[str, Any]
Broken = tuple[str, str]  # the place in the request, and the name of the rule
TYPES: Mapping[object, type | tuple[type, ...]] = {
    "string": str,
    "integer": int,
    "number": (int, float, Decimal),
    "object": dict,
    "null": NoneType,
}


def is_type(value: object, kind: object) -> bool:
    if isinstance(value, bool) or kind == "boolean":
        return isinstance(value, bool) and kind == "boolean"
    if kind == "integer" and isinstance(value, float | Decimal):  # 5.0 is a whole number too
        return Decimal(value) == Decimal(value).to_integral_value()
    return isinstance(value, TYPES[kind])


def kinds_of(rules: Rules) -> Sequence[object]:
    kinds = rules.get("type", ())
    return (kinds,) if isinstance(kinds, str) else kinds


# Whether a value breaks the rule of this name. A rule for texts says nothing about a number, and the other way round.
BREAKS: Mapping[str, Callable[[Rules, Any], bool]] = {
    "additionalProperties": lambda rules, value: (
        isinstance(value, dict) and not value.keys() <= rules.get("properties", {}).keys()
    ),
    "const": lambda rules, value: value != rules["const"],
    "enum": lambda rules, value: value not in rules["enum"],
    "maxLength": lambda rules, value: isinstance(value, str) and len(value) > rules["maxLength"],
    "maximum": lambda rules, value: is_type(value, "number") and value > rules["maximum"],
    "minLength": lambda rules, value: isinstance(value, str) and len(value) < rules["minLength"],
    "minProperties": lambda rules, value: isinstance(value, dict) and len(value) < rules["minProperties"],
    "minimum": lambda rules, value: is_type(value, "number") and value < rules["minimum"],
    "oneOf": lambda rules, value: sum(not any(broken_here(one, value)) for one in rules["oneOf"]) != 1,
    "pattern": lambda rules, value: isinstance(value, str) and not re.fullmatch(rules["pattern"], value),
    "type": lambda rules, value: not any(is_type(value, kind) for kind in kinds_of(rules)),
}
NO_RULE = {"default", "format", "writeOnly"}  # the library does not refuse for these either
KNOWN = BREAKS.keys() | NO_RULE | {"properties", "required"}


@lru_cache(maxsize=1)
def operations() -> dict[str, Any]:
    found: dict[str, Any] = packed.read_json(FILE)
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
    if not errors and not_indian(value):
        errors = [(f"{lead}/isin", "is no Indian ISIN")]
    if errors:
        raise ValidationFailed(errors=sorted(errors)[:MAX_ERRORS])


def not_indian(value: object) -> bool:
    """Every bond of the app has an Indian ISIN; the contract itself still takes other countries."""
    isin = value.get("isin") if isinstance(value, dict) else None
    return isinstance(isin, str) and not isin.startswith("IN")


def broken(operation: str, part: str, value: object) -> Iterable[Broken]:
    rules = operations().get(operation, {}).get(part, {})
    return broken_here(rules, value) if is_known(rules) else broken_by_library(operation, part, value)


def broken_by_library(operation: str, part: str, value: object) -> list[Broken]:
    validator = checker(operation, part)
    if validator is None:
        return []
    return [
        ("".join(f"/{step}" for step in error.absolute_path), str(error.validator))
        for error in validator.iter_errors(value)
    ]


def is_known(rules: object) -> bool:
    """Whether every rule, also of the values inside, is of a kind that is checked here."""
    return (
        isinstance(rules, dict)
        and rules.keys() <= KNOWN
        and rules.get("additionalProperties", False) is False
        and all(kind == "boolean" or kind in TYPES for kind in kinds_of(rules))
        and whole_text(rules.get("pattern", "^$"))
        and all(isinstance(word, str | None) for word in (rules.get("const"), *rules.get("enum", ())))
        and all(is_known(one) for one in (*rules.get("properties", {}).values(), *rules.get("oneOf", ())))
    )


def whole_text(pattern: str) -> bool:
    """A pattern for the whole text: "$" alone would let a line break at the end through."""
    return pattern.startswith("^") and pattern.endswith("$")


def broken_here(rules: Rules, value: object, place: str = "") -> Iterator[Broken]:
    """In the order of the library, which is the order of the rules."""
    for rule, wanted in rules.items():
        if rule in BREAKS:
            if BREAKS[rule](rules, value):
                yield place, rule
        elif isinstance(value, dict) and rule == "required":
            yield from ((place, rule) for name in wanted if name not in value)
        elif isinstance(value, dict) and rule == "properties":
            for name, inner in wanted.items():
                if name in value:
                    yield from broken_here(inner, value[name], f"{place}/{name}")


def check_body(operation: str, body: object) -> None:
    check(operation, "body", body)


def typed(name: str, value: str, kind: object) -> object:
    if kind == "integer" and re.fullmatch(r"-?[0-9]{1,18}", value):
        return int(value)
    if kind == "number" and re.fullmatch(r"[0-9]{1,9}([.][0-9]{1,9})?", value):
        return Decimal(value)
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
