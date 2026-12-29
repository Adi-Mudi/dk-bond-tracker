"""The engine of the attack scan (config/scripts/attack_scan.sh) is fit for a scan; the scan itself runs by command."""

import json

from attack_engine import Ready, contract, reached
from werkzeug.test import Client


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
