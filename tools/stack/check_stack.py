"""Compares docs/stack/stack-register.json with the real manifest, lock and CI files (stack lock 2.5, versions 2.10).

A difference is: a file that names another version, a range, or no version; a decision record that does not exist; a
version without a number; a licence that docs/stack/licences.json does not allow; a package in a manifest that the
register does not list; lock files that do not agree with each other; a part that no requirement needs; a requirement that
names a part instead of what is needed (only the constraints that fix the stack themselves, DC-022, DC-023 and DC-026, may name one). Exit 1 on any difference.
--lock also fails while a component is still pending (used when the stack is locked)."""
import csv, json, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/records"))
import record_text as rt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
reg = json.load(open(os.path.join(ROOT, "docs/stack/stack-register.json"), encoding="utf-8"))
lic = json.load(open(os.path.join(ROOT, "docs/stack/licences.json"), encoding="utf-8"))
allowed = set(lic["allowed_in_the_app"])
excepted = {(e["licence"], e["component"]) for e in lic["exceptions"]}
diff, pending, seen = [], [], set()


def text(path):
    with rt.opened(os.path.join(ROOT, path)) as f:
        return f.read()


REQUIREMENTS = {r["ID"]: r for r in csv.DictReader(text("docs/planning/traceability-matrix.json").splitlines())}
KNOWN = set(REQUIREMENTS)
PLAIN_WORDS = {"http", "crypto", "intl", "uv", "Inter"}   # names that are words or protocols too: only their exact letters count


FIX_THE_STACK = {"DC-022", "DC-023", "DC-026"}   # their content is the choice of these tools; no other requirement may name one


def words_of(one):
    """Every text in a field, however deep."""
    if isinstance(one, str):
        yield one
    for part in one.values() if isinstance(one, dict) else one if isinstance(one, list) else []:
        yield from words_of(part)


def records_in(data):
    """number -> each field of the records of the non-functional requirements and of the constraints."""
    if isinstance(data, dict):
        if "statement" in data and "conditions" in data:
            yield from ((data["id"], one) for one in words_of(data))
            return
        if "Constraint" in (data.get("columns") or []):
            yield from ((row[0], one) for row in data["rows"] for one in words_of(row))
            return
        data = list(data.values())
    for one in data if isinstance(data, list) else []:
        yield from records_in(one)


def names_in_requirements():
    names = {re.sub(r"^@.*/|\s*\(.*\)$| SDK$", "", c["name"]) for c in reg["components"] if not re.search(r"Sdk\b", c["name"])} | {"Python"}   # a level of Android is no part
    names |= {n.replace("-", " ") for n in names} | {n.replace("_", " ") for n in names}
    found = re.compile("|".join(rf"(?<![\w/.-]){'' if n in PLAIN_WORDS else '(?i:'}{re.escape(n)}{'' if n in PLAIN_WORDS else ')'}(?![\w/-]|\.\w)" for n in sorted(names, key=len, reverse=True)))
    texts = [(i, r[k]) for i, r in REQUIREMENTS.items() if r["Kind"] != "feature" for k in ("Description", "Source", "Design element", "Verification method")]
    for file in ("design/nfr/nfr-design.json", "docs/planning/design-constraints.json"):
        texts += records_in(json.load(open(os.path.join(ROOT, file), encoding="utf-8")))
    return sorted({f"{i}: the requirement names {m[0]}; say what is needed, not which part does it" for i, words in texts if i not in FIX_THE_STACK for m in found.finditer(words)})


diff += names_in_requirements()


def pins(path):
    return dict(re.findall(r"(?m)^([\w.-]+)==([^\s;\\]+)", text(path)))


