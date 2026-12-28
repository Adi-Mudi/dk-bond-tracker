"""The only place with the statements of the fetch merge (FEAT-237 XC-1). Each function runs inside the caller's transaction."""

import datetime as dt
import json
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from backend.src.features.sync.columns import as_column, as_day, as_days, as_percent, as_text, as_yes_or_no
from backend.src.features.sync.evidence import Heard, Sentence
from backend.src.features.sync.joining import FACTS, FactChange, Joined, Stored
from backend.src.features.sync.names import name_key
from backend.src.features.sync.rating_facts import Lowered, Signal
from backend.src.features.sync.rules import Rating, SourceFacts, grade
from backend.src.shared.ids import new_id
from backend.src.shared.texts import CAME_IN, COMPLETE

COLUMNS = {name: name for name in FACTS} | {
    "company": "company_name",
    "secured": "is_secured",
    "can_end_early": "has_early_end",
    "cover_text": "cover_description",
    "deep_discount": "is_deep_discount",
}
NAMES = {column: name for name, column in COLUMNS.items()}
OF_RATING = {
    "grade": "grade",
    "agency": "rating_agency",
    "outlook": "outlook",
    "rated_on": "rated_on",
    "name": "agency_name",
    "action": "rating_action",
    "watch": "rating_watch",
    "text": "sent_grade",
}
OF_BOND = tuple(name for name in FACTS if name != "company")
TAKEN = (
    "SELECT 1 FROM v_bond_position v JOIN issuer_company c ON c.id = ?"
    " WHERE v.is_active AND v.issuer_company_id <> c.id AND c.normalised_name <> '' AND v.normalised_name = c.normalised_name"
)
TYPED = (  # the names the owner typed at active bonds of other companies, where no website name is stored
    "SELECT f.company_name FROM v_bond_position v JOIN v_bond_fact f ON f.bond_position_id = v.bond_position_id"
    " WHERE v.is_active AND v.issuer_company_id <> ? AND f.website_company_name IS NULL"
)


@dataclass(frozen=True)
class Run:
    started_at: int
    finished_at: int
    trigger: str
    outcome: str
    ok: int = 0
    failed: int = 0
    error_code: str | None = None
    error_detail: str | None = None


@dataclass(frozen=True)
class Snapshot:
    source: str
    outcome: str
    facts: SourceFacts | None = None
    error: str | None = None


def insert(conn: sqlite3.Connection, table: str, values: Mapping[str, object]) -> int:
    marks = ", ".join("?" * len(values))
    sql = f"INSERT INTO {table} ({', '.join(values)}) VALUES ({marks})"  # noqa: S608 - names from this file
    return conn.execute(sql, tuple(values.values())).rowcount


def company_of(conn: sqlite3.Connection, isin: str, now_ms: int) -> tuple[str, str | None]:
    """The Issuer Company of the ISIN (characters 4 to 7), made when it is not there yet."""
    row = conn.execute("SELECT id, company_name FROM issuer_company WHERE issuer_code = ?", (isin[3:7],)).fetchone()
    if row:
        return row[0], row[1]
    company = new_id(now_ms)
    insert(conn, "issuer_company", {"id": company, "issuer_code": isin[3:7]})
    return company, None


def name_company(conn: sqlite3.Connection, company: str, name: str) -> bool:
    """Writes the name, or leaves the old one and answers False when it belongs to another active company (B1)."""
    conn.execute("SAVEPOINT company_name")
    try:
        conn.execute("UPDATE issuer_company SET company_name = ? WHERE id = ?", (name, company))
        typed = {name_key(row[0]) for row in conn.execute(TYPED, (company,))} - {""}
        taken = conn.execute(TAKEN, (company,)).fetchone() is not None or name_key(name) in typed
    except sqlite3.IntegrityError as refused:
        if not str(refused).startswith("B1"):
            raise
        taken = True
    if taken:
        conn.execute("ROLLBACK TO company_name")
    conn.execute("RELEASE company_name")
    return not taken


def bond_id(conn: sqlite3.Connection, isin: str) -> str | None:
    row = conn.execute("SELECT id FROM bond_instrument WHERE isin = ?", (isin,)).fetchone()
    return row[0] if row else None


def add_bond(conn: sqlite3.Connection, isin: str, company: str, now_ms: int) -> str:
    """A bond with only its ISIN: never fetched, so its time is empty."""
    bond = new_id(now_ms)
    insert(
        conn,
        "bond_instrument",
        {"id": bond, "isin": isin, "issuer_company_id": company, "created_at": now_ms, "updated_at": now_ms},
    )
    return bond


