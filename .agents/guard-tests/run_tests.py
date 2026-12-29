#!/usr/bin/env python3
"""The guard-test suite (agents checklist 07, Guard tests). One file G-NNN.json per guard holds its cases.

Each case replays an event through the one runner (.agents/guards/run.py) and checks:
  fail case: exit 1 and the guard's ID in the reason; run again without that guard (--skip), the guard's ID is
             gone (2.5: the case detects the gap the guard closes — this is also the mutation check, 4.6);
  pass case: the guard's ID is not in the output (2.3: the nearest allowed action is not blocked).
Every case is pinned by the SHA-256 of its own JSON (3.1); a changed case fails until the AI owner re-pins it
with --pin. The register must validate against its schema and every entry must have its guard and cases.
The deletions of G-005 need a server: they run against a bare repository in tmp/ of this project (deletion_problems).

  run_tests.py           run the suite (exit 0 = all pass)
  run_tests.py --pin     write the hashes after an approved change of a case
"""

from __future__ import annotations

import hashlib
import json
import os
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


class Server:
    """A small GitHub on this computer: a bare repository and two clones in the project's own tmp/. Nothing real is touched."""

    def __init__(self, top: Path) -> None:
        self.top, self.bare, self.work, self.other = top, top / "server.git", top / "work", top / "other"
        # nothing of this computer's own git settings, and nothing a running hook hands over
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env |= {"HOME": str(top), "GIT_CONFIG_NOSYSTEM": "1", "GIT_ALLOW_PROTOCOL": "file"}
        self.env |= {f"GIT_{who}_{what}": value for who in ("AUTHOR", "COMMITTER") for what, value in (("NAME", "t"), ("EMAIL", "t@example.invalid"))}
        self.git(top, "init", "-q", "--bare", "-b", "feat", str(self.bare))
        self.git(top, "init", "-q", "-b", "feat", str(self.work))
        self.git(self.work, "remote", "add", "origin", str(self.bare))
        self.commit(self.work, "start")
        for name in ("main", "dev", "merged", "two", "part/merged", "moved", "twin", "real", "quiet"):
            self.git(self.work, "branch", name)
        self.git(self.work, "tag", "twin")
        self.git(self.work, "tag", "1.2.3")
        self.git(self.work, "tag", "only-a-tag")
        self.git(self.work, "switch", "-q", "-c", "open")
        self.commit(self.work, "one commit that feat does not have")
        self.git(self.work, "switch", "-q", "feat")
        self.commit(self.work, "feat goes on")
        self.git(self.work, "push", "-q", "origin", "--all")
        self.git(self.work, "push", "-q", "origin", "--tags")
        self.git(self.work, "fetch", "-q", "origin")
        # after the last fetch of the first clone somebody else pushes to the branch "moved"
        self.git(top, "clone", "-q", "-b", "moved", str(self.bare), str(self.other))
        self.commit(self.other, "somebody else works on")
        self.git(self.other, "push", "-q", "origin", "moved")

    def git(self, where: Path, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=where, env=self.env, capture_output=True, text=True, timeout=30, check=True).stdout.strip()

    def commit(self, where: Path, words: str) -> None:
        self.git(where, "commit", "-q", "--allow-empty", "-m", words)

    def guard(self, *args: str, given: str, cwd: Path | None = None) -> tuple[int, str]:
        cmd = [sys.executable, "-B", str(RUNNER), "--root", str(self.work), "--skip", WHOLE_FOLDER, *args]
        r = subprocess.run(cmd, input=given, cwd=cwd or self.work, env=self.env, capture_output=True, text=True, timeout=60, check=False)
        return r.returncode, r.stderr

    def command(self, line: str, cwd: Path | None = None, *skip: str) -> tuple[int, str]:
        return self.guard(*skip, "event", "-", given=json.dumps({"kind": "command", "command": line}), cwd=cwd)

    def push(self, refs: list[str], remote: str = "origin") -> tuple[int, str]:
        """The lines that git gives to pre-push for a deletion, with the commit the server holds now."""
        held = dict(reversed(x.split("\t")) for x in self.git(self.top, "ls-remote", str(self.bare)).splitlines())
        return self.guard("push", remote, given="".join(f"(delete) {'0' * 40} {r} {held.get(r, '0' * 40)}\n" for r in refs))


