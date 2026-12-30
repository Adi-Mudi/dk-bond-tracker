"""One tap on Save is stored once, also when the engine stops before its answer arrives (FEAT-118, DBC-53)."""

import threading

import pytest
from backend.src.shared.db import Database, answers
from stored import whole_bond
from test_feat021_save import GOOD
from watchlist_help import running, tap

KEY = tap(7)
OTHER = "INE002A08534"


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with running(tmp_path, monkeypatch) as one:
        one.fetch(whole_bond("nsdl", GOOD))
        yield one


def kept(engine):
    return engine.rows("SELECT idempotency_key, answer_status FROM saved_answer ORDER BY rowid")


def test_FEAT118_AC3_TC8_after_a_new_start_a_repeat_gets_the_first_answer(engine):
    first = engine.save(key=KEY)
    engine.start()
    again = engine.save(key=KEY)
    assert (again.status_code, again.data) == (201, first.data)
    for name in ("ETag", "Location", "Content-Type"):
        assert again.headers[name] == first.headers[name]
    assert engine.rows("SELECT count(*) FROM bond_position") == [(1,)]


def test_FEAT118_AC3_TC9_an_answer_without_a_body_is_repeated_too(engine):
    first = engine.ask("setWatchSort", "POST", "/watch/sort", {"sort": "company"}, key=KEY)
    engine.start()
    again = engine.ask("setWatchSort", "POST", "/watch/sort", {"sort": "company"}, key=KEY)
    assert (first.status_code, again.status_code, again.data) == (204, 204, b"")
    assert "Content-Type" not in again.headers


def test_FEAT118_AC3_TC10_a_stop_before_the_answer_is_stored_leaves_nothing_of_the_save(engine, monkeypatch):
    before = engine.everything()
    with monkeypatch.context() as patch:
        patch.setattr(answers, "keep", lambda *_: 1 // 0)
        assert engine.save(key=KEY).status_code == 500
    assert (engine.everything(), kept(engine)) == (before, [])
    assert engine.save(key=KEY).status_code == 201


def test_FEAT118_AC3_TC11_a_refused_save_keeps_no_answer(engine):
    assert engine.save(OTHER, key=KEY, risk=None).status_code == 409
    assert kept(engine) == []


@pytest.mark.parametrize(("hours", "saved"), [(23, True), (25, False), (-25, False)])
def test_FEAT118_AC3_TC12_an_answer_is_kept_for_a_day(engine, monkeypatch, hours, saved):
    engine.save(key=KEY)
    now = answers.time_ms()
    monkeypatch.setattr(answers, "time_ms", lambda: now + hours * 60 * 60 * 1000)
    engine.ask("setWatchSort", "POST", "/watch/sort", {"sort": "company"}, key=tap(8))
    assert ((KEY, 201) in kept(engine)) is saved


def test_FEAT118_AC3_TC13_remove_takes_the_kept_answers_of_the_bond_away(engine):
    gone = engine.save(key=KEY).json["id"]
    stays = engine.saved(isin=OTHER, key=None)["id"]
    engine.remove(gone)
    [bodies] = [engine.rows("SELECT answer_body FROM saved_answer WHERE answer_body IS NOT NULL")]
    assert bodies and all(gone not in body for (body,) in bodies)
    assert any(stays in body for (body,) in bodies)


def test_FEAT118_AC3_TC14_a_save_and_its_answer_are_one_transaction(engine, monkeypatch):
    began, connect = [], Database.connect

    def counted(database, read_only=False):
        conn = connect(database, read_only)
        conn.set_trace_callback(lambda sql: began.append(sql) if sql.startswith(("BEGIN", "COMMIT")) else None)
        return conn

    monkeypatch.setattr(Database, "connect", counted)
    assert engine.save(key=KEY).status_code == 201
    assert began == ["BEGIN IMMEDIATE", "COMMIT"]


def test_FEAT118_AC3_TC15_other_threads_do_not_join_the_transaction(engine):
    database, seen = engine.phone.database, []
    with database.together() as conn:
        with database.write() as inside, database.read() as also:
            assert (inside, also) == (conn, conn)
        other = threading.Thread(target=lambda: seen.append(read_alone(database, conn)))
        other.start()
        other.join(20)
    assert seen == [True]
    assert read_alone(database, conn)


def read_alone(database, joined):
    with database.read() as own:
        return own is not joined


def test_FEAT118_XC2_TC16_a_repeat_without_the_nonce_gets_no_kept_answer(engine):
    engine.save(key=KEY)
    before = (engine.everything(), kept(engine))
    sent = {"isin": engine.rows("SELECT isin FROM bond_instrument")[0][0], "watchState": "watching"}
    answer = engine.app.test_client().post("/bonds", json=sent, headers={"Idempotency-Key": KEY})
    assert answer.status_code == 401
    assert (engine.everything(), kept(engine)) == before


def test_FEAT118_XC3_TC17_a_refused_key_tells_nothing_and_is_never_part_of_a_statement(engine):
    engine.save(key=KEY)
    before = (engine.everything(), kept(engine))
    wrong = "x' OR '1'='1"
    unknown = engine.save(key=wrong)
    other = engine.save(key=KEY, broker="Grip")
    assert (unknown.status_code, other.status_code) == (400, 422)
    for answer in (unknown, other):
        told = answer.get_data(as_text=True)
        assert all(word not in told for word in (wrong, KEY, "saved_answer", "SELECT", "Traceback"))
    assert (engine.everything(), kept(engine)) == before


def test_FEAT118_XC4_TC18_a_repeat_asks_no_website_and_keeps_no_secret(engine):
    engine.save(key=KEY)
    before = engine.everything()
    engine.websites(everyone=AssertionError("a website was asked"))
    assert engine.save(key=KEY).status_code == 201
    assert engine.everything() == before
    [secret] = engine.nonce.values()
    assert all(secret not in str(row) for row in engine.rows("SELECT * FROM saved_answer"))
