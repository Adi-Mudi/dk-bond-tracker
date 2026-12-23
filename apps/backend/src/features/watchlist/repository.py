import sqlite3


def saved_entry(conn: sqlite3.Connection, isin: str) -> tuple[bool, str | None]:
    row = conn.execute(
        "SELECT p.broker_name FROM bond_instrument b JOIN bond_position p ON p.bond_instrument_id = b.id"
        " WHERE b.isin = ? ORDER BY p.saved_at DESC LIMIT 1",
        (isin,),
    ).fetchone()
    return (False, None) if row is None else (True, row[0])
