import datetime as dt
from typing import Any

from backend.src.features.alerts.repository import Alert
from backend.src.features.alerts.service import AlertPage

AGENCIES = {
    "crisil": "CRISIL",
    "icra": "ICRA",
    "care": "CARE",
    "acuite": "Acuité",
    "indiaRatings": "India Ratings",
}
TITLE_LETTERS = 80


def alerts_body(page: AlertPage) -> dict[str, Any]:
    counts = page.counts
    return {
        "items": [alert_body(one) for one in page.rows],
        "nextCursor": page.cursor,
        "counts": {
            "all": sum(counts.values()),
            "danger": counts["Danger"],
            "mismatch": counts["Mismatch"],
            "payouts": counts["Reminder"],
        },
    }


def alert_body(one: Alert) -> dict[str, Any]:
    raised = dt.datetime.fromtimestamp(one.raised_at / 1000, dt.UTC)
    return {
        "id": one.row,
        "createdAt": raised.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "severity": one.severity,
        "title": lowered_title(one) if one.to else one.title,
        "body": one.body,
        "message": one.message,
        "bondId": one.bond_id,
        "action": "dismiss" if one.severity == "Danger" else "open",
        "read": bool(one.is_read),
        "direction": one.direction,
        "ratingChange": change_body(one) if one.to else None,
    }


def lowered_title(one: Alert) -> str:
    agency = AGENCIES.get(one.agency or "") or (one.agency_name or "").upper() or "An agency"
    return f"Danger: {agency} lowered it"[:TITLE_LETTERS]


def change_body(one: Alert) -> dict[str, Any]:
    return {
        "isin": one.isin,
        "company": one.company,
        "agency": one.agency,
        "agencyName": one.agency_name,
        "signal": "lowered",
        "from": one.before,
        "to": one.to,
        "on": one.on,
    }
