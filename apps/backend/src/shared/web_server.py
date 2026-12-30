"""The one door to the library that opens the port of the engine; read only when the engine starts."""

from collections.abc import Callable
from typing import Any

import waitress

__all__ = ["create_server"]


def create_server(app: Any, refusal: Callable[[int], tuple[dict[str, str], bytes]], **options: Any) -> Any:
    """`refusal` writes the answer to a request that is so broken that the app never sees it."""
    server = waitress.create_server(app, **options)
    channel = server.channel_class

    def execute(task: Any) -> None:
        error = task.request.error
        headers, body = refusal(error.code)
        task.status = f"{error.code} {error.reason}"
        task.response_headers.extend(headers.items())
        task.set_close_on_finish()
        task.content_length = len(body)
        task.write(body)

    refused = type("Refused", (channel.error_task_class,), {"execute": execute})
    server.channel_class = type("Channel", (channel,), {"error_task_class": refused})
    return server
