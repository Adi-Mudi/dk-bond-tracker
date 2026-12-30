#!/usr/bin/env python3
"""Design proof for design/db/operations/legacy-import.json: the old app's tables (legacy/src/db.py, read only)
are filled with test rows and imported into the real new schema (db/on-device through tools/db-changelog/migrate.py),
with a stop at every step. Design evidence only, not the app's code. Run: python3 -B design/db/verification/legacy_import_proof.py"""
import datetime as dt, json, os, re, secrets, sqlite3, sys, tempfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "tools/db-changelog"), str(ROOT / "legacy")]
import migrate                                   # new schema
from src.db import init_db                       # old schema, reference only

TODAY = dt.date(2026, 12, 20)
NOW = 1_797_700_000_000
TOKENS = ("gmail_access_token", "gmail_refresh_token", "gmail_token_expiry", "gmail_user", "gmail_client_id", "gmail_client_secret")  # every key the old app writes
A32 = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
new_id = lambda: "01" + "".join(secrets.choice(A32) for _ in range(24))
D = lambda v: Decimal(str(v))
paise = lambda v: int((D(v) * 100).quantize(Decimal(1), ROUND_HALF_UP))
percent = lambda v: None if v is None else int((D(v) * 10000).quantize(Decimal(1), ROUND_HALF_UP))


class Stop(Exception):
    """a simulated kill of the app"""


def isin_ok(s):
    if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", s or ""): return False
    digits = "".join(str(int(c, 36)) for c in s)
    return sum(sum(divmod(int(c) * (2 if i % 2 else 1), 10)) for i, c in enumerate(reversed(digits))) % 10 == 0


def day(v):
    try: return dt.date.fromisoformat(str(v)[:10]).isoformat() if v else None
    except ValueError: return None


