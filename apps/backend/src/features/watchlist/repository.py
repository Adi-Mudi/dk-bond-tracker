"""The only place with the statements of the Watchlist. Each function runs inside the caller's transaction."""

import datetime as dt
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from backend.src.features.sync import saved
from backend.src.features.sync.names import name_key
from backend.src.features.watchlist.own_values import Own, loaded, written
from backend.src.features.watchlist.rules import Active
from backend.src.shared.ids import new_id

PLAN = ("planned_amount_minor", "offered_yield_percent", "planned_quantity", "broker_name", "source_note")
ENTRY = (
    "SELECT p.id, p.bond_instrument_id, b.isin, b.issuer_company_id, b.bond_name, b.series, b.exchange, b.start_on,"
    " p.goal_id, p.saved_at, p.updated_at, p.row_version, p.own_values, v.watch_state = 'watching' AS watching,"
    " p.planned_amount_minor, p.offered_yield_percent, p.planned_quantity, p.broker_name, p.source_note,"
    " f.company_name, f.issuer_type, f.listing_status, f.is_secured, f.face_value_minor, f.coupon_percent, f.payout_cycle,"
    " f.credit_day, f.maturity_on, f.has_no_end_date"
    " FROM bond_position p JOIN bond_instrument b ON b.id = p.bond_instrument_id"
    " JOIN v_bond_fact f ON f.bond_position_id = p.id JOIN v_bond_position v ON v.bond_position_id = p.id"
)


ORDER = " ORDER BY p.saved_at, p.id"
ONE = ENTRY + " WHERE p.id = ?" + ORDER
WATCHED = ENTRY + " WHERE v.watch_state = 'watching' AND v.is_active" + ORDER
WATCHED_OF = ENTRY + " WHERE b.isin = ? AND v.watch_state = 'watching' AND v.is_active" + ORDER
ADD = (
    "INSERT INTO bond_position ("
    "id, bond_instrument_id, saved_at, created_at, updated_at, planned_amount_minor, offered_yield_percent, "
    "planned_quantity, broker_name, source_note"
    ") VALUES ("
    ":id, :bond_instrument_id, :saved_at, :created_at, :updated_at, :planned_amount_minor, "
    ":offered_yield_percent, :planned_quantity, :broker_name, :source_note"
    ")"
)
ADD_OLD = (
    "INSERT INTO bond_position ("
    "id, bond_instrument_id, goal_id, broker_name, planned_amount_minor, offered_yield_percent, "
    "source_note, limit_override_minor, limit_override_acknowledged_at, saved_at, planned_quantity"
    ") VALUES ("
    ":id, :bond_instrument_id, :goal_id, :broker_name, :planned_amount_minor, :offered_yield_percent, "
    ":source_note, :limit_override_minor, :limit_override_acknowledged_at, :saved_at, :planned_quantity"
    ")"
)
CHANGE_PLAN = (
    "UPDATE bond_position SET"
    " planned_amount_minor = iif(:has_planned_amount_minor, :planned_amount_minor, planned_amount_minor),"
    " offered_yield_percent = iif(:has_offered_yield_percent, :offered_yield_percent, offered_yield_percent),"
    " planned_quantity = iif(:has_planned_quantity, :planned_quantity, planned_quantity),"
    " broker_name = iif(:has_broker_name, :broker_name, broker_name),"
    " source_note = iif(:has_source_note, :source_note, source_note),"
    " updated_at = :now WHERE id = :row"
)


@dataclass(frozen=True)
class Entry:
    """One entry of a bond at one broker; `facts` are the values that count, `own` those the owner typed."""

    row: str
    bond: str
    isin: str
    company_key: str
    watching: bool
    version: int
    saved_at: int
    updated_at: int
    values: Mapping[str, Any]
    own: Own

    @property
    def maturity_on(self) -> dt.date | None:
        found = self.values["maturity_on"]
        return dt.date.fromisoformat(found) if found else None


def entries_of(cursor: sqlite3.Cursor) -> list[Entry]:
    names = [column[0] for column in cursor.description]
    return [as_entry(dict(zip(names, tuple(row), strict=True))) for row in cursor]


def as_entry(row: Mapping[str, Any]) -> Entry:
    return Entry(
        row["id"],
        row["bond_instrument_id"],
        row["isin"],
        row["issuer_company_id"],
        bool(row["watching"]),
        row["row_version"],
        row["saved_at"],
        row["updated_at"],
        row,
        loaded(row["own_values"]),
    )


def entry(conn: sqlite3.Connection, row: str) -> Entry | None:
    found = entries_of(conn.execute(ONE, (row,)))
    return found[0] if found else None


def watched(conn: sqlite3.Connection) -> list[Entry]:
    return entries_of(conn.execute(WATCHED))


def watched_of(conn: sqlite3.Connection, isin: str) -> list[Entry]:
    return entries_of(conn.execute(WATCHED_OF, (isin,)))


def holdings(conn: sqlite3.Connection) -> int:
    return int(conn.execute("SELECT count(*) FROM holding").fetchone()[0])


def kept_sort(conn: sqlite3.Connection) -> str:
    return str(conn.execute("SELECT watchlist_sort FROM app_settings").fetchone()[0])