def read_bond(conn: sqlite3.Connection, isin: str) -> Stored | None:
    names = ", ".join(f"b.{COLUMNS[name]}" for name in OF_BOND)
    row = conn.execute(
        f"SELECT b.id, c.company_name, b.field_sources, b.is_unrated, b.has_no_end_date, b.last_fetched_at, b.field_days, {names}"  # noqa: S608 - names from this file
        " FROM bond_instrument b JOIN issuer_company c ON c.id = b.issuer_company_id WHERE b.isin = ?",
        (isin,),
    ).fetchone()
    if row is None:
        return None
    bond, company, sources, unrated, endless, fetched_at, days, *values = tuple(row)
    facts = dict(zip(OF_BOND, values, strict=True))
    facts |= {name: as_percent(facts[name]) for name in ("coupon_percent", "cover_percent")}
    facts |= {name: as_yes_or_no(facts[name]) for name in ("secured", "can_end_early", "deep_discount")}
    facts["call_days"] = as_days(facts["call_days"])
    facts |= {name: as_day(facts[name]) for name in ("start_on", "maturity_on")}
    return Stored(
        SourceFacts("stored", isin, company, no_end_date=bool(endless) or None, **facts),
        {NAMES.get(column, column): code for column, code in json.loads(sources or "{}").items()},
        bool(unrated),
        fetched_at is not None,
        read_ratings(conn, bond),
        {NAMES.get(column, column): dt.date.fromisoformat(on) for column, on in json.loads(days or "{}").items()},
    )


def read_ratings(conn: sqlite3.Connection, bond: str) -> tuple[Sentence, ...]:
    """Every sentence in the order in which it was written; the ids of one moment have no order.

    An old app's text without a grade is read here, never by the upgrade; a website's was read when it came."""
    names = ", ".join(f"r.{column}" for column in OF_RATING.values())
    found = conn.execute(
        f"SELECT r.id, s.source_code, r.statement_kind, r.first_seen_at, r.last_seen_at, {names}"  # noqa: S608 - names from this file
        " FROM instrument_rating r LEFT JOIN data_source s ON s.id = r.data_source_id"
        " WHERE r.bond_instrument_id = ? ORDER BY r.rowid",
        (bond,),
    )
    rows = []
    for row, source, kind, first, last, *values in found:
        said: dict[str, Any] = dict(zip(OF_RATING, values, strict=True))
        said["rated_on"] = as_day(said["rated_on"])
        if source is None:
            said["grade"] = said["grade"] or grade(said["text"])
        rows.append(Sentence(source, kind, Rating(**said), first, last, row))
    return tuple(rows)


def source_ids(conn: sqlite3.Connection) -> dict[str, str]:
    return {code: row for code, row in conn.execute("SELECT source_code, id FROM data_source")}


def update_bond(conn: sqlite3.Connection, bond: str, joined: Joined, now_ms: int) -> None:
    values = {COLUMNS[name]: as_column(getattr(joined.facts, name)) for name in OF_BOND}
    sources = {COLUMNS[name]: code for name, code in joined.sources.items() if code}
    values |= {
        "has_no_end_date": int(bool(joined.facts.no_end_date)),
        "is_unrated": int(joined.unrated),
        "field_sources": json.dumps(sources),
        "field_days": json.dumps({COLUMNS[name]: on.isoformat() for name, on in joined.said_on.items()}),
        "last_fetched_at": now_ms,
    }
    changes = ", ".join(f"{column} = ?" for column in values)
    conn.execute(f"UPDATE bond_instrument SET {changes} WHERE id = ?", (*values.values(), bond))  # noqa: S608 - names from this file


def store_ratings(conn: sqlite3.Connection, bond: str, heard: Heard) -> None:
    """Writes the new sentences and the new last time of those that were said again (FEAT-237 §11)."""
    ids = source_ids(conn)
    for one in heard.again:
        conn.execute("UPDATE instrument_rating SET last_seen_at = ? WHERE id = ?", (one.last_seen, one.row))
    for one in heard.new:
        row = {
            "id": new_id(one.first_seen),
            "bond_instrument_id": bond,
            "data_source_id": ids[one.source or ""],
            "statement_kind": one.kind,
            **{column: as_column(getattr(one.rating, name)) for name, column in OF_RATING.items()},
            "first_seen_at": one.first_seen,
            "last_seen_at": one.last_seen,
        }
        insert(conn, "instrument_rating", row)


def add_run(conn: sqlite3.Connection, run: Run) -> str:
    started = run.started_at
    while conn.execute("SELECT 1 FROM fetch_run WHERE started_at = ?", (started,)).fetchone():
        started += 1
    row = new_id(started)
    insert(
        conn,
        "fetch_run",
        {
            "id": row,
            "started_at": started,
            "trigger_code": run.trigger,
            "finished_at": max(started, run.finished_at),
            "run_outcome": run.outcome,
            "sources_ok": run.ok,
            "sources_failed": run.failed,
            "error_code": run.error_code,
            "error_detail": run.error_detail,
        },
    )
    return row