def instant(v):
    try: return int(dt.datetime.fromisoformat(v).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    except (TypeError, ValueError): return NOW


def whole(v): return int(v) if v is not None and D(v) == int(v) and v >= 1 else None


def unreadable(b):
    """a value that is there but cannot be read is not 'missing' (§4): the bond stays in legacy-bonds.db"""
    for k in ("purchase_date", "start_date", "end_date", "maturity_date"):
        if str(b[k] or "").strip() and not day(b[k]): return f"the {k.replace('_', ' ')} \"{b[k]}\" is not a date"
    for k in ("amount", "qty", "watch_investment"):
        v = b[k]
        if v is not None and str(v).strip():
            name = "quantity" if k == "qty" else k.replace("_", " ")
            try: n = D(v)
            except ArithmeticError: return f"the {name} \"{v}\" is not a number"
            if n < 0: return f"the {name} \"{v}\" is below 0"
    return None


def given(v): return v is not None and str(v).strip() != ""   # 0 is a value, not a missing one


def month_no(m): return int(m[:4]) * 12 + int(m[5:7])


def import_rows(old, new):
    """returns the rows that stay only in legacy-bonds.db, each with its reason"""
    left, goals = [], {}
    if not new.execute("SELECT count(*) FROM app_settings").fetchone()[0]:
        new.execute("INSERT INTO app_settings (id, install_key) VALUES (?, ?)", (new_id(), new_id()))
    for g in old.execute("SELECT * FROM financial_goals ORDER BY id"):
        a, b = day(g["start_date"]), day(g["target_end_date"])
        if not ((g["name"] or "").strip() and g["monthly_amount"] is not None and a and b and b > a):
            left.append(("goal", g["name"] or g["id"], "the monthly amount is missing" if g["monthly_amount"] is None else "the dates are missing")); continue
        i = new_id()
        try:
            new.execute("INSERT INTO goal (id, goal_name, monthly_amount_minor, start_on, end_on, note, goal_status) VALUES (?,?,?,?,?,?,?)",
                        (i, g["name"].strip(), paise(g["monthly_amount"]), a, b, g["note"], "archived" if g["status"] == "archived" else "active"))
            goals[g["id"]] = i
        except sqlite3.IntegrityError as e: left.append(("goal", g["name"] or g["id"], f"the new app's rule {str(e).split(': ', 1)[-1].split()[0]} refuses it"))
    facts = {r["isin"]: r for r in old.execute("SELECT * FROM bond_master")}
    pays = {}
    for p in old.execute("SELECT * FROM payment_ledger ORDER BY bond_id, month"): pays.setdefault(p["bond_id"], []).append(p)
    is_paid = lambda p: bool(p["paid"]) and (p["amount"] or 0) > 0

    def finished(b):           # the old app's own rule "Matured" (legacy/src/engine.py derive_health), end date part
        e = day(b["end_date"]) or day(b["maturity_date"])
        return bool(e) and e <= TODAY.isoformat()

    rows = list(old.execute("SELECT * FROM bonds"))
    rows.sort(key=lambda b: (b["watch_state"] != "holding", not finished(b), day(b["purchase_date"]) or "9999", b["id"]))
    for b in rows:
        mine = [p for p in pays.get(b["id"], []) if is_paid(p)]
        new.execute("SAVEPOINT one")
        try:
            isin = (b["isin"] or "").strip().upper()
            if not isin_ok(isin): raise ValueError("the ISIN is not valid")
            bad = unreadable(b)
            if bad: raise ValueError(bad)
            f = facts.get(isin); pick = lambda fk, bk: (f[fk] if f is not None and f[fk] not in (None, "") else b[bk] if bk else None)
            c = new.execute("SELECT id FROM issuer_company WHERE issuer_code = ?", (isin[3:7],)).fetchone()
            cid = c[0] if c else new_id()
            if not c: new.execute("INSERT INTO issuer_company (id, issuer_code, company_name) VALUES (?,?,?)", (cid, isin[3:7], pick("company", "company")))
            x = new.execute("SELECT id FROM bond_instrument WHERE isin = ?", (isin,)).fetchone()
            iid = x[0] if x else new_id()
            if not x:
                sec = pick("secured", "secured")
                agency = str(pick("rating_agency", "rating_agency") or "").strip().lower()
                agency = {"crisil": "crisil", "icra": "icra", "care": "care", "acuite": "acuite", "india ratings": "indiaRatings", "ind-ra": "indiaRatings"}.get(agency, "other" if agency else None)
                fv = pick("face_value", "face_value")
                new.execute("INSERT INTO bond_instrument (id, isin, issuer_company_id, bond_name, issuer_type, is_secured, face_value_minor, coupon_percent, payout_cycle,"
                            " credit_rating, rating_agency, maturity_on, listing_status, field_sources, last_fetched_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (iid, isin, cid, b["name"], pick("issuer_type", "issuer_type"), sec, None if fv is None else paise(fv), percent(pick("coupon", "coupon_pct")),
                             pick("payout_cycle", "payout_cycle"), pick("rating", "rating"), agency, day(pick("maturity", "maturity_date")), pick("listing_status", "listing_status"),
                             json.dumps({"all": "oldApp"}), NOW))
            qty, amount, bought = whole(b["qty"]), b["amount"], day(b["purchase_date"])
            hold = b["watch_state"] == "holding"
            full = hold and qty and given(amount) and bought
            plan = b["watch_investment"] if given(b["watch_investment"]) else amount if given(amount) else None
            s = new.execute("SELECT company_limit_minor + company_limit_buffer_minor FROM app_settings").fetchone()[0]
            over = paise(amount) if full and paise(amount) > s else None
            pid = new_id()
            new.execute("INSERT INTO bond_position (id, bond_instrument_id, goal_id, broker_name, planned_amount_minor, offered_yield_percent, source_note, limit_override_minor,"
                        " limit_override_acknowledged_at, saved_at, planned_quantity) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (pid, iid, goals.get(b["goal_id"]), b["broker"], None if plan is None else paise(plan), percent(b["expected_yield_pct"]), b["source_note"], over,
                         NOW if over else None, instant(b["created_at"]), qty))
            new.execute("INSERT INTO watchlist_entry (bond_position_id) VALUES (?)", (pid,))
            if full:
                new.execute("INSERT INTO holding (bond_position_id, purchase_on, quantity, invested_minor, credit_day, broker_ref) VALUES (?,?,?,?,?,?)",
                            (pid, bought, qty, paise(amount), b["credit_day"], b["broker_ref"]))
                step = {"quarterly": 3, "annual": 12}.get(pick("payout_cycle", "payout_cycle"), 1)
                start = month_no(day(b["start_date"]) or mine[0]["month"]) if (day(b["start_date"]) or mine) else 0
                for n, p in enumerate(mine):
                    net = paise(p["amount"]); tds = int((D(net) / 9).quantize(Decimal(1), ROUND_HALF_UP)) if p["tds_applied"] else 0
                    last = finished(b) and n == len(mine) - 1
                    new.execute("INSERT INTO monthly_payment (id, holding_id, payout_month, cycle_number, payment_type, principal_minor, tds_minor, received_minor, remarks_chip, note, recorded_at)"
                                " VALUES (?,?,?,?,?,0,?,?,'other',?,?)",
                                (new_id(), pid, p["month"], max(1, (month_no(p["month"]) - start) // step + 1),
                                 "maturityRedemption" if last else "interestAfterTds" if tds else "grossInterest", tds, net,
                                 "From the old app; the principal was not recorded there" if last else "From the old app", NOW))
            elif mine: left += [("payment", p["id"], "filled in after the Move") for p in mine]
            if hold and not full:
                what = ("the purchase date was missing" if not bought else "the amount was missing" if not given(amount)
                        else "the quantity was missing" if not given(b["qty"]) else "the quantity was 0" if D(b["qty"]) == 0
                        else "the quantity was not a whole number")
                n = len(mine)
                left.append(("incomplete", isin, f"{isin} came in as a Watchlist entry: {what} in the old app. Move it to the Portfolio; "
                                                 f"its {n} recorded payment{'' if n == 1 else 's'} come{'s' if n == 1 else ''} with it."))
            new.execute("RELEASE one")
        except (ValueError, sqlite3.IntegrityError) as e:
            new.execute("ROLLBACK TO one"); new.execute("RELEASE one")
            text = str(e)
            why = (text if isinstance(e, ValueError) else "its company already has a bought bond that is not finished" if text.startswith("B1")
                   else f"the new app's rule {text.split(': ', 1)[-1].split()[0]} refuses it")
            left.append(("bond", (b["isin"] or "").strip() or b["id"], why)); left += [("payment", p["id"], "its bond was not imported") for p in mine]
    return left


def is_old(path):
    if not path.exists(): return False
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try: return c.execute("PRAGMA application_id").fetchone()[0] == 0 and c.execute("SELECT count(*) FROM sqlite_master WHERE name IN ('bonds','payment_ledger')").fetchone()[0] == 2
    finally: c.close()


class CheckFailed(Exception):
    """the count check of §2 step 4 failed: rolled back, bonds.new.db removed, the old file untouched"""


def start(folder, stop_at=None, lose_one=False):
    """the start sequence of §2; stop_at = simulated kill after that step; lose_one = a defect that forgets a row that stays"""
    live, fresh, kept = folder / "bonds.db", folder / "bonds.new.db", folder / "legacy-bonds.db"
    step = lambda n: (_ for _ in ()).throw(Stop(n)) if stop_at == n else None
    left = None
    if is_old(live):
        for s in ("", "-wal", "-shm", "-journal"): Path(str(fresh) + s).unlink(missing_ok=True)
        old = sqlite3.connect(f"file:{live}?mode=ro", uri=True); old.row_factory = sqlite3.Row
        migrate.open_db(str(fresh)).close(); step("new file made")
        new = sqlite3.connect(fresh, isolation_level=None); new.execute("PRAGMA foreign_keys = ON"); new.execute("BEGIN IMMEDIATE")
        left = import_rows(old, new)
        if stop_at == "in the import": new.close(); old.close(); raise Stop(stop_at)
        if lose_one: left = [x for x in left if x[0] != "goal"]          # a defect: a row that stays is not on the list
        try: check(old, new, left)
        except AssertionError as e:
            new.execute("ROLLBACK"); new.close(); old.close()
            for s in ("", "-wal", "-shm", "-journal"): Path(str(fresh) + s).unlink(missing_ok=True)
            raise CheckFailed(str(e)) from e
        for k, i, why in left:
            if k != "payment":
                new.execute("INSERT INTO alert (id, alert_type, severity, title, message, raised_at) VALUES (?, 'fetchFailed', 'Reminder', ?, ?, ?)",
                            (new_id(), "Please complete this bond" if k == "incomplete" else "Not brought over from the old app",
                             why if k == "incomplete" else f"Old {k} {i}: {why}. Please add it by hand.", NOW))
        assert not new.execute("PRAGMA foreign_key_check").fetchall()
        new.execute("COMMIT"); new.execute("PRAGMA wal_checkpoint(TRUNCATE)"); new.close(); old.close()
        c = sqlite3.connect(live); c.execute("PRAGMA wal_checkpoint(TRUNCATE)"); c.close(); step("import done")   # only after the commit
        os.replace(live, kept); step("between the renames")
    if not live.exists() and kept.exists() and fresh.exists(): os.replace(fresh, live)
    step("renamed")
    if kept.exists():
        c = sqlite3.connect(kept, isolation_level=None)
        if c.execute(r"SELECT count(*) FROM alert_prefs WHERE key LIKE 'gmail\_%' ESCAPE '\'").fetchone()[0]:     # with or without a value
            c.execute("PRAGMA secure_delete = ON"); c.execute(r"DELETE FROM alert_prefs WHERE key LIKE 'gmail\_%' ESCAPE '\'"); c.execute("VACUUM"); c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        c.close(); step("keys removed")
    return left


def check(old, new, left):
    n = lambda q, c=old: c.execute(q).fetchone()[0]
    gone = lambda k: sum(1 for x in left if x[0] == k)
    assert n("SELECT count(*) FROM bonds") == n("SELECT count(*) FROM bond_position", new) + gone("bond"), "bond count"
    assert n("SELECT count(*) FROM payment_ledger WHERE paid = 1 AND amount > 0") == n("SELECT count(*) FROM monthly_payment WHERE recorded_at IS NOT NULL", new) + gone("payment"), "payment count"
    assert n("SELECT count(*) FROM financial_goals") == n("SELECT count(*) FROM goal", new) + gone("goal"), "goal count"
    ids = {x[1] for x in left if x[0] == "payment"}
    money = sum(paise(r[1]) for r in old.execute("SELECT id, amount FROM payment_ledger WHERE paid = 1 AND amount > 0") if r[0] not in ids)
    assert money == (n("SELECT sum(received_minor) FROM monthly_payment", new) or 0), "payment total"


def isin(body):
    return next(body + d for d in "0123456789" if isin_ok(body + d))


def old_data(folder):
    init_db(folder / "bonds.db"); c = sqlite3.connect(folder / "bonds.db")
    ins = lambda t, **k: c.execute(f"INSERT INTO {t} ({','.join(k)}) VALUES ({','.join('?' * len(k))})", list(k.values())).lastrowid
    g = ins("financial_goals", name="House", target_amount=500000, target_end_date="2030-01-01", monthly_amount=5000.5, start_date="2026-01-01", status="active")
    ins("financial_goals", name="No dates", target_amount=1000)
    ins("financial_goals", name="Old", target_amount=1, target_end_date="2026-06-01", monthly_amount=1, start_date="2026-01-01", status="archived")
    h = dict(watch_state="holding", broker="GoldenPi", credit_day=15, tenure_months=24, payout_cycle="monthly", coupon_pct=10.25, face_value=1000, rating="AA", rating_agency="ICRA")
    b = {}
    b["normal"] = ins("bonds", company="Alpha Ltd", isin=isin("INE111A0701"), amount=50000, qty=50, purchase_date="2026-01-10", start_date="2026-02-01", end_date="2028-02-01", goal_id=g, **h)
    b["over limit"] = ins("bonds", company="Beta Ltd", isin=isin("INE222B0701"), amount=250000.75, qty=2, purchase_date="2026-03-01", start_date="2026-04-01", end_date="2028-04-01", **h)
    b["no purchase date"] = ins("bonds", company="Gamma Ltd", isin=isin("INE333C0701"), amount=20000, start_date="2026-04-01", end_date="2028-04-01", **h)
    b["matured"] = ins("bonds", company="Delta Ltd", isin=isin("INE444D0701"), amount=30000, qty=3, purchase_date="2024-01-10", start_date="2024-02-01", end_date="2026-02-01", **h)
    b["after matured"] = ins("bonds", company="Delta Ltd", isin=isin("INE444D0702"), amount=40000, qty=4, purchase_date="2026-03-10", start_date="2026-04-01", end_date="2028-04-01", **h)
    b["second unfinished"] = ins("bonds", company="Alpha Ltd", isin=isin("INE111A0702"), amount=10000, qty=1, purchase_date="2026-05-10", start_date="2026-06-01", end_date="2028-06-01", **h)
    b["part of a unit"] = ins("bonds", company="Zeta Ltd", isin=isin("INE666F0701"), amount=10000, qty=2.5, purchase_date="2026-05-10", start_date="2026-06-01", end_date="2028-06-01", **h)
    b["bad ISIN"] = ins("bonds", company="Eta Ltd", isin="INE000", amount=10000, qty=1, purchase_date="2026-05-10", **h)
    b["amount 0"] = ins("bonds", company="Kappa Ltd", isin=isin("INE777K0701"), amount=0, qty=1, purchase_date="2026-05-10", **h)
    b["amount below 0"] = ins("bonds", company="Lambda Ltd", isin=isin("INE777L0701"), amount=-0.01, qty=1, purchase_date="2026-05-10", **h)
    b["unreadable date"] = ins("bonds", company="Iota Ltd", isin=isin("INE999J0701"), amount=10000, qty=1, purchase_date="31-02-2026", **h)
    ins("bonds", company="Theta Ltd", isin=isin("INE888H0701"), watch_state="watching", watch_investment=25000, qty=25, broker="Zerodha", expected_yield_pct=9.6)
    ins("bonds", company="Alpha Ltd", isin=isin("INE111A0703"), watch_state="watching", broker="Zerodha")
    for i, (k, m, a, t) in enumerate([("normal", "2026-02", 384.38, 1), ("normal", "2026-03", 427.09, 0), ("normal", "2026-04", 0.01, 1), ("over limit", "2026-04", 1921.88, 1), ("no purchase date", "2026-04", 150, 1),
                                      ("matured", "2025-12", 230.4, 1), ("matured", "2026-01", 30230.4, 1), ("after matured", "2026-04", 307.5, 1), ("second unfinished", "2026-06", 76.88, 1)]):
        ins("payment_ledger", bond_id=b[k], month=m, amount=a, paid=1, tds_applied=t)
    ins("payment_ledger", bond_id=b["normal"], month="2026-05", amount=99, paid=0, tds_applied=1)
    for k in TOKENS: ins("alert_prefs", key=k, value="" if k == "gmail_user" else "SECRET-" + k)   # one key without a value
    c.commit(); c.close(); return b


def main():
    for stop in (None, "new file made", "in the import", "import done", "between the renames", "renamed", "keys removed"):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t); ids = old_data(f); left = None
            if stop:
                try: start(f, stop); raise SystemExit("no stop at " + stop)
                except Stop: pass
            left = start(f); again = start(f)
            assert again is None, "a second start imported again"
            assert sorted(p.name for p in f.iterdir() if not p.name.endswith(("-wal", "-shm"))) == ["bonds.db", "legacy-bonds.db"], sorted(p.name for p in f.iterdir())
            assert b"SECRET-" not in (f / "legacy-bonds.db").read_bytes(), "a token is still in the old file"
            k = sqlite3.connect(f / "legacy-bonds.db"); assert not k.execute("SELECT count(*) FROM alert_prefs WHERE key LIKE 'gmail%'").fetchone()[0], "a gmail_ key stays"; k.close()
            c = sqlite3.connect(f / "bonds.db"); n = lambda q: c.execute(q).fetchone()[0]
            got = dict(positions=n("SELECT count(*) FROM bond_position"), holdings=n("SELECT count(*) FROM holding"), watching=n("SELECT count(*) FROM watchlist_entry WHERE moved_at IS NULL"),
                       payments=n("SELECT count(*) FROM monthly_payment"), finished=n("SELECT count(*) FROM v_bond_position WHERE has_final_exit"), goals=n("SELECT count(*) FROM goal"), net=n("SELECT sum(received_minor) FROM monthly_payment"))
            assert got == dict(positions=8, holdings=5, watching=3, payments=7, finished=1, goals=2, net=38438 + 42709 + 1 + 192188 + 23040 + 3023040 + 30750), got
            assert n("SELECT count(*) FROM bond_position WHERE saved_at <> " + str(NOW)) == 8, "saved_at"
            assert n("SELECT count(*) FROM alert WHERE title LIKE 'Not brought%'") == 6, "one alert per row that stays"
            assert not n("SELECT count(*) FROM alert WHERE message GLOB '*[0-9]: *' AND message LIKE 'Old bond 1%'"), "no row number in a message"
            assert n("SELECT count(*) FROM alert WHERE title LIKE 'Please complete%'") == 2, "one alert per bond with a missing detail"
            assert n("SELECT invested_minor FROM holding h JOIN bond_position p ON p.id = h.bond_position_id JOIN bond_instrument i ON i.id = p.bond_instrument_id WHERE i.isin = '" + isin("INE777K0701") + "'") == 0, "0 is a value"
            assert n("SELECT count(*) FROM alert WHERE message LIKE '%is below 0. Please add it by hand.'") == 1, "below 0 stays"
            assert n("SELECT coupon_percent FROM bond_instrument WHERE coupon_percent IS NOT NULL LIMIT 1") == 102500, "percent scale"
            assert n("PRAGMA integrity_check") == "ok"; c.close()
            print(f"stop: {stop or 'none':22} {got}")
            if stop is None:
                names = {v: k for k, v in ids.items()}
                for k, i, why in left: print("   named to the owner:" if k != "payment" else "   stays in the old file:", k, names.get(i, i) if k in ("bond", "incomplete") else i, "|", why)
    with tempfile.TemporaryDirectory() as t:            # §2 step 4: a failed count check changes no byte and leaves no bonds.new.db
        f = Path(t); old_data(f); before = (f / "bonds.db").read_bytes()
        try: start(f, lose_one=True); raise SystemExit("the lost payment was not found")
        except CheckFailed: pass
        assert (f / "bonds.db").read_bytes() == before and sorted(p.name for p in f.iterdir()) == ["bonds.db"], sorted(p.name for p in f.iterdir())
        print("count check failed: old file unchanged, no bonds.new.db")
    print("legacy import proof: OK")


if __name__ == "__main__":
    main()
