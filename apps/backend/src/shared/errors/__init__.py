"""Base error types (design/backend/errors-logs/errors-and-logs.json). Services raise them; the HTTP edge answers them."""

from collections.abc import Sequence
from typing import ClassVar


class AppError(Exception):
    """An expected error. `detail` is shown to the user's app: plain words, never a private value."""

    code: ClassVar[str]
    status: ClassVar[int]
    title: ClassVar[str]
    text: ClassVar[str]

    def __init__(self, detail: str | None = None, *, errors: Sequence[tuple[str, str]] = ()) -> None:
        self.detail = detail or self.text
        self.errors = [{"field": field, "message": message} for field, message in errors]
        super().__init__(self.detail)


class ValidationFailed(AppError):
    code, status, title, text = "validationError", 400, "Validation failed", "The request is not as the contract says."


class AuthRequired(AppError):
    code, status, title, text = (
        "authRequired",
        401,
        "Authentication required",
        "Missing or invalid X-DKBT-Nonce header.",
    )


class NotFound(AppError):
    code, status, title, text = "notFound", 404, "Not found", "No item with this id."


class Conflict(AppError):
    code, status, title, text = "conflict", 409, "Conflict", "The current state does not allow this."


class RateLimited(AppError):
    code, status, title, text = "rateLimited", 429, "Too many requests", "Wait before you try again."

    def __init__(self, retry_after: int, detail: str | None = None) -> None:
        super().__init__(detail)
        self.retry_after = retry_after


class UpstreamFailed(AppError):
    code, status, title, text = (
        "fetchFailed",
        502,
        "Upstream fetch failed",
        "The provider did not answer. Last-known data is kept; try again.",
    )
