"""The engine of the attack scan (config/scripts/attack_scan.sh) is fit for a scan; the scan itself runs by command."""

import json
import re

from attack_engine import Ready, contract, reached
from request_double import Client
from sources import ROOT


def ask_all(engine, app):
    """Each operation once, with the values that the scan starts from."""
    client = Client(app)
    for path, item in contract(engine)["paths"].items():
        for verb, op in item.items():
            values = {place: {} for place in ("path", "query", "header")}
            for one in op["parameters"]:
                values[one["in"]][one["name"]] = one["example"]
            body = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("example")
            client.open(
                path.format(**values["path"]),
                method=verb.upper(),
                query_string=values["query"],
                headers=engine.nonce | values["header"],
                json=body,
            )


def test_FEAT242_XC26_TC111_the_scan_reaches_every_operation(engine, tmp_path):
    (tmp_path / "contract.json").write_text(json.dumps(contract(engine)), encoding="utf-8")
    ask_all(engine, Ready(engine, tmp_path))
    assert reached(tmp_path) == 0


def test_FEAT242_XC26_TC111_only_empty_answers_stand_at_the_addresses_left_out(engine):
    """ZAP leaves two rules out by address (attack_scan.sh); an answer with a body may not stand there."""
    script = (ROOT / "config/scripts/attack_scan.sh").read_text(encoding="utf-8")
    left_out = re.compile(re.search(r"^EMPTY='https://127\.0\.0\.1:5000(.+)'$", script, re.MULTILINE)[1])
    empty, others = set(), set()
    for path, item in contract(engine)["paths"].items():
        for op in item.values():
            values = {one["name"]: one["example"] for one in op["parameters"] if one["in"] == "path"}
            (empty if left_out.fullmatch(path.format(**values)) else others).add(op["operationId"])
    assert empty == {"deleteWatchBond", "markChangesSeen", "setWatchSort", "dismissAlert"}
    assert "updateBond" in others and len(others) == 11


def test_FEAT242_XC26_TC111_an_operation_that_was_not_reached_fails_the_scan(engine, tmp_path):
    (tmp_path / "contract.json").write_text(json.dumps(contract(engine)), encoding="utf-8")
    Client(Ready(engine, tmp_path)).get("/health", headers=engine.nonce)
    assert reached(tmp_path) == 1


def test_FEAT242_XC26_TC112_a_quote_breaks_only_the_engine_with_the_planted_fault(engine, tmp_path):
    query = {"view": "watching", "q": "'"}
    good, bad = (
        Client(Ready(engine, tmp_path, fault)).get("/bonds", headers=engine.nonce, query_string=query)
        for fault in (False, True)
    )
    assert (good.status_code, bad.status_code) == (200, 500)
    assert "OperationalError" in bad.text and "OperationalError" not in good.text
