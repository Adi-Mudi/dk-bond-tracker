#!/usr/bin/env python3
import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

STAGES = [
    "overview", "requirements", "design", "implementation", "testing",
    "review", "release", "maintenance", "restructure", "folder-lock",
]
CASE_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def sub_tailoring(path, tailoring):
    def repl(mo):
        return tailoring.get(mo.group(1), {}).get("value", mo.group(0))
    return re.sub(r"\{([a-z-]+)\}", repl, path)


def build_regex(path, variables):
    path = path.rstrip("/")
    if "{" not in path:
        return None
    out = ""
    for i, part in enumerate(path.split("{")):
        if i == 0:
            out += re.escape(part)
        else:
            name, _, rest = part.partition("}")
            spec = variables.get(name)
            body = spec["pattern"][1:-1] if spec and spec["pattern"].startswith("^") else r"[^/]+"
            out += f"({body})" + re.escape(rest)
    return re.compile("^" + out + "$")


def nc_matcher(pattern):
    if pattern.endswith("/"):
        name = pattern[:-1]

        def match_dir(rel, is_dir):
            return is_dir and (rel == name or rel.startswith(pattern) or rel.split("/")[-1] == name)
        return match_dir

    rx = fnmatch.translate(pattern)

    def match(rel, is_dir):
        return bool(re.match(rx, rel)) or fnmatch.fnmatch(rel.split("/")[-1], pattern)
    return match


