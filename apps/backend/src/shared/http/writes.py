"""What every write needs: a body that fits the contract, and one effect for one Idempotency-Key (FEAT-118)."""

import functools
import hashlib
import json
import re
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, NoReturn

from flask import Response, make_response, request
from werkzeug.exceptions import UnsupportedMediaType

from backend.src.shared.errors import RuleViolated, ValidationFailed
from backend.src.shared.http.contract import check_body

KEY = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", re.IGNORECASE)
KEPT_S = 24 * 60 * 60
KEPT = 500


def no_number(word: str) -> NoReturn:
    raise ValueError(word)


def json_body(operation: str) -> dict[str, Any]:
    if request.mimetype != "application/json":
        raise UnsupportedMediaType
    try:
        found = json.loads(request.get_data().decode("utf-8"), parse_constant=no_number)
        json.dumps(found, ensure_ascii=False).encode("utf-8")  # half of a sign cannot be stored
    except (ValueError, RecursionError):
        raise ValidationFailed(errors=[("/", "is no readable JSON")]) from None
    if not isinstance(found, dict):
        raise ValidationFailed(errors=[("/", "is no object")])
    check_body(operation, found)
    return found


@dataclass
class Kept:
    print: str
    guard: threading.Lock
    at: float
    answer: Response | None = None


class Replays:
    """The answers of the last writes, only in memory: a repeat with the same key gets the same answer again.

    An error is not kept, because nothing was written: the repeat tries again."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._kept: OrderedDict[str, Kept] = OrderedDict()

    def once[**P](self, view: Callable[P, Response]) -> Callable[P, Response]:
        @functools.wraps(view)
        def write(*args: P.args, **kwargs: P.kwargs) -> Response:
            key = request.headers.get("Idempotency-Key", "")
            if not KEY.fullmatch(key):
                raise ValidationFailed(errors=[("header:Idempotency-Key", "is no UUID v4")])
            sent = (
                f"{request.method} {request.path} {request.headers.get('If-Match', '')}\n".encode() + request.get_data()
            )
            one = self._entry(key.lower(), hashlib.sha256(sent).hexdigest())
            with one.guard:  # a second tap waits here for the answer of the first
                if one.answer is None:
                    answer = make_response(view(*args, **kwargs))
                    one.answer = copy_of(answer)
                    return answer
                return copy_of(one.answer)

        return write

    def _entry(self, key: str, print_: str) -> Kept:
        with self._guard:
            now = time.monotonic()
            while self._kept and (len(self._kept) >= KEPT or next(iter(self._kept.values())).at < now - KEPT_S):
                self._kept.popitem(last=False)
            one = self._kept.setdefault(key, Kept(print_, threading.Lock(), now))
        if one.print != print_:
            raise RuleViolated("This Idempotency-Key was used for another request.")
        return one


def copy_of(answer: Response) -> Response:
    kept = Response(answer.get_data(), answer.status_code)
    kept.headers.clear()
    kept.headers.extend((name, value) for name, value in answer.headers if name in ("Content-Type", "ETag", "Location"))
    return kept