def add_snapshots(conn: sqlite3.Connection, run: str, bond: str, snapshots: Iterable[Snapshot], now_ms: int) -> None:
    ids = source_ids(conn)
    for one in snapshots:
        facts = one.facts or SourceFacts(one.source)
        first = next((one for one in facts.ratings if one.grade), None)
        insert(
            conn,
            "source_snapshot",
            {
                "fetch_run_id": run,
                "bond_instrument_id": bond,
                "data_source_id": ids[one.source],
                "fetch_outcome": one.outcome,
                "fetched_at": now_ms,
                **{COLUMNS[name]: as_column(getattr(facts, name)) for name in FACTS},
                "credit_rating": first.grade if first else None,
                "rating_agency": first.agency if first else None,
                "all_ratings": all_ratings(facts) if one.facts else None,
                "has_no_end_date": as_column(facts.no_end_date),
                "error_message": one.error,
            },
        )


def all_ratings(facts: SourceFacts) -> str:
    def rows(found: Iterable[Rating], state: str) -> list[dict[str, object]]:
        return [
            {"agency": one.agency, "grade": one.grade, "ratedOn": as_column(one.rated_on), "state": state}
            for one in found
        ]

    lists = rows(facts.ratings, "valid"), rows(facts.earlier_ratings, "earlier"), rows(facts.ended_ratings, "ended")
    return json.dumps([row for found in lists for row in found])


def add_changes(conn: sqlite3.Connection, bond: str, facts: Iterable[FactChange], now_ms: int) -> int:
    """Writes the history of the facts and answers how many rows are new."""
    ids, written = source_ids(conn), 0
    for one in facts:
        row: dict[str, object] = {
            "id": new_id(now_ms),
            "bond_instrument_id": bond,
            "data_source_id": ids[one.source],
            "changed_field": COLUMNS.get(one.fact, one.fact),
            "old_value": as_text(one.old),
            "new_value": as_text(one.new),
            "changed_at": now_ms,
        }
        written += insert(conn, "instrument_change", row)
    return written


def moments(conn: sqlite3.Connection, isin: str) -> tuple[str | None, int, int, int]:
    """The bond, its first Save, the last look at its Details and its last Fetch or Sync; 0 when there was none."""
    row = conn.execute(
        "SELECT b.id, coalesce((SELECT min(p.saved_at) FROM bond_position p WHERE p.bond_instrument_id = b.id), 0),"
        " coalesce(b.changes_seen_at, 0), coalesce(b.last_fetched_at, 0) FROM bond_instrument b WHERE b.isin = ?",
        (isin,),
    ).fetchone()
    return tuple(row) if row else (None, 0, 0, 0)


def changes_after(conn: sqlite3.Connection, bond: str, at_ms: int) -> list[tuple[str, str | None, str | None, int]]:
    """The history of a bond after a moment, the oldest first."""
    rows = conn.execute(
        "SELECT changed_field, old_value, new_value, changed_at FROM instrument_change"
        " WHERE bond_instrument_id = ? AND changed_at > ? ORDER BY changed_at, id",
        (bond, at_ms),
    )
    return [tuple(row) for row in rows]


def keep_seen(conn: sqlite3.Connection, isin: str, now_ms: int) -> None:
    conn.execute("UPDATE bond_instrument SET changes_seen_at = ? WHERE isin = ?", (now_ms, isin))


def is_in_use(conn: sqlite3.Connection, bond: str) -> bool:
    asked = "SELECT 1 FROM v_bond_position WHERE bond_instrument_id = ? AND is_active"
    return conn.execute(asked, (bond,)).fetchone() is not None


def is_watched(conn: sqlite3.Connection, isin: str) -> bool:
    return isin in watched_isins(conn)


def fetched_at(conn: sqlite3.Connection, isin: str) -> int | None:
    asked = "SELECT last_fetched_at FROM bond_instrument WHERE isin = ?"
    return next((row[0] for row in conn.execute(asked, (isin,))), None)


def names_left_out(conn: sqlite3.Connection, company: str) -> list[str]:
    """The names that websites gave a company without a stored name, left out because of rule B1; the newest first."""
    asked = (
        "SELECT h.new_value FROM instrument_change h JOIN bond_instrument b ON b.id = h.bond_instrument_id"
        " JOIN issuer_company c ON c.id = b.issuer_company_id"
        " WHERE c.id = ? AND c.company_name IS NULL AND h.changed_field = 'company_name' ORDER BY h.changed_at DESC, h.id"
    )
    return [row[0] for row in conn.execute(asked, (company,))]


def first_saved_at(conn: sqlite3.Connection, bond: str) -> int | None:
    asked = "SELECT min(saved_at) FROM bond_position WHERE bond_instrument_id = ?"
    return next((row[0] for row in conn.execute(asked, (bond,))), None)


