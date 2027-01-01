"""The door for the first start: the goals of the old app, written by the feature that owns the table."""

from collections.abc import Mapping

from backend.src.features.goals import repository
from backend.src.shared.db import Connection
from backend.src.shared.ids import new_id


def add_goal(conn: Connection, values: Mapping[str, object], now_ms: int) -> str:
    row = new_id(now_ms)
    repository.add(conn, {**values, "id": row}, now_ms)
    return row
