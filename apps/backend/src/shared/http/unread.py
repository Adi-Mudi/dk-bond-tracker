"""The answer to a request that is so broken that the web server never gives it to the app."""

import time

from backend.src.shared.http import new_ulid
from backend.src.shared.http.errors import BAD_REQUEST, EDGE, INTERNAL, problem
from backend.src.shared.web import Flask, g


def refused_by_the_server(app: Flask, found: int) -> tuple[int, list[tuple[str, str]], bytes]:
    """The same Problem as every other error, with a number of its own and its line in the log.

    A number that contracts/errors.json does not know (431, 501) goes out as 400."""
    with app.test_request_context():
        g.request_id, g.started = new_ulid(), time.monotonic()
        said = app.process_response(problem(*(INTERNAL if found == 500 else EDGE.get(found, BAD_REQUEST))))
        return said.status_code, [one for one in said.headers if one[0] != "Content-Length"], said.get_data()
