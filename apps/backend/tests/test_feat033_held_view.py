"""getBonds with both lists: a moved bond leaves one and stands in the other (FEAT-033 AC-7)."""

import threading

import pytest
from backend.src.features.portfolio.service import PortfolioService
from move_help import TWELVE, move, moving
from portfolio_engine import company_of, isin_of

VIEWS = ("watching", "holding")
SAME = ("watching", "danger", "maturing", "onGoing", "matured", "ratingLowered", "newDetails")
HELD = ("holding", "heldDanger", "heldOnGoing", "activeAccruing", "maturingRedeemed")


@pytest.fixture
def engine(tmp_path, monkeypatch):
    with moving(tmp_path, monkeypatch) as one:
        yield one


def view(engine, name, **query):
    answer = engine.bonds(view=name, **query)
    assert answer.status_code == 200, answer.json
    return answer.json


def counts(engine, *names):
    """Both lists tell the same numbers; only "all" is about the list itself."""
    one, other = (view(engine, name)["counts"] for name in VIEWS)
    assert {name: one[name] for name in (*SAME, *HELD)} == {name: other[name] for name in (*SAME, *HELD)}
    return tuple(one[name] for name in names), (one["all"], other["all"])


def test_FEAT033_TC64_both_lists_before_and_after_a_move(engine):
    assert counts(engine, "watching", *HELD) == ((6, 5, 2, 1, 3, 2), (6, 5))
    assert move(engine, "finance", payouts=TWELVE).status_code == 200
    assert counts(engine, "watching", *HELD) == ((4, 6, 2, 2, 4, 2), (4, 6))
    left, held = ([one["isin"] for one in view(engine, name)["items"]] for name in VIEWS)
    assert (isin_of("finance") in left, held.count(isin_of("finance"))) == (False, 1)


def test_FEAT033_TC64_the_held_list_takes_search_filter_and_pages(engine):
    assert [one["company"] for one in view(engine, "holding", q="cement")["items"]] == [company_of("cement")]
    assert view(engine, "holding", group="maturingRedeemed")["counts"]["all"] == 2
    first = view(engine, "holding", limit=3)
    rest = view(engine, "holding", limit=3, cursor=first["nextCursor"])
    assert (len(first["items"]), len(rest["items"]), rest["nextCursor"]) == (3, 2, None)


def test_FEAT033_TC64_the_order_of_the_watchlist_stays_as_chosen(engine):
    engine.ask("setWatchSort", "POST", "/watch/sort", {"sort": "company"})
    assert [view(engine, name)["sort"] for name in VIEWS] == ["company", "company"]


def test_FEAT033_TC65_the_bond_stands_in_one_of_the_lists_while_it_moves(engine, monkeypatch):
    real, begun, read = PortfolioService.add_bought, threading.Event(), threading.Event()

    def slow(*args):
        real(*args)
        begun.set()
        read.wait(20)  # the holding is written, but not stored yet

    monkeypatch.setattr(PortfolioService, "add_bought", slow)
    answers = []
    tap = threading.Thread(target=lambda: answers.append(move(engine, "finance", payouts=TWELVE).status_code))
    row, seen = engine.bond["finance"], []
    for number in range(50):
        if number == 10:
            tap.start()
            assert begun.wait(20)
        if number == 30:
            read.set()
        if number == 40:
            tap.join(20)
        pages = [view(engine, name) for name in VIEWS]
        for page, name in zip(pages, VIEWS, strict=True):
            numbers = (page["counts"]["watching"], page["counts"]["holding"])
            assert numbers in ((6, 5), (4, 6))
            assert len(page["items"]) == numbers[VIEWS.index(name)]
            assert (row in [one["id"] for one in page["items"]]) == ((numbers == (6, 5)) == (name == "watching"))
        found = [row in [one["id"] for one in page["items"]] for page in pages]
        assert any(found)
        seen.append(found)
    assert answers == [200]
    assert (seen[:30], seen[40:]) == ([[True, False]] * 30, [[False, True]] * 10)


def test_FEAT033_TC66_a_wrong_view_and_the_cursor_of_the_other_list(engine):
    def field(**query):
        answer = engine.ask("getBonds", "GET", "/bonds", query=query)
        assert answer.status_code == 400
        return [one["field"] for one in answer.json["errors"]], answer.json["errors"][0]["message"]

    assert "view" in field(view="soon")[0][0]
    assert field() == (["query:view"], "is watching or holding")
    cursors = {name: view(engine, name, limit=1)["nextCursor"] for name in VIEWS}
    assert None not in cursors.values()
    assert "cursor" in field(view="holding", cursor=cursors["watching"])[0][0]
    assert "cursor" in field(view="watching", cursor=cursors["holding"])[0][0]
