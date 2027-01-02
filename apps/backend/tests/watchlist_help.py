"""The running engine with fake websites, asked like the app asks it: every answer is compared with the contract."""

import json
import uuid
from contextlib import contextmanager

import web_double
from backend.src.app import build
from backend.src.features.sync.gateways import Engines
from backend.src.shared import logging as log
from backend.src.shared.config import Settings
from contract_help import assert_answer
from stored import CHANGELOG, CODES, ISIN, OWNER, Phone

NAMES = {code: name for name, code in CODES.items()}
NO_OWN = {
    "company": None,
    "rating": None,
    "agency": None,
    "unrated": False,
    "couponPercent": None,
    "faceValue": None,
    "payoutCycle": None,
    "issuerType": None,
    "listingStatus": None,
    "maturityDate": None,
    "noEndDate": False,
    "creditDay": None,
    "secured": None,
}
TYPED = {
    "rating": {"rating": "AA", "agency": "care"},
    "couponPercent": {"couponPercent": 9.5},
    "faceValue": {"faceValue": {"amountMinor": 100_000, "currency": "INR"}},
    "payoutCycle": {"payoutCycle": "monthly"},
    "issuerType": {"issuerType": "ncd"},
    "listingStatus": {"listingStatus": "listed"},
    "maturityDate": {"maturityDate": "2032-01-19"},
    "creditDay": {"creditDay": 19},
    "secured": {"secured": False},
}
OF_A_BOND = (
    *OWNER,
    "issuer_company",
    "bond_instrument",
    "instrument_rating",
    "source_snapshot",
    "instrument_change",
    "alert",
    "change_log",
)


def isin_of(company, number=1):
    """A code that no exchange has given: company letters, then the number of the bond."""
    body = f"INE{company:0>4}07{number:02}"
    digits = "".join(str(int(sign, 36)) for sign in body)
    total = sum(sum(divmod(int(n) * (2 if place % 2 == 0 else 1), 10)) for place, n in enumerate(reversed(digits)))
    return f"{body}{-total % 10}"


def money(rupees):
    return {"amountMinor": rupees * 100, "currency": "INR"}


def tap(number):
    """The Idempotency-Key of one tap of the owner."""
    return str(uuid.UUID(int=number, version=4))


class Engine:
    starts = "7"  # how often Android has started this phone

    def __init__(self, folder, monkeypatch):
        self.phone = Phone(folder, monkeypatch)
        self.folder = folder
        self.answers = {}
        fakes = self.phone.service(self.answers)._engines
        monkeypatch.setattr("backend.src.features.sync.gateways.load_engines", lambda: Engines(fakes, {}))
        self.start()

    def start(self):
        log.start(self.folder, "INFO")
        self.app = build(
            Settings.from_env({"DKBT_DATA_DIR": str(self.folder), "DKBT_BOOT_COUNT": self.starts}),
            CHANGELOG,
            transport=web_double.MockTransport(lambda _: None),
        )
        self.nonce = {"X-DKBT-Nonce": (self.folder / "run/nonce").read_text()}

    def ask(self, operation, method, path, body=None, **more):
        key, headers, raw, query = (more.pop(name, None) for name in ("key", "headers", "raw", "query"))
        assert not more
        sent = {**self.nonce, **(headers or {})}
        if method in ("POST", "PATCH"):
            sent.setdefault("Idempotency-Key", key or str(uuid.uuid4()))
        data = raw if raw is not None else None if body is None else json.dumps(body)
        kind = "application/json" if data is not None else None
        answer = self.app.test_client().open(
            path, method=method, data=data, headers=sent, content_type=kind, query_string=query
        )
        assert_answer(operation, answer)
        return answer

    def websites(self, *facts, everyone=None):
        self.answers.clear()
        self.answers.update({NAMES[one.source]: one for one in facts})
        if everyone is not None:
            self.answers.update(dict.fromkeys(CODES, everyone))

    def fetch(self, *facts, isin=ISIN):
        if facts:
            self.websites(*facts)
        return self.ask("lookupIsin", "GET", "/watch/lookup", query={"isin": isin})

    def save(self, isin=ISIN, risk="high", key=None, **fields):
        body = {"isin": isin, "watchState": "watching", "expectedYieldPercent": 9.6, **fields}
        if risk:
            body["confirmedRisk"] = risk
        return self.ask("createBond", "POST", "/bonds", body, key=key)

    def saved(self, *facts, isin=ISIN, **fields):
        if facts:
            self.fetch(*facts, isin=isin)
        answer = self.save(isin, **fields)
        if answer.status_code == 409 and answer.json["refusal"]["missing"]:  # what no website knows is typed
            stored = self.fetch(isin=isin).json.get("ownValues") if not facts and "ownValues" not in fields else None
            own = fields.pop("ownValues", None) or stored or NO_OWN
            typed = TYPED | {"company": {"company": f"Typed {isin} Limited"}}
            for name in answer.json["refusal"]["missing"]:
                own = own | typed.get(name, {})
            answer = self.save(isin, ownValues=own, **fields)
        assert answer.status_code == 201, answer.json
        return answer.json

    def change(self, bond, *, key=None, headers=None, **fields):
        """Like the app: with the version that the Details have shown, when the test names no other."""
        sent = {"If-Match": self.version(bond)} if headers is None else headers
        return self.ask("updateBond", "PATCH", f"/bonds/{bond}", fields, key=key, headers=sent)

    def version(self, bond):
        found = self.rows("SELECT row_version FROM bond_position WHERE id = ?", bond)
        return f'"{found[0][0]}"' if found else '"1"'

    def remove(self, bond):
        return self.ask("deleteWatchBond", "DELETE", f"/bonds/{bond}")

    def detail(self, bond):
        return self.ask("getWatchDetail", "GET", f"/watch/bonds/{bond}")

    def bonds(self, **query):
        return self.ask("getBonds", "GET", "/bonds", query={"view": "watching", **query})

    def alerts(self, **query):
        return self.ask("getAlerts", "GET", "/alerts", query=query)

    def buy(self, bond):
        """What Move to Portfolio will do; the feature itself is not built yet."""
        at = self.now_ms()
        self.phone.run(
            "INSERT INTO holding (bond_position_id, invested_minor, quantity, purchase_on, created_at, updated_at)"
            " VALUES (?, 10000000, 1, '2026-12-01', ?, ?)",
            bond,
            at,
            at,
        )

    def finish(self, bond):
        """The final exit of a bought bond, as the Portfolio will record it."""
        self.phone.run(
            "INSERT INTO monthly_payment (id, holding_id, payout_month, cycle_number, payment_type)"
            " VALUES (?, ?, '2026-12', 1, 'interestAfterTds')",
            "M" * 26,
            bond,
        )
        self.phone.run(
            "UPDATE monthly_payment SET payment_type = 'maturityRedemption', recorded_at = ?, received_minor = 1,"
            " principal_minor = 1, tds_minor = 0, credit_on = '2026-12-10', remarks_chip = 'onTime' WHERE holding_id = ?",
            self.now_ms(),
            bond,
        )

    def now_ms(self):
        return int(self.phone.now.timestamp() * 1000)

    def rows(self, sql, *values):
        return self.phone.rows(sql, *values)

    def everything(self):
        return self.phone.content(*OF_A_BOND)

    def log_text(self):
        return (self.folder / "logs/engine.jsonl").read_text(encoding="utf-8")


@contextmanager
def running(folder, monkeypatch):
    try:
        yield Engine(folder, monkeypatch)
    finally:
        log.stop()
