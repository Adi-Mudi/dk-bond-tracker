from datetime import UTC
from typing import Any

from backend.src.features.sync.round import SyncState

FAULTS = {
    "noInternet": ("fetchFailed", 502, "No internet"),
    "websites": ("fetchFailed", 502, "Upstream fetch failed"),
    "internal": ("internalError", 500, "Internal error"),
}


def sync_body(one: SyncState) -> dict[str, Any]:
    fault = FAULTS[one.failure] if one.failure else None
    return {
        "state": one.state,
        "success": one.state != "failure",
        "lastFetched": one.last_fetched
        and one.last_fetched.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "stale": one.state == "failure" and one.last_fetched is not None,
        "error": fault and dict(zip(("code", "status", "title"), fault, strict=True)),
        "done": one.done,
        "total": one.total,
        "failed": one.failed,
        "failure": one.failure,
        "waitSeconds": one.wait_seconds,
        "nseReading": one.trading.reading,
        "nseSilent": one.trading.silent,
        "latestTradingDay": one.trading.latest and one.trading.latest.isoformat(),
    }