for c in reg["components"]:
    if c["id"] in seen:
        diff.append(f"{c['id']}: id used twice")
    seen.add(c["id"])
    for k in ("name", "version", "licence", "owner", "decision"):
        if not str(c[k] or "").strip():
            diff.append(f"{c['id']}: no {k}")
    if not c.get("requirements"):
        diff.append(f"{c['id']} {c['name']}: no requirement needs it")
    diff += [f"{c['id']}: {i} is no known requirement" for i in c.get("requirements", []) if i not in KNOWN]
    if c["decision"] and not os.path.isfile(os.path.join(ROOT, c["decision"].split(" (")[0])):
        diff.append(f"{c['id']}: decision record {c['decision']} does not exist")
    elif re.match(r"docs/adr/\d{4}-.*\.json$", c["decision"] or ""):
        decision = rt.load(os.path.join(ROOT, c["decision"]))   # the first four decisions are written as text and hold no register ids
        if not rt.is_record(decision) and c["id"] not in (decision.get("register_component") or "").split(", "):
            diff.append(f"{c['id']}: {c['decision']} does not name this component")
    if c["version"] and c["version"] != "hosted service" and not re.match(r"v?\d", c["version"]):
        diff.append(f"{c['id']}: '{c['version']}' is not an exact version")
    if c["licence"] and c["licence"] != "n/a" and not set(c["licence"].split(" OR ")) & allowed:
        if c["scope"] == "app" or (c["licence"], c["name"].removeprefix("Android ")) not in excepted:
            diff.append(f"{c['id']} {c['name']}: licence {c['licence']} is not allowed for scope {c['scope']}")
    if not c["found_in"] and not c.get("note"):
        diff.append(f"{c['id']} {c['name']}: no file names it and no note says why")
    if c["status"] == "pending":
        pending.append(c["id"])
    elif c["status"] != "selected":
        diff.append(f"{c['id']}: unknown status {c['status']}")
    for w in c["found_in"]:
        p = os.path.join(ROOT, w["file"])
        if not os.path.exists(p):
            diff.append(f"{c['id']} {c['name']}: {w['file']} does not exist"); continue
        found = {m.group(1) for m in re.finditer(w["pattern"], rt.text(p))}
        for v in found or {None}:
            if v != c["version"]:
                diff.append(f"{c['id']} {c['name']}: register {c['version']}, {w['file']} {v or 'has no exact version'}")

names = {c["name"].lower() for c in reg["components"]}
direct = {**pins("apps/backend/requirements.txt"), **pins("apps/backend/requirements-dev.txt")}
section = re.search(r"(?ms)^dependencies:\n(.*?)^flutter:", text("apps/frontend/pubspec.yaml")).group(1)
if re.search(r"(?m)^dependency_overrides:", text("apps/frontend/pubspec.yaml")):
    diff.append("pubspec.yaml: dependency_overrides changes tested versions; it needs a decision record first")
app = [n for n, v in re.findall(r"(?m)^  (\w+):[ ]*(\S*)", section) if v]
for n, v in re.findall(r"(?m)^  (\w+):[ ]*([^#\n]*)", section):
    if v.strip() and not re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][\w.+-]+)?", v.strip()):
        diff.append(f"pubspec.yaml: {n} '{v.strip()}' is not an exact version")
for n in [*direct, *app]:
    if n.lower() not in names:
        diff.append(f"package {n} is in a manifest and not in the register")
for f in ("requirements.txt", "requirements-dev.txt"):
    for line in text(f"apps/backend/{f}").splitlines():
        if line.strip() and not line.startswith(("#", "-r ")) and not re.fullmatch(r"[\w.-]+==[\w.]+", line.strip()):
            diff.append(f"{f}: '{line}' is not an exact pin")

B = "apps/backend/"
lock, dev, android, held = (pins(B + f) for f in ("requirements.lock", "requirements-dev.lock", "requirements-android.lock", "constraints-android.txt"))
ANDROID_ONLY = {}  # packages that only the Android build needs: name and version
for label, want, have in (("requirements.txt / requirements.lock", pins(B + "requirements.txt"), lock), ("requirements-dev.txt / requirements-dev.lock", direct, dev),
                          ("requirements.lock / requirements-dev.lock", lock, dev), ("requirements.lock / constraints-android.txt", lock, held),
                          ("constraints-android.txt / requirements.lock", held, lock), ("requirements.lock / requirements-android.lock", lock, android),
                          ("requirements-android.lock / requirements.lock", android, {**lock, **ANDROID_ONLY})):
    for n, v in want.items():
        if have.get(n) != v:
            diff.append(f"{label}: {n} {v} against {have.get(n, 'nothing')}")
for f in ("requirements.lock", "requirements-dev.lock", "requirements-android.lock"):
    for block in re.split(r"(?m)^(?=[\w.-]+==)", text(B + f))[1:]:
        if "--hash=sha256:" not in block:
            diff.append(f"{f}: {block.split()[0]} has no hash")
        if f != "requirements-android.lock" and "# via" not in block:
            diff.append(f"{f}: {block.split()[0]} was not written by uv (no line says what needs it)")
for d in diff:
    print("DIFF", d)
print(f"stack: {len(reg['components'])} components, {len(diff)} difference(s), {len(pending)} pending")
sys.exit(1 if diff or ("--lock" in sys.argv and pending) else 0)
