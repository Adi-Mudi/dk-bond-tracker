"""The one door to the library that opens the port of the engine; read only when the engine starts."""

from collections.abc import Callable
from http import HTTPStatus
from typing import Any

import waitress

from backend.src.shared.config import Serving

__all__ = ["create_server"]


def create_server(
    app: Any,
    refusal: Callable[[Any, int], tuple[int, list[tuple[str, str]], bytes]],
    port: int,
    how: Serving,
) -> Any:
    """`refusal` writes the answer to a request that is so broken that the app never sees it."""
    server = waitress.create_server(app, host=how.host, port=port, threads=how.threads, ident=how.name)
    channel = server.channel_class

    def execute(task: Any) -> None:
        status, headers, body = refusal(app, task.request.error.code)
        task.status = f"{status} {HTTPStatus(status).phrase}"
        task.response_headers.extend(headers)
        task.set_close_on_finish()
        task.content_length = len(body)
        task.write(body)

    refused = type("Refused", (channel.error_task_class,), {"execute": execute})
    server.channel_class = type("Channel", (channel,), {"error_task_class": refused})
    return server