def active(conn: sqlite3.Connection) -> list[Active]:
    rows = conn.execute(
        "SELECT v.bond_position_id, v.isin, v.issuer_company_id, v.normalised_name, f.company_name, v.broker_name,"
        " v.broker_key, v.watch_state FROM v_bond_position v JOIN v_bond_fact f ON f.bond_position_id = v.bond_position_id"
        " WHERE v.is_active ORDER BY v.saved_at, v.bond_position_id"
    )
    found = []
    for row, isin, company, name, shown, broker, key, state in rows.fetchall():
        left_out = frozenset() if name else names_left_out(conn, company)
        found.append(
            Active(row, isin, company, name or name_key(shown), shown, broker, key, state == "watching", left_out)
        )
    return found


def names_left_out(conn: sqlite3.Connection, company: str) -> frozenset[str]:
    return frozenset(name_key(one) for one in saved.names_left_out(conn, company))


def company_of(conn: sqlite3.Connection, isin: str) -> tuple[str, str]:
    """Id and name for comparing of the company with the code of the ISIN; both empty when it is not stored."""
    row = conn.execute("SELECT id, normalised_name FROM issuer_company WHERE issuer_code = ?", (isin[3:7],)).fetchone()
    return (row[0], row[1] or "") if row else ("", "")


def add_entry(conn: sqlite3.Connection, bond: str, plan: Mapping[str, object], now_ms: int) -> str:
    row = new_id(now_ms)
    values: dict[str, object] = {
        "id": row,
        "bond_instrument_id": bond,
        "saved_at": now_ms,
        "created_at": now_ms,
        "updated_at": now_ms,
    }
    values |= {name: plan.get(name) for name in PLAN}
    conn.execute(ADD, values)
    conn.execute(
        "INSERT INTO watchlist_entry (bond_position_id, created_at, updated_at) VALUES (?, ?, ?)", (row, now_ms, now_ms)
    )
    log(conn, row, ("saved", None, None, None), now_ms)
    return row


def add_old_entry(conn: sqlite3.Connection, values: Mapping[str, object]) -> None:
    """An entry of the old app: its log begins with the first change here."""
    conn.execute(ADD_OLD, values)
    conn.execute("INSERT INTO watchlist_entry (bond_position_id) VALUES (?)", (values["id"],))


def brokers_of(conn: sqlite3.Connection, isin: str) -> list[str]:
    """The brokers of the watched entries of one bond, as they were typed."""
    rows = conn.execute(
        "SELECT p.broker_name FROM bond_position p JOIN bond_instrument b ON b.id = p.bond_instrument_id"
        " JOIN watchlist_entry w ON w.bond_position_id = p.id WHERE b.isin = ?",
        (isin,),
    )
    return [name or "" for (name,) in rows]


def change_plan(conn: sqlite3.Connection, old: Entry, plan: Mapping[str, object], now_ms: int) -> None:
    changed = {name: plan[name] for name in PLAN if name in plan and plan[name] != old.values[name]}
    if not changed:
        return
    told: dict[str, object] = {f"has_{name}": name in changed for name in PLAN}
    told |= {name: changed.get(name) for name in PLAN}
    conn.execute(CHANGE_PLAN, {**told, "now": now_ms, "row": old.row})
    for name, value in changed.items():
        log(conn, old.row, ("fieldFilled", name, old.values[name], value), now_ms)


def change_own(conn: sqlite3.Connection, one: Entry, own: Own, website: Own, now_ms: int) -> None:
    """Stores the own values of one entry; the log says for each fact which value counted before and which counts now."""
    changed = sorted(name for name in {*one.own, *own} if one.own.get(name) != own.get(name))
    if not changed:
        return
    conn.execute(
        "UPDATE bond_position SET own_values = ?, updated_at = ? WHERE id = ?", (written(own), now_ms, one.row)
    )
    for name in changed:
        before, after = (values.get(name, website.get(name)) for values in (one.own, own))
        log(conn, one.row, ("fieldFilled", name, before, after), now_ms)


def log(conn: sqlite3.Connection, row: str, said: tuple[str, str | None, object, object], now_ms: int) -> None:
    """One row of the Change Log. A second change of one field in the same moment, or after the clock went back, is later."""
    action, field, old, new = said
    last = conn.execute(
        "SELECT max(logged_at) FROM change_log WHERE bond_position_id = ? AND action_code = ? AND changed_field IS ?",
        (row, action, field),
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO change_log (id, bond_position_id, action_code, changed_field, old_value, new_value, actor, logged_at)"
        " VALUES (?, ?, ?, ?, ?, ?, 'user', ?)",
        (new_id(now_ms), row, action, field, as_text(old), as_text(new), max(now_ms, (last or 0) + 1)),
    )


def as_text(value: object) -> str | None:
    if isinstance(value, dict):
        return " ".join(part for part in (value["grade"], value["agency"]) if part)
    return None if value is None else str(value)


def remove_entry(conn: sqlite3.Connection, one: Entry) -> bool:
    """The entry with its log and its own values; answers whether it was the last one of the bond."""
    conn.execute("DELETE FROM change_log WHERE bond_position_id = ?", (one.row,))
    conn.execute("DELETE FROM watchlist_entry WHERE bond_position_id = ?", (one.row,))
    conn.execute("DELETE FROM bond_position WHERE id = ?", (one.row,))
    left = conn.execute("SELECT 1 FROM bond_position WHERE bond_instrument_id = ?", (one.bond,)).fetchone()
    return left is None


def saved_entry(conn: sqlite3.Connection, isin: str) -> tuple[bool, str | None]:
    row = conn.execute(
        "SELECT p.broker_name FROM bond_instrument b JOIN bond_position p ON p.bond_instrument_id = b.id"
        " WHERE b.isin = ? ORDER BY p.saved_at DESC LIMIT 1",
        (isin,),
    ).fetchone()
    return (False, None) if row is None else (True, row[0])