BRANCH, D = "refs/heads/", "git push origin --delete "
# (what, the command, the same as refs for pre-push or None when pre-push cannot see it, a word of the refusal or None = allowed)
DELETIONS = [
    ("a merged branch", D + "merged", [BRANCH + "merged"], None),
    ("a merged branch, short form", "git push origin :merged", [BRANCH + "merged"], None),
    ("a merged branch with a slash", "git push -q origin -d part/merged 2>&1", [BRANCH + "part/merged"], None),
    ("a merged branch, full name", "git push origin :refs/heads/merged", [BRANCH + "merged"], None),
    ("one commit is missing in feat", D + "open", [BRANCH + "open"], "work that is not in feat"),
    ("one commit is missing, short form", "git push origin :open", [BRANCH + "open"], "work that is not in feat"),
    ("moved on the server after the last fetch", D + "moved", [BRANCH + "moved"], "not known here"),
    ("feat", D + "feat", [BRANCH + "feat"], "never deleted"),
    ("dev, short form", "git push origin :dev", [BRANCH + "dev"], "never deleted"),
    ("main, full name", D + "refs/heads/main", [BRANCH + "main"], "never deleted"),
    ("a version tag", D + "1.2.3", ["refs/tags/1.2.3"], "never deleted"),
    ("another tag", D + "only-a-tag", ["refs/tags/only-a-tag"], ""),
    ("a tag by its full name", "git push origin :refs/tags/only-a-tag", ["refs/tags/only-a-tag"], ""),
    ("a branch with the name of a tag", D + "twin", [BRANCH + "twin"], "a tag has the same name"),
    ("a branch that the server does not have", D + "nowhere", [BRANCH + "nowhere"], "does not have both"),
    ("two names", D + "merged two", [BRANCH + "merged", BRANCH + "two"], ""),
    ("two names, short form", "git push origin :merged :two", [BRANCH + "merged", BRANCH + "two"], ""),
    ("another remote", "git push elsewhere --delete merged", None, "only a branch of origin"),
    ("an address instead of origin", "git push /srv/x.git --delete merged", None, ""),
    ("a pattern", D + "mer*", None, "not one plain deletion"),
    ("a pattern in the short form", "git push origin ':refs/heads/*'", None, "not one plain deletion"),
    ("a variable", D + "$B", None, "not one plain deletion"),
    ("a variable in quotes", D + '"${B}"', None, "not one plain deletion"),
    ("a command inside", D + "$(cat name)", None, "not one plain deletion"),
    ("a loop", f"for b in merged two; do {D}$b; done", None, "not one plain deletion"),
    ("a condition", f"if true; then {D}merged; fi", None, "not one plain deletion"),
    ("a loop with git in another folder", "while read -r b; do git -C /srv push origin --delete $b; done", None, "not one plain deletion"),
    ("feat inside a loop", "for i in 1 2; do git push origin feat; done", None, "git push to feat"),
    ("names from xargs", "echo two | xargs " + D + "merged", None, "not one plain deletion"),
    ("inside another shell", f"bash -c '{D}merged'", None, "not one plain deletion"),
    ("a second command on the line", D + "merged && git push origin :two", None, "not one plain deletion"),
    ("a second line", D + "merged\ngit push origin :two", None, "not one plain deletion"),
    ("--all with a deletion", "git push --all origin --delete merged", None, "every branch"),
    ("--mirror", "git push --mirror origin", None, "every branch"),
    ("--prune", "git push --prune origin merged", None, "not one plain deletion"),
    ("a shortened option", "git push origin --del open", None, "not one plain deletion"),
    ("joined short options", "git push -qd origin open", None, "not one plain deletion"),
    ("a deletion with a plus", "git push origin +:merged", None, "not one plain deletion"),
    ("git with its own settings", "git -c remote.origin.pushurl=/srv/x.git push origin --delete merged", None, "not one plain deletion"),
    ("git in another folder", "git -C /srv push origin --delete merged", None, "not one plain deletion"),
    ("a setting before git", "GIT_DIR=/srv/x.git " + D + "merged", None, "not one plain deletion"),
    ("a relative folder", "cd elsewhere && " + D + "merged", None, "not one plain deletion"),
    ("a name of two dots", D + "a..b", None, "not one plain branch name"),
    ("no name", "git push origin --delete", None, "not one plain deletion"),
]