class Checker:
    def __init__(self, root, manifest, stages, excludes):
        self.root = Path(root)
        self.m = manifest
        self.rules = manifest["rules"]
        self.stages = stages
        self.excludes = set(excludes) | {".git"}
        self.vars = manifest["placeholders"]["variables"]
        self.tailoring = manifest["placeholders"]["tailoring"]
        self.nc = [nc_matcher(p) for p in manifest["neverCommitted"]]
        self.findings = []
        self.files = []
        self.dirs = []
        self.nc_hits = []
        self.tracked = None
        self.entries = []
        for e in manifest["entries"]:
            r = dict(e)
            r["rpath"] = sub_tailoring(e["path"], self.tailoring)
            r["rx"] = build_regex(r["rpath"], self.vars)
            self.entries.append(r)

    def add(self, rule, path, detail):
        if rule == "folderNameCase":
            severity = "error"
        else:
            severity = self.rules.get(rule, "error")
        for w in self.rules.get("waiveredFindings", []):
            if w["rule"] == rule and (path == w["path"] or path.startswith(w["path"].rstrip("/") + "/")):
                severity = "warning"
                break
        if severity == "off":
            return
        self.findings.append({"rule": rule, "severity": severity, "path": path, "detail": detail})

    def scan(self):
        for dirpath, dirnames, filenames in os.walk(self.root):
            rel = Path(dirpath).relative_to(self.root).as_posix()
            rel = "" if rel == "." else rel
            if rel and rel.split("/")[0] in self.excludes:
                dirnames[:] = []
                continue
            for d in list(dirnames):
                child = f"{rel}/{d}" if rel else d
                if child.split("/")[0] in self.excludes:
                    dirnames.remove(d)
                    continue
                if (self.root / child / ".git").is_file():
                    dirnames.remove(d)
                    continue
                # a folder the plan itself lists (and does not mark committed=false) is a real project folder, e.g.
                # design/db/coverage/ or docs/build/, even when its name equals a never-committed name such as coverage/
                if any(m(child, True) for m in self.nc) and not self.listed_committed_folder(child):
                    self.nc_hits.append(child)
                    dirnames.remove(d)
                else:
                    self.dirs.append(child)
            for f in filenames:
                child = f"{rel}/{f}" if rel else f
                if any(m(child, False) for m in self.nc):
                    self.nc_hits.append(child)
                else:
                    self.files.append(child)

    def load_tracked(self):
        try:
            out = subprocess.run(
                ["git", "ls-files", "-z"], cwd=self.root, capture_output=True, check=True
            ).stdout
            self.tracked = {p.decode("utf-8") for p in out.split(b"\0") if p}
        except Exception:
            self.tracked = None

    def check_never_committed(self):
        for p in self.nc_hits:
            # a folder hit counts when git tracks any file inside it
            if self.tracked is None or p in self.tracked or any(f.startswith(p + "/") for f in self.tracked):
                self.add("neverCommittedPresent", p, "tracked file matches a neverCommitted pattern")

    def entry_first_segments(self):
        segs = set()
        for e in self.entries:
            segs.add(e["rpath"].split("/")[0].rstrip("/"))
        return segs

    def check_unlisted_top_level(self):
        known = self.entry_first_segments()
        for child in sorted(os.listdir(self.root)):
            if child == ".git" or child in self.excludes:
                continue
            if any(m(child, True) for m in self.nc) or any(m(child, False) for m in self.nc):
                continue
            if child not in known:
                self.add("unlistedTopLevel", child, "top-level item not listed in the manifest")

    def path_allowed_under(self, folder, child):
        base = folder.rstrip("/")
        for e in self.entries:
            p = e["rpath"].rstrip("/") if e["kind"] == "folder" else e["rpath"]
            if not p.startswith(base + "/") or p == base:
                continue
            if child.split("/")[-1] == ".gitkeep":
                return True
            if e["rx"] is None:
                if child == p or child.startswith(p + "/"):
                    return True
            else:
                suffix = "(?:/.*)?$" if e["kind"] == "folder" else "$"
                rx_src = e["rx"].pattern[:-1].rstrip("/")
                if re.match(rx_src + suffix, child):
                    return True
        return False

    def listed_committed_folder(self, d):
        for e in self.entries:
            if e["kind"] != "folder" or e.get("committed") is False:
                continue
            if (e["rx"] is None and e["rpath"].rstrip("/") == d) or (e["rx"] is not None and e["rx"].match(d)):
                return True
        return False

    def listed_folder(self, d):
        for e in self.entries:
            if e["kind"] != "folder":
                continue
            if e["rx"] is None and e["rpath"].rstrip("/") == d:
                return True
            if e["rx"] is not None and e["rx"].match(d):
                return True
        return False

    def inside_open_folder(self, d):
        parts = d.split("/")
        for i in range(len(parts) - 1, 0, -1):
            parent = "/".join(parts[:i])
            for e in self.entries:
                if e["kind"] != "folder":
                    continue
                hit = (e["rx"] is None and e["rpath"].rstrip("/") == parent) or (e["rx"] is not None and e["rx"].match(parent))
                if hit:
                    return e.get("closed") is False
        return False

    def check_closed_folders(self):
        for e in self.entries:
            if not e.get("closed") or e["kind"] != "folder":
                continue
            folder = e["rpath"].rstrip("/")
            fpath = self.root / folder
            if not fpath.is_dir():
                continue
            for dirpath, dirnames, filenames in os.walk(fpath):
                # documentsListed false: the manifest lists folders and predefined files only, so only folders are checked
                names = dirnames + (filenames if self.rules.get("documentsListed", True) else [])
                for name in names:
                    child = Path(dirpath).relative_to(self.root).as_posix() + "/" + name
                    if child.split("/")[0] in self.excludes or self.inside_open_folder(child):
                        continue
                    if not self.path_allowed_under(folder, child):
                        self.add("unlistedFolderInClosedFolder", child, f"not listed inside closed folder {folder}/")

    def placeholder_instances(self, rx):
        hits = 0
        for p in self.files:
            if rx.match(p):
                hits += 1
        for d in self.dirs:
            if rx.match(d):
                hits += 1
        return hits

    def check_missing_required(self):
        for e in self.entries:
            if e["presence"] != "required" or e["stage"] not in self.stages:
                continue
            p = e["rpath"]
            if e.get("pathIsPrefix"):
                if not any(f.startswith(p) for f in self.files):
                    self.add("missingRequired", p, "no file with the required prefix exists")
                continue
            if e["rx"] is not None:
                if self.placeholder_instances(e["rx"]) == 0:
                    self.add("missingRequired", p, "no instance of required placeholder path exists")
                continue
            target = self.root / p
            if not target.exists():
                self.add("missingRequired", p, "required path does not exist")

    def check_duplicates(self):
        allowed = {"LICENSE", ".gitkeep", "README.md"}
        patterns = self.rules.get("duplicateAllowed", [])
        groups = {}
        for rel in self.files:
            if rel.split("/")[-1] in allowed:
                continue
            # files inside an open folder are named and written by a framework (e.g. Flutter's per-build-type Android manifests)
            if self.inside_open_folder(rel):
                continue
            if any(fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(rel.split("/")[-1], pat.replace("**/", "")) for pat in patterns):
                continue
            digest = hashlib.sha256((self.root / rel).read_bytes()).hexdigest()
            groups.setdefault(digest, []).append(rel)
        for digest, paths in groups.items():
            if len(paths) > 1:
                self.add("duplicateContent", paths[0], f"identical content in {len(paths)} paths: {', '.join(paths)} (sha256 {digest[:12]})")

    def check_case(self):
        style = self.rules.get("folderNameCase", "any")
        if style == "any":
            return
        exceptions = set(self.rules.get("caseExceptions", []))
        for d in self.dirs:
            # a name the manifest itself lists, or one inside an open folder (named by a framework or tool), is not checked
            if d in exceptions or self.listed_folder(d) or self.inside_open_folder(d):
                continue
            name = d.split("/")[-1]
            if name.startswith("."):
                continue
            if not CASE_RE.match(name):
                self.add("folderNameCase", d, f"folder name not {style}")

    def run(self):
        self.scan()
        self.load_tracked()
        self.check_never_committed()
        self.check_unlisted_top_level()
        self.check_closed_folders()
        self.check_missing_required()
        self.check_duplicates()
        self.check_case()
        errors = sum(1 for f in self.findings if f["severity"] == "error")
        warnings = len(self.findings) - errors
        report = {
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "manifest": self.m.get("manifestVersion"),
            "stages": self.stages,
            "summary": {"errors": errors, "warnings": warnings},
            "findings": sorted(self.findings, key=lambda f: (f["severity"], f["rule"], f["path"])),
        }
        return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=None)
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--stages", default="overview")
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--output", default=None)
    args = ap.parse_args()

    script_dir = Path(__file__).resolve().parent
    root = Path(args.root).resolve() if args.root else script_dir.parent.parent
    manifest_path = Path(args.manifest) if args.manifest else script_dir / "structure.json"
    manifest = load_json(manifest_path)
    stages = [s.strip() for s in args.stages.split(",") if s.strip()]
    bad = [s for s in stages if s not in STAGES]
    if bad:
        print(f"unknown stages: {', '.join(bad)}", file=sys.stderr)
        return 2
    report = Checker(root, manifest, stages, args.exclude).run()
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        Path(args.output).write_text(payload, encoding="utf-8")
    else:
        print(payload)
    print(f"structure-check: {report['summary']['errors']} errors, {report['summary']['warnings']} warnings", file=sys.stderr)
    return 1 if report["summary"]["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
