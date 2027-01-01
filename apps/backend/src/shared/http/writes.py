"""What every write needs: a body that fits the contract, and one effect for one Idempotency-Key (FEAT-118)."""

import functools
import hashlib
import json
import re
from collections.abc import Callable, Iterable
from decimal import Decimal, InvalidOperation
from typing import Any, NoReturn

from backend.src.shared.db import Database, answers
from backend.src.shared.db.answers import SavedAnswer
from backend.src.shared.errors import RuleViolated, ValidationFailed
from backend.src.shared.http.contract import check_body
from backend.src.shared.web import Response, UnsupportedMediaType, make_response, request

KEY = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", re.IGNORECASE)


def no_number(word: str) -> NoReturn:
    raise ValueError(word)


def once_each(pairs: Iterable[tuple[str, Any]]) -> dict[str, Any]:
    """A name that stands twice has two values: nobody knows which one the owner wanted."""
    found: dict[str, Any] = {}
    for name, value in pairs:
        if name in found:
            raise ValueError(name)
        found[name] = value
    return found


def read_json(sent: bytes) -> object:
    """Numbers are read exactly: 0.99999999999999999999 is not 1."""
    return json.loads(sent.decode("utf-8"), parse_constant=no_number, parse_float=Decimal, object_pairs_hook=once_each)


def wanted_version() -> str:
    """The version that the owner saw. Without it an old page could write over a newer value."""
    sent = request.headers.get("If-Match", "")
    if not sent:
        raise ValidationFailed(errors=[("header:If-Match", "is missing")])
    return sent


def json_body(operation: str) -> dict[str, Any]:
    if request.mimetype != "application/json":
        raise UnsupportedMediaType
    try:
        found = read_json(request.get_data())
        json.dumps(found, ensure_ascii=False, default=str).encode("utf-8")  # half of a sign cannot be stored
    except (ValueError, InvalidOperation, RecursionError):
        raise ValidationFailed(errors=[("/", "is no readable JSON")]) from None
    if not isinstance(found, dict):
        raise ValidationFailed(errors=[("/", "is no object")])
    check_body(operation, found)
    return found


class Replays:
    """A repeat with the same key gets the same answer again and changes nothing, also after a new start of the engine.

    The answer is stored in the transaction of the write. An error is not kept, because nothing was written: the repeat
    tries again."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def once[**P](self, view: Callable[P, Response]) -> Callable[P, Response]:
        @functools.wraps(view)
        def write(*args: P.args, **kwargs: P.kwargs) -> Response:
            key, digest, now_ms = asked()
            with self._database.together() as conn:  # a second tap waits here for the answer of the first
                answers.clean(conn, now_ms)
                if (one := answers.find(conn, key)) is None:
                    answer = make_response(view(*args, **kwargs))
                    answers.keep(conn, key, kept_of(answer, digest), now_ms)
                    return answer
            return again(one, digest)

        return write

    def kept(self) -> Response | None:
        """The answer that the key of this request has already, for a view that asks a website before its write."""
        key, digest, now_ms = asked()
        with self._database.together() as conn:
            answers.clean(conn, now_ms)
            one = answers.find(conn, key)
        return again(one, digest) if one else None


def asked() -> tuple[str, str, int]:
    """The key of the request, the mark of what it asks for, and the moment."""
    key = request.headers.get("Idempotency-Key", "")
    if not KEY.fullmatch(key):
        raise ValidationFailed(errors=[("header:Idempotency-Key", "is no UUID v4")])
    sent = f"{request.method} {request.path} {request.headers.get('If-Match', '')}\n".encode() + request.get_data()
    return key.lower(), hashlib.sha256(sent).hexdigest(), answers.time_ms()


def kept_of(answer: Response, digest: str) -> SavedAnswer:
    """Every write answers with JSON or with nothing."""
    headers = answer.headers
    return SavedAnswer(
        digest, answer.status_code, answer.get_data(as_text=True) or None, headers.get("ETag"), headers.get("Location")
    )


def again(one: SavedAnswer, digest: str) -> Response:
    if one.request_digest != digest:
        raise RuleViolated("This Idempotency-Key was used for another request.")
    answer = Response(one.answer_body, one.answer_status)
    answer.headers.clear()
    if one.answer_body:
        answer.headers["Content-Type"] = "application/json"
    for name, value in (("ETag", one.version_tag), ("Location", one.location)):
        if value is not None:
            answer.headers[name] = value
    return answer
