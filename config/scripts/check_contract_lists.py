"""Two lists beside the contract stay true: the error codes and the calls of each page.

  contracts/errors.json                    written by --write from x-catalog of contracts/shared-conventions.json
  design/frontend/screen-operations.json   every page of the app, with at most 3 calls one after the other when it opens
  engine                                   no Access-Control header: no other website may read the engine (no CORS)

Usage: python3 -B config/scripts/check_contract_lists.py [--write]
"""

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHARED, ERRORS = "contracts/shared-conventions.json", "contracts/errors.json"
SCREENS, MAP = "design/frontend/screen-operations.json", "docs/planning/feature-component-map.csv"
MOST = 3
NO_PAGE = {"App shell (all pages)", "App frame (contract)", "Essentials"}  # parts of every page, not pages


def errors_text(shared):
    """contracts/errors.json, as text; every code of the enum has exactly one row."""
    code = shared["$defs"]["ErrorCode"]
    rows = code["x-catalog"]
    if [r["code"] for r in rows] != list(dict.fromkeys(r["code"] for r in rows)) or {r["code"] for r in rows} != set(
        code["enum"]
    ):
        raise SystemExit(f"{SHARED}: x-catalog and enum of ErrorCode have different codes")
    out = {
        "id": "error-codes",
        "generated_by": "config/scripts/check_contract_lists.py --write",
        "source": f"{SHARED}, $defs.ErrorCode.x-catalog",
        "format": "RFC 9457 (application/problem+json); a code never changes its meaning without a new MAJOR version",
        "errors": rows,
    }
    return json.dumps(out, ensure_ascii=False, indent=1) + "\n"


def screen_gaps(screens, pages, reads):
    """pages: the pages of the feature map. reads: the GET operations of the contract."""
    out, named = [], {page for one in screens for page in one["pages"]}
    out += [f"page {page} of {MAP} is missing" for page in sorted(pages - named)]
    for one in screens:
        steps = one["on_open"]
        if len(steps) > MOST:
            out.append(
                f"{one['screen']}: {len(steps)} calls one after the other, at most {MOST}; make one combined read operation"
            )
        for name in [*(op for step in steps for op in step), *one["on_tap"]]:
            if name not in reads:
                out.append(f"{one['screen']}: {name} is no read operation of the contract")
    return out


def code_gaps(screens, code):
    """Every read call in the code of a built page stands in the list. code: folder and its Dart text."""
    out = []
    for folder, text in code.items():
        mine = [one for one in screens if folder in one["code"]]
        listed = {op for one in mine for op in [*(o for step in one["on_open"] for o in step), *one["on_tap"]]}
        called = set(re.findall(r"\b_?api\s*\.((?:get|list|search|lookup|browse)[A-Z]\w*)\(", text))
        out += [f"{folder} calls {name}, which {SCREENS} does not name" for name in sorted(called - listed)]
    return out


def cors_gaps(files):
    return [
        f"{name} sends an Access-Control header"
        for name, text in files.items()
        if re.search(r"Access-Control-|flask_cors", text)
    ]


def problems(root):
    def read(path):
        return (root / path).read_text(encoding="utf-8")

    out = []
    file = root / ERRORS
    if not file.is_file() or file.read_text(encoding="utf-8") != errors_text(json.loads(read(SHARED))):
        out.append(f"{ERRORS} is old: run config/scripts/check_contract_lists.py --write")
    screens = json.loads(read(SCREENS))["screens"]
    pages = {row["Page"] for row in csv.DictReader(read(MAP).splitlines())} - NO_PAGE
    reads = set(re.findall(r"(?m)^    get:\n(?:      .*\n)*?      operationId: (\w+)", read("contracts/openapi.yaml")))
    features = root / "apps/frontend/lib/features"
    code = {
        f.name: "\n".join(p.read_text(encoding="utf-8") for p in sorted(f.rglob("*.dart")))
        for f in features.iterdir()
        if f.is_dir()
    }
    engine = root / "apps/backend/src"
    out += screen_gaps(screens, pages, reads) + code_gaps(screens, code)
    return out + cors_gaps(
        {str(p.relative_to(root)): p.read_text(encoding="utf-8") for p in sorted(engine.rglob("*.py"))}
    )


def main(argv):
    if argv == ["--write"]:
        (ROOT / ERRORS).write_text(
            errors_text(json.loads((ROOT / SHARED).read_text(encoding="utf-8"))), encoding="utf-8"
        )
    out = problems(ROOT)
    for one in out:
        print(f"ERROR {one}")
    print(f"contract lists: {len(out)} problem(s)")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
