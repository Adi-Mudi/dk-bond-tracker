"""The parts of the speed test (config/scripts/speed_test.sh) are right; the full data set runs by command."""

import pytest
import speed_engine


def test_FEAT242_XC27_TC113_the_data_set_has_its_numbers_and_no_damage(tmp_path, monkeypatch):
    for name, number in (("SAVED", 12), ("HELD", 3), ("CACHED", 20), ("ALERTS", 30)):
        monkeypatch.setattr(speed_engine, name, number)
    made = speed_engine.make(tmp_path)
    assert (made["bond_position"], made["holding"], made["monthly_payment"]) == (12, 3, 300)
    assert (made["bond_instrument"], made["alert"], made["market_trade"]) == (20, 30, 30_000)
    assert speed_engine.damage(tmp_path) == []


@pytest.mark.parametrize(
    ("name", "values", "over"),
    [
        ("getBonds", [200] * 95 + [500] * 5, []),
        ("getBonds", [200] * 94 + [201] * 6, ["getBonds"]),
        ("getBonds", [100] * 98 + [501] * 2, ["getBonds"]),
        ("createBond", [300] * 95 + [800] * 5, []),
        ("createBond", [300] * 94 + [301] * 6, ["createBond"]),
        ("createBond", [100] * 98 + [801] * 2, ["createBond"]),
    ],
)
def test_FEAT242_XC27_TC114_a_number_over_its_limit_is_named(name, values, over):
    assert speed_engine.judge("test", {name: values}) == over
