"""The checker of the answers compares a right line of a list once and still names every wrong one, like the library."""

import json

import pytest
from contract_help import checker, page
from jsonschema import Draft202012Validator

BOND = {
    "type": "object",
    "properties": {"name": {"type": "string"}, "units": {"type": "integer"}},
    "required": ["name", "units"],
    "additionalProperties": False,
}
RIGHT, WRONG = {"name": "Example", "units": 1}, {"name": "Example", "units": "one"}


def invented(folder, schema):
    """The checker as the tests of the engine use it, and the plain library beside it."""
    file = folder / "invented.json"
    file.write_text(json.dumps(schema), encoding="utf-8")
    return checker(file), Draft202012Validator(page(file))


def mistakes(one, answer):
    return [(list(wrong.absolute_path), wrong.message) for wrong in one.iter_errors(answer)]


def found(both, answer):
    """The places of the mistakes; the words are those of the library."""
    ours, plain = (mistakes(one, answer) for one in both)
    assert ours == plain
    return [place for place, _ in ours]


@pytest.fixture
def bonds(tmp_path):
    return invented(tmp_path, {"type": "array", "items": BOND})


def test_FEAT242_XC25_TC110_a_wrong_line_behind_a_right_one_is_named_with_its_place(bonds):
    assert found(bonds, [RIGHT, RIGHT, WRONG, RIGHT]) == [[2, "units"]]


def test_FEAT242_XC25_TC110_the_same_wrong_line_is_named_each_time(bonds):
    assert found(bonds, [WRONG, WRONG]) == [[0, "units"], [1, "units"]]
    assert found(bonds, [RIGHT, WRONG]) == [[1, "units"]]


def test_FEAT242_XC25_TC110_a_right_line_of_one_list_can_be_wrong_in_another(tmp_path):
    sold = BOND | {"properties": BOND["properties"] | {"units": {"const": 0}}}
    lists = {"held": {"type": "array", "items": BOND}, "sold": {"type": "array", "items": sold}}
    both = invented(tmp_path, {"type": "object", "properties": lists})
    for _ in range(2):
        assert found(both, {"held": [RIGHT], "sold": [RIGHT]}) == [["sold", 0, "units"]]


@pytest.mark.parametrize("other", [True, "1", 1.5, None, [1]])
def test_FEAT242_XC25_TC110_a_line_that_only_looks_the_same_is_another_line(tmp_path, other):
    both = invented(tmp_path, {"type": "array", "items": {"type": "integer"}})
    assert found(both, [1, other, 1]) == [[1]]
    assert found(both, [other]) == [[0]]


@pytest.mark.parametrize("rest", [{"type": "integer"}, False])
def test_FEAT242_XC25_TC110_a_list_with_a_fixed_start_is_checked_as_before(tmp_path, rest):
    both = invented(tmp_path, {"type": "array", "prefixItems": [{"type": "string"}], "items": rest})
    assert found(both, ["Example"]) == []
    for _ in range(2):
        assert found(both, [1, 1, "1"]) == ([[0], [2]] if rest else [[0], []])


def test_FEAT242_XC25_TC110_the_order_of_the_words_in_a_line_changes_nothing(bonds):
    turned, wrong = dict(reversed(RIGHT.items())), dict(reversed(WRONG.items()))
    assert found(bonds, [RIGHT, turned]) == []
    assert found(bonds, [turned, wrong, WRONG]) == [[1, "units"], [2, "units"]]
