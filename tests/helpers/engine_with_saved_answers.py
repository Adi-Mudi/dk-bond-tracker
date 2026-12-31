import json
import sys
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "apps"), str(ROOT / "tools/db-changelog"), str(ROOT / "apps/backend/tests")]

import web_double
from backend.src import app

KNOWN = "INE002Z08143"
BUSY = "INE001A07017"
BROKEN = "INE001B07015"
SAMPLES = ROOT / "apps/backend/tests/fixtures"
NSDL = ROOT / "design/integration/fixtures/nsdl/nsdl_web_api_ine002z08143.json"
JSON = {"Content-Type": "application/json"}


def nsdl(isin: str) -> web_double.Response:
    if isin == BUSY:
        return web_double.Response(429, headers={"Retry-After": "45"})
    if isin == KNOWN:
        return web_double.Response(200, content=NSDL.read_bytes(), headers=JSON)
    return web_double.Response(200, json={"data": [], "count": "0", "status_code": 200})


def website(request: web_double.Request) -> web_double.Response:
    params = request.url.params
    isin = params.get("isin", params.get("search", "")).upper()
    if isin == BROKEN:
        return web_double.Response(200, json=["a new layout"])
    if request.url.host == "nsdl.com":
        return nsdl(isin)
    if "indiabondinfo" in request.url.host and isin != BUSY:
        bond = "unlisted_unrated" if isin == KNOWN else "not_found"
        page = request.url.path.rsplit("/", 1)[1]
        saved = json.loads((SAMPLES / f"indiabondinfo/{bond}__{page}.json").read_text(encoding="utf-8"))
        return web_double.Response(saved["status"], json=saved["body"])
    return web_double.Response(404)


if __name__ == "__main__":
    app.build = partial(app.build, transport=web_double.MockTransport(website))
    sys.exit(app.main(ROOT / "db/on-device"))
