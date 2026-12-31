#!/usr/bin/env python3
"""Check every current lock record: does each locked file still have the content that was signed?

Rule: a checksum is taken on the RELEASED FORM of a file. release.py removes "-dev.N" from the top-level
version line when a change lands on feat, after the lock was signed; that edit changes no content, so it is
removed here before hashing. Line endings are hashed as git stores them (LF), so a fresh checkout gives the same
result as the computer that signed. Any other change is reported.

A lock record that a newer record of the same name supersedes (…-v0.1.0.json, …-v0.2.0.json) is history and is skipped,
but the newer record must still cover every file and section of the one before it. A record whose files_scope says
"every file under <folder>" must list every file in that folder. A lock record without any checksum is reported,
and so is an entry that names another version than the one of its file.

A part of a Markdown file is locked with {"path": FILE, "from": "## 1. First", "to": "## 6. Last", "sha256_of_text": HASH}:
the text from the first heading to the end of the last chapter (both included; a chapter ends at the next "# " or "## " heading); later chapters may be added freely.

Usage: python3 -B tools/versioning/check_locks.py              check (exit 1 when a locked file changed)
       python3 -B tools/versioning/check_locks.py --hash FILE  print the released-form sha256 of FILE
       python3 -B tools/versioning/check_locks.py --hash-text FILE "## 1. First" "## 6. Last"
       python3 -B tools/versioning/check_locks.py --self-test
"""
import hashlib, json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "records"))
import record_text
from check_versions import read_version
from release import set_version
ROOT = Path(__file__).resolve().parents[2]
LOCK_STATES = ("Draft", "Frozen")
GATE, INDEX = "docs/reviews/design-gate/design-gate.json", "docs/INDEX.json"
HEX = re.compile(r"^[0-9a-f]{64}$")
DEV = re.compile(r"-dev\.\d+\+")


def released_form(text, path):
    v = read_version(text, path) if path.endswith((".json", ".yaml", ".yml")) else None
    return set_version(text, path, v, DEV.sub("+", v)) if v and DEV.search(v) else text


def now_at(path):
    """A record signed as Markdown, CSV or plain text is a JSON file now, with the same name and the same text."""
    return record_text.now(path, ROOT)


def file_hash(path):
    raw = (ROOT / path).read_bytes()
    try:
        raw = record_text.text_in(raw.decode("utf-8"), path).replace("\r\n", "\n")
        raw = released_form(raw, path).encode("utf-8")
    except UnicodeDecodeError:
        pass
    return hashlib.sha256(raw).hexdigest()