def deletion_problems() -> tuple[int, list[str]]:
    """G-005: a branch is deleted on GitHub only when all its work is in feat. Command check and pre-push must agree."""
    out: list[str] = []

    def expect(what: str, got: tuple[int, str], word: str | None) -> None:
        rc, err = got
        if (rc == 0) != (word is None) or (word is not None and ("G-005" not in err or word not in err)):
            out.append(f"deletion · {what}: expected {'a pass' if word is None else f'a block with {word!r}'}, got exit {rc}: {err.strip()[:240]}")

    (ROOT / "tmp").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="guard-delete-", dir=ROOT / "tmp") as folder:
        s = Server(Path(folder).resolve())

        def both(row: tuple[str, str, list[str] | None, str | None]) -> None:
            what, line, refs, word = row
            expect(what, s.command(line), word)
            if word is not None and "G-005" in s.command(line, None, "--skip", "G-005")[1]:
                out.append(f"deletion · {what}: still blocked by G-005 with G-005 removed")
            if refs is not None:
                expect(f"{what} (pre-push)", s.push(refs), word)

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(both, DELETIONS))
        expect("after a cd into the project", s.command(f"cd '{s.work}' && {D}merged", s.top), None)
        expect("a cd into another repository", s.command(f"cd {s.other} && {D}merged"), "does not belong")
        expect("in the folder of another repository", s.command(D + "merged", s.other), "does not belong")
        expect("a deletion beside a push (pre-push)", s.guard("push", "origin", given=f"(delete) {'0' * 40} refs/heads/merged {'1' * 40}\nrefs/heads/two {'1' * 40} refs/heads/two {'1' * 40}\n"), "stands alone")
        expect("moved while the push runs (pre-push)", s.guard("push", "origin", given=f"(delete) {'0' * 40} refs/heads/merged {'1' * 40}\n"), "moved on GitHub")
        expect("another remote (pre-push)", s.push([BRANCH + "merged"], "elsewhere"), "only a branch of origin")

        # the whole way: git itself with the guard as its pre-push hook
        hook = s.top / "hooks" / "pre-push"
        hook.parent.mkdir()
        hook.write_text(f'#!/bin/sh\nexec "{sys.executable}" -B "{RUNNER}" --root "{s.work}" --skip {WHOLE_FOLDER} push "$1"\n', encoding="utf-8")
        hook.chmod(0o755)
        s.git(s.work, "config", "core.hooksPath", str(hook.parent))
        for name, gone in (("real", True), ("open", False), ("moved", False), ("feat", False)):
            subprocess.run(["git", "push", "-q", "origin", "--delete", name], cwd=s.work, env=s.env, capture_output=True, timeout=60, check=False)
            if (s.git(s.top, "ls-remote", str(s.bare), BRANCH + name) == "") != gone:
                out.append(f"deletion · a real push that deletes {name}: the branch is {'still there' if gone else 'gone'}")

        # a false copy of feat on this computer changes nothing: GitHub is asked
        s.git(s.work, "update-ref", "refs/remotes/origin/feat", "refs/heads/open")
        expect("a false local copy of feat", s.command(D + "open"), "work that is not in feat")
        s.git(s.work, "replace", "--graft", "refs/heads/feat", "refs/heads/open")
        expect("a false local history", s.command(D + "open"), "work that is not in feat")
        # feat moved on the server too: its newest commit is not known here
        s.git(s.other, "switch", "-q", "feat")
        s.commit(s.other, "feat goes on without us")
        s.git(s.other, "push", "-q", "origin", "feat")
        expect("feat moved after the last fetch", s.command(D + "merged"), "feat on GitHub is not known here")
        s.git(s.work, "fetch", "-q", "origin")
        expect("the same after a fetch", s.command(D + "merged"), None)
        expect("the same after a fetch (pre-push)", s.push([BRANCH + "merged"]), None)
        s.git(s.work, "remote", "set-url", "--add", "--push", "origin", str(s.bare))
        s.git(s.work, "remote", "set-url", "--add", "--push", "origin", str(s.other))
        expect("two addresses to push to", s.command(D + "merged"), "exactly one address")
        s.git(s.work, "config", "--unset-all", "remote.origin.pushurl")
        s.git(s.work, "remote", "set-url", "origin", str(s.top / "no-network.git"))
        expect("no network", s.command(D + "merged"), "did not answer")
        expect("no network (pre-push)", s.push([BRANCH + "merged"]), "did not answer")
        sys.path.insert(0, str(RUNNER.parent))
        import g_005_git_flow as flow
        flow.ANSWER_WITHIN = 1
        began = time.monotonic()
        if flow.git(s.work, "-c", "alias.wait=!sleep 20", "wait")[0] != -1 or time.monotonic() - began > 5:
            out.append("deletion · a server that never answers: the guard waits too long")
    return len(DELETIONS) + sum(r[2] is not None for r in DELETIONS) + 19, out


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
    if not pin:
        more, found = deletion_problems()
        count, failures = count + more, failures + found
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
