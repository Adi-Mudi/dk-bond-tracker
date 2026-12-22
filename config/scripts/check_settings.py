#!/usr/bin/env python3
"""Compares the live settings of the repository on GitHub with the written ones in docs/source-policy.json.

Needs `gh` with a login that may read the settings (GH_TOKEN or `gh auth login`). A setting that cannot be read
is a failure, never a pass. Usage: check_settings.py [--repo OWNER/NAME]
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / "docs/source-policy.json"


def api(path: str) -> object:
    """One answer of the GitHub API."""
    result = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=False)
    if result.returncode:
        raise LookupError(f"{path}: {result.stderr.strip() or result.stdout.strip()}")
    return json.loads(result.stdout)


def merge_ways(repo: str, r: dict) -> dict:
    """The allowed ways to merge; a read-only login gets them only through GraphQL."""
    if "allow_merge_commit" in r:
        return {
            "merge_commit": r["allow_merge_commit"],
            "squash": r["allow_squash_merge"],
            "rebase": r["allow_rebase_merge"],
        }
    owner, name = repo.split("/")
    query = "query($o:String!,$n:String!){repository(owner:$o,name:$n){mergeCommitAllowed squashMergeAllowed rebaseMergeAllowed}}"
    result = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={query}", "-f", f"o={owner}", "-f", f"n={name}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise LookupError(f"merge ways: {result.stderr.strip()}")
    g = json.loads(result.stdout)["data"]["repository"]
    return {
        "merge_commit": g["mergeCommitAllowed"],
        "squash": g["squashMergeAllowed"],
        "rebase": g["rebaseMergeAllowed"],
    }


def live(repo: str, rulesets: list[dict]) -> dict:
    """The settings as GitHub has them now, in the form of the written ones."""
    r = api(f"repos/{repo}")
    security = r.get("security_and_analysis") or {}
    found = {
        "visibility": r["visibility"],
        "default_branch": r["default_branch"],
        **merge_ways(repo, r),
        "secret_scanning": (security.get("secret_scanning") or {}).get("status"),
        "push_protection": (security.get("secret_scanning_push_protection") or {}).get("status"),
        "private_reports": api(f"repos/{repo}/private-vulnerability-reporting")["enabled"],
        "pipeline_token": api(f"repos/{repo}/actions/permissions/workflow")["default_workflow_permissions"],
    }
    names = {x["name"]: x["id"] for x in api(f"repos/{repo}/rulesets")}
    found["rulesets"] = []
    for written in rulesets:
        one = api(f"repos/{repo}/rulesets/{names[written['name']]}") if written["name"] in names else {}
        found["rulesets"].append({k: one.get(k) for k in written})
    extra = sorted(set(names) - {x["name"] for x in rulesets})
    found["rulesets"] += [{"name": n, "note": "on GitHub, not written"} for n in extra]
    return found


def norm(value: object) -> object:
    """Order does not count in lists of rules and checks."""
    if isinstance(value, dict):
        return {k: norm(v) for k, v in value.items()}
    if isinstance(value, list):
        return sorted((norm(v) for v in value), key=lambda v: json.dumps(v, sort_keys=True))
    return value


def differences(written: dict, found: dict) -> list[str]:
    """Each written setting that GitHub does not have."""
    keys = [k for k in written if k != "read_on"]
    return [
        f"{k}: written {norm(written[k])!r}, on GitHub {norm(found.get(k))!r}"
        for k in keys
        if norm(written[k]) != norm(found.get(k))
    ]


def main() -> int:
    """Prints every difference; exit 1 if there is one or a setting cannot be read."""
    repo = sys.argv[sys.argv.index("--repo") + 1] if "--repo" in sys.argv else api("repos/{owner}/{repo}")["full_name"]
    written = json.loads(POLICY.read_text(encoding="utf-8"))["settings_on_github"]
    try:
        bad = differences(written, live(repo, written["rulesets"]))
    except LookupError as error:
        print(f"settings: cannot be read, so not checked: {error}")
        return 1
    print("\n".join(bad))
    print(f"settings: {len(written) - 1} written settings of {repo}, {len(bad)} difference(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