def section_hash(path, section):
    node = json.loads((ROOT / path).read_text(encoding="utf-8"))
    for key in section.split("."):
        node = node[key]
    return hashlib.sha256(json.dumps(node, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def text_hash(path, first, last):
    """sha256 of the chapters first … last of a Markdown file; each heading must exist exactly once."""
    lines = record_text.text(ROOT / path).replace("\r\n", "\n").split("\n")
    if lines.count(first) != 1 or lines.count(last) != 1:
        raise KeyError("heading")
    a, b = lines.index(first), lines.index(last)
    if a > b:
        raise ValueError("order")
    end = next((i for i in range(b + 1, len(lines)) if re.match(r"#{1,2} ", lines[i])), len(lines))
    return hashlib.sha256("\n".join(lines[a:end]).rstrip().encode("utf-8")).hexdigest()


def checksum(path, section):
    """The checksum of a file, a part of a JSON file, or the chapters of a text."""
    if section and section.startswith("## "):
        return text_hash(path, *section.split(" … "))
    return section_hash(path, section) if section else file_hash(path)


def entries(node):
    """Every checksum of a record, each with the place of its file today. A written record has them in a table."""
    if record_text.is_record(node):
        found = re.findall(r"^\| `([^`]+)` \| `([0-9a-fA-F]+)` \|$", record_text.text_of(node), re.M)
        yield from ((now_at(path), None, want) for path, want in found)
        return
    for path, section, want in signed(node):
        yield now_at(path), section, want


def signed(node):
    """(path, section or None, sha256) for every checksum in a record, in the shapes the lock records use.

    A damaged checksum is yielded too: it can never match, so it is reported instead of skipped."""
    if isinstance(node, dict):
        name = str(node.get("path") or node.get("file") or node.get("record") or "")
        if "sha256_of_canonical_json" in node:
            m = re.match(r"(\S+) › ([\w.]+)", name)
            yield (m.group(1), m.group(2), str(node["sha256_of_canonical_json"])) if m else (name, None, "unreadable record")
        if "sha256_of_text" in node:
            yield name, f"{node.get('from')} … {node.get('to')}", str(node["sha256_of_text"])
        if "sha256" in node:
            yield name.split(" ")[0], None, str(node["sha256"])
        for k, v in node.items():
            if isinstance(v, str) and "/" in k and re.fullmatch(r"[0-9a-fA-F]{32,}", v):
                yield k, None, v
            else:
                yield from signed(v)
    elif isinstance(node, list):
        for v in node:
            yield from signed(v)


def current_records():
    names = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "*.json"],
                           cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    found, versions = [], {}
    for n in names:
        if n.startswith("legacy/") or not (ROOT / n).exists():
            continue
        if "/locks/" not in n and not re.search(r"(^|/)(lock-record|be-lock|evidence-manifest)\.json$", n):
            continue
        m = re.match(r"(.*)-v(\d+)\.(\d+)\.(\d+)\.json$", n)
        if not m:
            found.append(n)
        else:
            versions.setdefault(m.group(1), []).append((tuple(map(int, m.groups()[1:])), n))
    chains = [[n for _, n in sorted(v)] for v in versions.values()]
    return sorted([(n, []) for n in found] + [(c[-1], c[:-1]) for c in chains])


def load(rec):
    return json.loads((ROOT / rec).read_text(encoding="utf-8"))


def unlisted(rec, record):
    """Files in the record's declared scope that it does not list."""
    m = re.match(r"every file under (\S+?)/? ", str(record.get("files_scope", "")) + " ")
    if not m:
        return []
    inside = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", m.group(1)],
                            cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    listed = {path for path, _, _ in entries(record)}
    return [f for f in inside if f != rec and f not in listed and (ROOT / f).exists()]


def header_gaps(path):
    """The checksum of a written record is taken on its text, so its header is compared with what it must say."""
    if not path.endswith(".json") or not (ROOT / path).is_file():
        return []
    data = json.loads((ROOT / path).read_text(encoding="utf-8"))
    if not record_text.is_record(data):
        return []
    heading = next((b["heading"] for b in data.get("blocks", []) if "heading" in b), None)
    must = {"id": record_text.id_of(path), "owner": record_text.owner_in(record_text.text_of(data)), "status": record_text.status_of(path)}
    must |= {"title": heading[:300]} if heading else {}
    return [f"HEADER {path}: {k} is {data.get(k)!r}, it must be {v!r}" for k, v in must.items() if data.get(k) != v]


def version_rows(node):
    """Every entry that names a file, its version and its checksum."""
    if isinstance(node, dict):
        if {"path", "version", "sha256"} <= node.keys():
            yield node["path"], str(node["version"])
        for v in node.values():
            yield from version_rows(v)
    elif isinstance(node, list):
        for v in node:
            yield from version_rows(v)


def stale_versions(record):
    """Entries whose version is not the one of the file; "(via openapi info.version)" means the version of the contract."""
    for path, told in version_rows(record):
        source = "contracts/openapi.yaml" if "via openapi" in told else path
        if not source.endswith((".json", ".yaml", ".yml")) or not (ROOT / source).exists():
            continue
        now = read_version((ROOT / source).read_text(encoding="utf-8"), source)
        if now and DEV.sub("+", now) != DEV.sub("+", told.split(" ")[0]):
            yield f"OLD VERSION {path}: the record says {told}, the file {now}"


def gate_gaps(gate, index, records, record_of):
    """The design gate and the map of the documents name the newest lock records, and the gate says what each record says."""
    newest = {old: rec for rec, earlier in records for old in earlier}
    named = [(one["area"], one["lock"], one["state"], one.get("lock_state"), one.get("records")) for one in gate["areas"]]
    named.append(("Requirements", gate["requirements_baseline"], gate["requirements_state"], gate.get("requirements_lock_state"), None))
    out = [f"{INDEX} names {old}, the newest is {newest[old]}" for old in sorted(newest) if old in index]
    for area, lock, state, frozen, count in named:
        found = [rec for rec, _ in records if rec == lock or (lock.endswith("/") and rec.startswith(lock))]
        if lock in newest:
            out.append(f"{area}: the gate names {lock}, the newest is {newest[lock]}")
        elif not found:
            out.append(f"{area}: the gate names {lock}, which is no lock record")
        elif lock.endswith("/") and len(found) != count:
            out.append(f"{area}: the gate counts {count} records in {lock}, there are {len(found)}")
        for rec in found:
            told = record_of(rec)
            if told.get("lock_state") != frozen:
                out.append(f"{area}: the gate says {frozen}, {rec} says {told.get('lock_state')}")
            if rec == lock and told.get("status") != state:
                out.append(f"{area}: the gate says {state!r}, {rec} says {told.get('status')!r}")
    return out


def state_gap(record):
    """Each lock record says Draft or Frozen; its own words may stand beside it."""
    state, words = record.get("lock_state"), str(record.get("status") or "")
    if state not in LOCK_STATES:
        return [f"NO STATE lock_state must be Draft or Frozen, it is {state!r}"]
    if state == "Frozen" and re.match(r"(?i)not locked|draft", words):
        return [f"OTHER STATE lock_state is Frozen and the status says {words[:40]!r}"]
    return []


def main():
    bad = total = 0
    records = current_records()
    for rec, earlier in records:
        record = load(rec)
        have = {(p, s) for p, s, _ in entries(record)}
        notes = [f"NOT LISTED {f}" for f in unlisted(rec, record)]
        notes += stale_versions(record)
        notes += state_gap(record)
        notes += [gap for path in sorted({p for p, _ in have}) for gap in header_gaps(path)]
        if not have:
            notes.append("NO CHECKSUM")
        if earlier:
            # a moved file is not dropped when the record names the new path and the locked content is the same
            # against all earlier versions, so that a file dropped in between is still found; the newest one tells the checksum
            before = {}
            for old in earlier + [rec]:
                step = load(old)
                listed = {(p, s): h for p, s, h in entries(step)}
                for m in step.get("moved", []):
                    for p, s in [k for k in before if k[0] == now_at(m["from"]) and k not in listed]:
                        if listed.get((now_at(m["to"]), s)) == before[p, s][0]:  # moved unchanged: from here on the new path counts
                            del before[p, s]
                if old != rec:
                    before.update({k: (h, old) for k, h in listed.items()})
            notes += [f"DROPPED {p}{' › ' + s if s else ''} (was in {old})"
                      for (p, s), (h, old) in before.items() if (p, s) not in have]
        for n in notes:
            bad += 1
            print(f"{n}  (record {rec})")
        for path, section, want in entries(record):
            total += 1
            try:
                now = checksum(path, section)
            except (OSError, KeyError, ValueError) as e:
                now = f"missing ({type(e).__name__})"
            if now != want:
                bad += 1
                print(f"{'CHANGED' if HEX.match(want) else 'BAD CHECKSUM'} {path}{' › ' + section if section else ''}  (signed in {rec})")
    if (ROOT / GATE).is_file():
        gaps = gate_gaps(json.loads((ROOT / GATE).read_text(encoding="utf-8")), (ROOT / INDEX).read_text(encoding="utf-8"), records, load)
        bad += len(gaps)
        print(*(f"GATE {one}" for one in gaps), sep="\n", end="\n" if gaps else "")
    print(f"lock-check: {len(records)} current lock record(s) · {total} checksum(s) · {bad} problem(s)")
    return 1 if bad or not total else 0


def self_test():
    dev, rel = '{\n "version": "1.2.0-dev.3+a-b",\n "x": 1\n}', '{\n "version": "1.2.0+a-b",\n "x": 1\n}'
    assert released_form(dev, "a.json") == rel == released_form(rel, "a.json")
    assert released_form(dev.replace('"x": 1', '"x": 2'), "a.json") != rel
    assert released_form("plain -dev.1+ text", "a.md") == "plain -dev.1+ text"
    h = "a" * 64
    assert list(entries({"records": [{"record": "d.json › c.pass1 (note)", "sha256_of_canonical_json": h},
                                     {"record": "w.dsl (elements)", "sha256": h}], "files": {"x/y.json": h}})) == [
        ("d.json", "c.pass1", h), ("w.dsl", None, h), ("x/y.json", None, h)]
    assert list(entries({"path": "a.md", "sha256": "12ab"})) == [("a.md", None, "12ab")]
    assert list(entries({"path": "p.md", "from": "## 1. A", "to": "## 2. B", "sha256_of_text": h})) == [("p.md", "## 1. A … ## 2. B", h)]
    import tempfile
    with tempfile.TemporaryDirectory(dir=ROOT / "tools") as d:
        f = Path(d) / "t.md"
        rel_path = str(f.relative_to(ROOT))
        f.write_text("# T\n\n## 1. A\none\n\n## 2. B\ntwo\n", encoding="utf-8")
        locked = text_hash(rel_path, "## 1. A", "## 2. B")
        f.write_text("# New head\n\n## 1. A\none\n\n## 2. B\ntwo\n\n## 3. C\nthree\n", encoding="utf-8")
        assert text_hash(rel_path, "## 1. A", "## 2. B") == locked
        f.write_text("# T\n\n## 1. A\none\n\n## 2. B\ntwo\n\n# Part 2\n\n## 3. C\n", encoding="utf-8")
        assert text_hash(rel_path, "## 1. A", "## 2. B") == locked
        f.write_text("# T\n\n## 1. A\none!\n\n## 2. B\ntwo\n", encoding="utf-8")
        assert text_hash(rel_path, "## 1. A", "## 2. B") != locked
    print("self-test ok")
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    if "--hash-text" in sys.argv:
        print(text_hash(*sys.argv[sys.argv.index("--hash-text") + 1:][:3])); sys.exit(0)
    if "--hash" in sys.argv:
        print(file_hash(sys.argv[sys.argv.index("--hash") + 1])); sys.exit(0)
    sys.exit(main())
