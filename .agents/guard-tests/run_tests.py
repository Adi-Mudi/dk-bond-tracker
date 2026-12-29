#!/usr/bin/env python3
"""The guard-test suite (agents checklist 07, Guard tests). One file G-NNN.json per guard holds its cases.

Each case replays an event through the one runner (.agents/guards/run.py) and checks:
  fail case: exit 1 and the guard's ID in the reason; run again without that guard (--skip), the guard's ID is
             gone (2.5: the case detects the gap the guard closes — this is also the mutation check, 4.6);
  pass case: the guard's ID is not in the output (2.3: the nearest allowed action is not blocked).
Every case is pinned by the SHA-256 of its own JSON (3.1); a changed case fails until the AI owner re-pins it
with --pin. The register must validate against its schema and every entry must have its guard and cases.

  run_tests.py           run the suite (exit 0 = all pass)
  run_tests.py --pin     write the hashes after an approved change of a case
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNNER = ROOT / ".agents" / "guards" / "run.py"


def case_hash(case: dict) -> str:
    body = {k: v for k, v in case.items() if k != "sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


WHOLE_FOLDER = "G-013"   # checks the whole folder, about 5 s for each run: only its own cases need it


def replay(case: dict, *skip: str) -> tuple[int, str]:
    event = dict(case["event"])
    if "content_lines" in case:
        event["content"] = "\n".join(f"line {i}" for i in range(case["content_lines"]))
    with tempfile.TemporaryDirectory(prefix="guard-case-", dir=case.get("_tmp")) as tmp:
        root = ROOT
        if "files" in case:
            root = Path(tmp)
            for name, text in case["files"].items():
                f = root / name
                f.parent.mkdir(parents=True, exist_ok=True)
                if isinstance(text, dict):
                    text = "\n".join(text["line"] for _ in range(text["times"])) + "\n"
                f.write_text(text, encoding="utf-8")
                if name.endswith(".sh"):
                    f.chmod(0o755)
            for k in ("path",):
                if k in event and not event[k].startswith(("/", "~", "$")):
                    event[k] = str(root / event[k])
        args = [sys.executable, "-B", str(RUNNER), "--root", str(root)] + [x for g in skip for x in ("--skip", g)] + ["event", "-"]
        r = subprocess.run(args, input=json.dumps(event), capture_output=True, text=True, timeout=60, check=False)
        return r.returncode, r.stderr


def register_problems() -> list[str]:
    reg = json.loads((ROOT / ".agents/mistake-register.json").read_text(encoding="utf-8"))
    schema = json.loads((ROOT / ".agents/mistake-register.schema.json").read_text(encoding="utf-8"))
    out = []
    try:
        import jsonschema
        out += [f"register: {e.message}" for e in jsonschema.Draft202012Validator(schema).iter_errors(reg)]
    except ImportError:
        out.append("register: the jsonschema package is missing (make setup installs it)")
    ids = [e["id"] for e in reg["entries"]]
    if len(ids) != len(set(ids)):
        out.append("register: an ID is used twice")
    guards = {p.name[2:5]: p for p in (ROOT / ".agents/guards").glob("g_[0-9][0-9][0-9]_*.py")}
    for e in reg["entries"]:
        if e["guard"][2:] not in guards:
            out.append(f"{e['id']}: its guard {e['guard']} does not exist")
        if not (ROOT / e["guard_test"]).exists():
            out.append(f"{e['id']}: its guard test {e['guard_test']} does not exist")
        elif e["id"] not in json.loads((ROOT / e["guard_test"]).read_text(encoding="utf-8")).get("covers", []):
            out.append(f"{e['id']}: {e['guard_test']} does not name it")
    for rec, keys in (("docs/ai/ai-use-policy.json", ("owner", "never", "data_classes", "risk_assessment")), ("docs/ai/tool-register.json", ("tools", "tool_servers", "review")),
                      ("docs/ai/skills.json", ("skills", "training")), ("docs/ai/task-template.json", ("fields", "self_check", "limits"))):
        f = ROOT / rec
        if not f.exists():
            out.append(f"{rec}: missing")
        else:
            out += [f"{rec}: no '{k}'" for k in keys if k not in json.loads(f.read_text(encoding="utf-8"))]
    for n in guards:
        if not (HERE / f"G-{n}.json").exists():
            out.append(f"G-{n}: a guard without guard tests")
    return out


ADAPTER_CASES = [   # (what, the tool call as Claude Code sends it, expected exit) — 07 Guard tests 4.3
    ("invalid input blocks (fail closed)", "not json", 2),
    ("Glob for key files blocks", json.dumps({"tool_name": "Glob", "tool_input": {"pattern": "**/*.jks"}}), 2),
    ("Glob for Dart files passes", json.dumps({"tool_name": "Glob", "tool_input": {"pattern": "**/*.dart"}}), 0),
    ("MultiEdit parts are joined by lines", json.dumps({"tool_name": "MultiEdit", "tool_input": {"file_path": "docs/x.md", "edits": [{"new_string": "a"}, {"new_string": "b"}]}}), 0),
    ("force push blocks with Claude's code 2", json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push --force origin x"}}), 2),
]


def adapter_problems() -> list[str]:
    out, adapter = [], ROOT / ".claude" / "hooks" / "adapter.py"
    if not adapter.exists():
        return [".claude/hooks/adapter.py: missing"]
    env = {**__import__("os").environ, "CLAUDE_PROJECT_DIR": str(ROOT)}
    for what, call, want in ADAPTER_CASES:
        r = subprocess.run([sys.executable, "-B", str(adapter)], input=call, capture_output=True, text=True, timeout=60, env=env, check=False)
        if r.returncode != want:
            out.append(f"adapter · {what}: exit {r.returncode}, expected {want}")
    return out


def case_problems(item: tuple[str, str, dict]) -> list[str]:
    name, gid, case = item
    out = []
    others = [] if gid == WHOLE_FOLDER else [WHOLE_FOLDER]
    rc, err = replay(case, *others)
    if case["kind"] == "fail":
        if rc != 1 or gid not in err:
            out.append(f"{name}: expected a block by {gid}, got exit {rc}: {err.strip()[:200]}")
        elif case.get("expect_text") and case["expect_text"] not in err:
            out.append(f"{name}: the reason lacks '{case['expect_text']}'")
        if gid in replay(case, gid, *others)[1]:
            out.append(f"{name}: still blocked by {gid} with {gid} removed")
    elif gid in err:
        out.append(f"{name}: an allowed action was blocked: {err.strip()[:200]}")
    return out


def main() -> int:
    todo: list[tuple[str, str, dict]] = []
    pin, failures, count, start = "--pin" in sys.argv, register_problems() + adapter_problems(), len(ADAPTER_CASES), time.monotonic()
    for f in sorted(HERE.glob("G-[0-9][0-9][0-9].json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        gid, kinds = doc["guard"], {c["kind"] for c in doc["cases"]}
        if not {"fail", "pass"} <= kinds:
            failures.append(f"{f.name}: needs at least one fail case and one pass case")
        for case in doc["cases"]:
            count += 1
            name = f"{f.name} · {case['name']}"
            if pin:
                case["sha256"] = case_hash(case)
                continue
            if case.get("sha256") != case_hash(case):
                failures.append(f"{name}: the case changed without the AI owner's re-pin")
                continue
            todo.append((name, gid, case))
        if pin:
            f.write_text(json.dumps(doc, indent=1, ensure_ascii=True).replace("ghp_", "gh\\u0070_") + "\n", encoding="utf-8")
    with ThreadPoolExecutor(4) as pool:   # each case is its own process; four at once keep the suite under its limit
        failures += [x for found in pool.map(case_problems, todo) for x in found]
    took = time.monotonic() - start
    for x in failures:
        print("FAIL", x)
    print(f"guard tests: {count} case(s) · {len(failures)} failure(s) · {took:.1f} s" + (" · pinned" if pin else ""))
    if took > 60 and not pin:
        print("FAIL the suite took more than 60 s (4.4)")
        return 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
