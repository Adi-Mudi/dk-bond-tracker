import http.client
import os
import re
import socket
import ssl
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BUILT = ("lookupIsin", "getHealth")
KNOWN = "INE002Z08143"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    folder = tmp_path_factory.mktemp("engine")
    port = free_port()
    (folder / "run").mkdir(mode=0o700)
    made = subprocess.run(["bash", str(ROOT / "config/scripts/make_identity.sh")], capture_output=True, check=True, text=True)
    (folder / "run/identity").write_text(made.stdout, encoding="ascii")
    trusted = folder / "engine.crt"
    trusted.write_text(re.search("-----BEGIN CERT.+?-----END CERTIFICATE-----", made.stdout, re.DOTALL)[0], encoding="ascii")
    process = subprocess.Popen(
        [sys.executable, "-B", str(ROOT / "tests/helpers/engine_with_saved_answers.py")],
        env={**os.environ, "DKBT_DATA_DIR": str(folder), "DKBT_PORT": str(port), "DKBT_BUILD": "debug"},
    )
    try:
        until = time.monotonic() + 15
        while time.monotonic() < until and process.poll() is None:
            with socket.socket() as s:
                if s.connect_ex(("127.0.0.1", port)) == 0:
                    break
            time.sleep(0.05)
        assert process.poll() is None, "the engine did not start"
        yield f"https://127.0.0.1:{port}", (folder / "run/nonce").read_text(encoding="utf-8"), trusted
    finally:
        process.terminate()
        process.wait(10)


def test_FEAT009_XC35_TC127_the_engine_answers_generated_requests_as_the_contract_says(engine, tmp_path):
    url, nonce, trusted = engine
    report = tmp_path / "report"
    chosen = [part for name in BUILT for part in ("--include-operation-id", name)]
    run = subprocess.run(
        [
            sys.executable,
            "-c",
            "from schemathesis.cli import schemathesis; schemathesis()",
            "run",
            str(ROOT / "contracts/openapi.yaml"),
            *("--url", url, "--tls-verify", str(trusted), "-H", f"X-DKBT-Nonce: {nonce}", *chosen),
            *("--max-examples", "100", "--seed", "9", "--no-color"),
            *("--report", "ndjson", "--report-dir", str(report)),
        ],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        timeout=100,
    )
    assert run.returncode == 0, run.stdout[-4000:] + run.stderr[-2000:]
    assert "Tested: 2" in run.stdout and "No issues found" in run.stdout
    answers = "".join(file.read_text(encoding="utf-8") for file in report.glob("*.ndjson"))
    assert {"200", "400", "401"} <= set(re.findall(r'"status_code":\s*(\d+)', answers))


def ask(engine, method, path, **headers):
    url, nonce, trusted = engine
    trust = ssl.create_default_context(cafile=trusted)
    connection = http.client.HTTPSConnection(url.removeprefix("https://"), timeout=20, context=trust)
    connection.request(method, path, headers={"X-DKBT-Nonce": nonce} | headers)
    answer = connection.getresponse()
    answer.read()
    connection.close()
    return answer


@pytest.mark.parametrize("path", [f"/watch/lookup?isin={KNOWN}", "/health"])
@pytest.mark.parametrize("method", ["HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"])
def test_FEAT009_XC35_TC128_a_method_outside_the_contract_is_refused(engine, method, path):
    answer = ask(engine, method, path)
    assert (answer.status, answer.headers["Allow"]) == (405, "GET")


@pytest.mark.parametrize(
    ("accept", "status"),
    [
        ("application/json", 200),
        ("application/problem+json", 200),
        ("application/*", 200),
        ("*/*", 200),
        ("text/html, */*;q=0.1", 200),
        ("text/xml", 406),
        ("application/json;q=0, text/html", 406),
    ],
)
def test_FEAT009_XC35_TC129_a_caller_that_takes_no_json_is_refused(engine, accept, status):
    answer = ask(engine, "GET", f"/watch/lookup?isin={KNOWN}", Accept=accept)
    assert answer.status == status


@pytest.mark.parametrize("path", [f"/watch/lookup?isin={KNOWN}", "/health", "/watch/lookup?isin=x", "/unknown"])
@pytest.mark.parametrize("key", ["right", "wrong"])
def test_FEAT009_XC35_TC130_every_answer_has_the_safety_headers(engine, path, key):
    answer = ask(engine, "GET", path, **({} if key == "right" else {"X-DKBT-Nonce": "wrong"}))
    safety = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY"}
    assert {name: answer.headers[name] for name in safety} == safety
    assert not [name for name in answer.headers if name.startswith("Access-Control")]


@pytest.mark.parametrize("path", ["/watch//lookup", "/watch/lookup/", "/Watch/lookup", "/health/"])
def test_FEAT009_XC35_TC134_an_address_outside_the_contract_is_not_found(engine, path):
    assert ask(engine, "GET", f"{path}?isin={KNOWN}").status == 404