def open_lowerings(conn: sqlite3.Connection, bond: str) -> list[Lowered]:
    """The alerts of lowerings that no later rating ended, the dismissed ones too."""
    rows = conn.execute(
        "SELECT id, rating_agency, agency_name, new_grade, changed_on FROM alert"
        " WHERE bond_instrument_id = ? AND direction = 'downgrade' AND new_grade IS NOT NULL AND ended_at IS NULL"
        " ORDER BY raised_at, id",
        (bond,),
    )
    return [Lowered(row, agency, name, to, as_day(on)) for row, agency, name, to, on in rows]


def add_lowering(conn: sqlite3.Connection, bond: str, one: Signal, now_ms: int) -> None:
    row = {
        "id": new_id(now_ms),
        "bond_instrument_id": bond,
        "alert_type": "ratingChange",
        "severity": "Danger",
        "direction": "downgrade",
        "message": "An agency lowered the rating.",
        "raised_at": now_ms,
        "rating_agency": one.agency,
        "agency_name": one.name,
        "old_grade": one.before,
        "new_grade": one.to,
        "changed_on": as_column(one.on),
    }
    insert(conn, "alert", row)


def change_lowering(conn: sqlite3.Connection, row: str, column: str, value: int | dt.date) -> None:
    conn.execute(f"UPDATE alert SET {column} = ? WHERE id = ?", (as_column(value), row))  # noqa: S608 - a name from lowerings


def last_sync(conn: sqlite3.Connection) -> tuple[int | None, int]:
    """The end of the last bond a Sync got an answer for, and the number of Sync rows that failed after it."""
    row = conn.execute(
        "WITH s AS (SELECT * FROM fetch_run WHERE trigger_code = 'refreshIcon'),"
        " good AS (SELECT max(finished_at) AS at FROM s WHERE run_outcome <> 'failed')"
        " SELECT at, (SELECT count(*) FROM s WHERE run_outcome = 'failed' AND started_at > coalesce(at, 0)) FROM good"
    ).fetchone()
    return row[0], row[1]


def watched_isins(conn: sqlite3.Connection) -> list[str]:
    """The bond asked longest ago first, so a Sync that was cut off goes on with the others."""
    rows = conn.execute(
        "SELECT DISTINCT b.isin, b.last_fetched_at FROM bond_instrument b JOIN v_bond_position v ON v.bond_instrument_id = b.id"
        " WHERE v.watch_state = 'watching' AND v.is_active ORDER BY coalesce(b.last_fetched_at, 0), b.isin"
    )
    return [row[0] for row in rows]


TABLES_OF_A_BOND = ("alert", "source_snapshot", "instrument_change", "instrument_rating")


def unused_bonds(conn: sqlite3.Connection, before_ms: int, keep: str | None = None) -> list[str]:
    """The bonds only looked up, with a last Fetch before that time; never the one with the ISIN `keep`."""
    rows = conn.execute(
        "SELECT b.id FROM bond_instrument b"
        " WHERE coalesce(b.last_fetched_at, b.created_at) < ? AND b.isin IS NOT ?"
        " AND NOT EXISTS (SELECT 1 FROM bond_position p WHERE p.bond_instrument_id = b.id)",
        (before_ms, keep),
    )
    return [row[0] for row in rows]


def drop_bond(conn: sqlite3.Connection, bond: str) -> bool:
    """All of a bond that nobody holds or watches, and its company with its last bond (Only What the Owner Keeps).

    A bond in use stays as it is. A fault goes up: the caller undoes its own work."""
    found = conn.execute(
        "SELECT b.isin, b.issuer_company_id FROM bond_instrument b"
        " WHERE b.id = ? AND NOT EXISTS (SELECT 1 FROM bond_position p WHERE p.bond_instrument_id = b.id)",
        (bond,),
    ).fetchone()
    if found is None:
        return False
    isin, company = found
    for table in TABLES_OF_A_BOND:
        conn.execute(f"DELETE FROM {table} WHERE bond_instrument_id = ?", (bond,))  # noqa: S608 - fixed names
    begins = f"{isin}{CAME_IN}"
    conn.execute(
        "DELETE FROM alert WHERE bond_instrument_id IS NULL AND title = ? AND substr(message, 1, ?) = ?",
        (COMPLETE, len(begins), begins),
    )
    conn.execute("DELETE FROM bond_instrument WHERE id = ?", (bond,))
    conn.execute(
        "DELETE FROM issuer_company WHERE id = ?1"
        " AND NOT EXISTS (SELECT 1 FROM bond_instrument WHERE issuer_company_id = ?1)",
        (company,),
    )
    return True


def clear_snapshots(conn: sqlite3.Connection, before_ms: int) -> int:
    return conn.execute("DELETE FROM source_snapshot WHERE fetched_at < ?", (before_ms,)).rowcount
