"""Two lists beside the contract stay true: the error codes and the calls of each page.

  contracts/errors.json                    written by --write from x-catalog of contracts/shared-conventions.json
  design/frontend/screen-operations.json   every page of the app, with at most 3 calls one after the other when it opens
  docs/specs/FEAT-NNN.json                 the line "**Contract:**" says the same as contracts/openapi.yaml: address, inputs,
                                           fields, required or not, and answers; an operation that is gone is named
  docs/planning/traceability-matrix.json   names no operation that the contract no longer has
  contracts/                               no second copy of one of its files anywhere else (legacy/ and the kit aside)
  engine                                   no Access-Control header: no other website may read the engine (no CORS)

Usage: python3 -B config/scripts/check_contract_lists.py [--write]
"""

import csv
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt

ROOT = Path(__file__).resolve().parents[2]
SHARED, ERRORS = "contracts/shared-conventions.json", "contracts/errors.json"
MATRIX = "docs/planning/traceability-matrix.json"
SCREENS, MAP = "design/frontend/screen-operations.json", "docs/planning/feature-component-map.json"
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


def one_line(operation):
    """What a spec says about an operation: address, inputs with (required), fields with *, answers."""
    found = re.match(
        r"(?P<verb>[A-Z]+) (?P<path>[^ ,]+)(?:, request: (?P<asks>.*?))? → (?P<answers>[\d, ]+)", operation
    )
    if not found:
        return None
    inputs, fields = {}, {}
    for one in re.split(r"; (?![^{]*})", found["asks"] or ""):
        if one == "no parameters, no body":
            continue
        if one.startswith("body {"):
            names = one[len("body {") : -1].split(", ")
            fields = {name.rstrip("*"): name.endswith("*") for name in names}
        elif one:
            name, _, kind = one.partition(" (")
            inputs[name] = "required" in kind
    return {
        "address": f"{found['verb']} {found['path']}",
        "inputs": inputs,
        "fields": fields,
        "answers": set(re.findall(r"\d{3}", found["answers"])),
    }


def operations(root):
    """The same of every operation in the contract."""

    def follow(file, node):
        while isinstance(node, dict) and "$ref" in node:
            name, _, place = node["$ref"].partition("#")
            file = (file.parent / name).resolve() if name else file
            node = yaml.safe_load(rt.text(file)) if file not in pages else pages[file]
            pages[file] = node
            for step in filter(None, place.split("/")):
                node = node[step.replace("~1", "/").replace("~0", "~")]
        return file, node

    def fields_of(file, node):
        file, node = follow(file, node)
        out = {name: name in node.get("required", []) for name in node.get("properties", {})}
        for part in node.get("allOf", []):
            out |= fields_of(file, part)
        return out

    file, out = (root / "contracts/openapi.yaml").resolve(), {}
    pages = {file: yaml.safe_load(rt.text(file))}
    for path, item in pages[file]["paths"].items():
        place, item = follow(file, item)
        for verb in ("get", "post", "put", "patch", "delete"):
            if not (op := item.get(verb)):
                continue
            inputs = [follow(place, one)[1] for one in [*item.get("parameters", []), *op.get("parameters", [])]]
            home, body = follow(place, op.get("requestBody", {}))
            kinds = body.get("content", {})
            out[op["operationId"]] = {
                "address": f"{verb.upper()} {path}",
                "inputs": {one["name"]: bool(one.get("required")) for one in inputs},
                "fields": fields_of(home, next(iter(kinds.values()))["schema"]) if kinds else {},
                "answers": set(map(str, op["responses"])) - {"default"},  # the same line on every operation
            }
    return out


def spec_gaps(specs, contract):
    """specs: name and text of each feature spec."""
    out = []
    for spec, text in specs.items():
        for line in re.findall(r"\*\*Contract:\*\*(.*)", text):
            for name, rest in re.findall(r"`(\w+)`([^`]*)", line):
                said = one_line(rest.strip())
                if name not in contract:
                    out.append(f"{spec}: the contract has no operation {name}")
                elif said:
                    real = contract[name]
                    out += [
                        f"{spec}: {name}: {part} differ from the contract" for part in said if said[part] != real[part]
                    ]
    return out


def gone(matrix, contract):
    """matrix: ID and design element of each row. Every name after "contract:" stands in the text of the contract."""
    known = set(re.findall(r"\w+", contract))
    return [
        f"{MATRIX}: {row} names {name}, which is not in the contract"
        for row, design in matrix
        for part in re.findall(r"contract: ([^;]+)", design)
        for name in re.findall(r"\b[a-z]+[A-Z]\w+", part)
        if name not in known
    ]


def copies(files, root):
    """A file of contracts/ stands only there; an OpenAPI document of our own too."""
    mine = {rt.text(root / one) for one in files if one.startswith("contracts/") and (root / one).is_file()}
    out = []
    for one in files:
        aside = one.startswith(("contracts/", "legacy/", "tools/workshop-kit/")) or not one.endswith(
            (".json", ".yaml", ".yml")
        )
        if aside or not (root / one).is_file():
            continue
        text = rt.text(root / one)
        if text in mine or re.search(r'(?m)^(openapi: |  ?"openapi": )', text):
            out.append(f"{one} is a copy of the contract; the contract stands only in contracts/")
    return out


def problems(root):
    def read(path):
        return rt.text(root / path)

    out = []
    file = root / ERRORS
    if not file.is_file() or rt.text(file) != errors_text(json.loads(read(SHARED))):
        out.append(f"{ERRORS} is old: run config/scripts/check_contract_lists.py --write")
    screens = json.loads(read(SCREENS))["screens"]
    pages = {row["Page"] for row in csv.DictReader(read(MAP).splitlines())} - NO_PAGE
    reads = set(re.findall(r"(?m)^    get:\n(?:      .*\n)*?      operationId: (\w+)", read("contracts/openapi.yaml")))
    features = root / "apps/frontend/lib/features"
    code = {f.name: "\n".join(rt.text(p) for p in sorted(f.rglob("*.dart"))) for f in features.iterdir() if f.is_dir()}
    engine = root / "apps/backend/src"
    out += screen_gaps(screens, pages, reads) + code_gaps(screens, code)
    specs = {p.name: rt.text(p) for p in sorted((root / "docs/specs").glob("FEAT-*.json"))}
    out += spec_gaps(specs, operations(root))
    table = json.loads((root / MATRIX).read_text(encoding="utf-8"))
    at = table["columns"].index("Design element")
    contract = "\n".join(rt.text(p) for p in sorted((root / "contracts").rglob("*.[jy]*")) if "locks" not in p.parts)
    out += gone([(row[0], row[at]) for row in table["rows"]], contract)
    listed = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True)
    out += copies(listed.stdout.splitlines(), root)
    return out + cors_gaps({str(p.relative_to(root)): rt.text(p) for p in sorted(engine.rglob("*.py"))})


def main(argv):
    if argv == ["--write"]:
        rt.save(ROOT / ERRORS, errors_text(json.loads((ROOT / SHARED).read_text(encoding="utf-8"))))
    out = problems(ROOT)
    for one in out:
        print(f"ERROR {one}")
    print(f"contract lists: {len(out)} problem(s)")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
