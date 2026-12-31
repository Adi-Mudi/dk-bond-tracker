#!/usr/bin/env python3
"""Compares the live settings of the repository on GitHub with the written ones in docs/source-policy.json.

Needs `gh` with a login that may read the settings (GH_TOKEN or `gh auth login`). A setting that cannot be read
is a failure, never a pass. The key of the weekly job has an end date: GitHub names it in every answer, it must be the
one in docs/security/secrets.json, and 14 days before it the check turns red. Usage: check_settings.py [--repo OWNER/NAME]
"""

import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / "docs/source-policy.json"
KEYS = ROOT / "docs/security/secrets.json"
KEY = "SETTINGS_READ_TOKEN"
END = re.compile(r"^github-authentication-token-expiration:\s*(\d{4}-\d\d-\d\d)", re.IGNORECASE | re.MULTILINE)
SOON = 14  # days: the settings are compared once a week, so at least one run says it in time


def api(path: str) -> object:
    """One answer of the GitHub API."""
    result = subprocess.run(["gh", "api", path], capture_output=True, text=True, check=False)
    if result.returncode:
        raise LookupError(f"{path}: {result.stderr.strip() or result.stdout.strip()}")
    return json.loads(result.stdout)


FIELDS = {  # written name: field of GraphQL, which gives them also to a read-only login
    "merge_commit": "mergeCommitAllowed",
    "squash": "squashMergeAllowed",
    "rebase": "rebaseMergeAllowed",
    "auto_merge": "autoMergeAllowed",
    "delete_branch_on_merge": "deleteBranchOnMerge",
    "web_commit_signoff": "webCommitSignoffRequired",
}


def merge_ways(repo: str) -> dict:
    """The merge settings of the repository."""
    owner, name = repo.split("/")
    query = "query($o:String!,$n:String!){repository(owner:$o,name:$n){" + " ".join(FIELDS.values()) + "}}"
    result = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={query}", "-f", f"o={owner}", "-f", f"n={name}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise LookupError(f"merge ways: {result.stderr.strip()}")
    g = json.loads(result.stdout)["data"]["repository"]
    return {key: g[field] for key, field in FIELDS.items()}


def environments(repo: str) -> list[dict]:
    """Each environment with its protection and the branches that may use it."""
    found = []
    for e in api(f"repos/{repo}/environments")["environments"]:
        branches = api(f"repos/{repo}/environments/{e['name']}/deployment-branch-policies")["branch_policies"]
        rules = sorted(x["type"] for x in e["protection_rules"])
        found.append({"name": e["name"], "rules": rules, "branches": sorted(x["name"] for x in branches)})
    return found


def live(repo: str, rulesets: list[dict]) -> dict:
    """The settings as GitHub has them now, in the form of the written ones."""
    r = api(f"repos/{repo}")
    security = r.get("security_and_analysis") or {}
    found = {
        "visibility": r["visibility"],
        "default_branch": r["default_branch"],
        **merge_ways(repo),
        "secret_scanning": (security.get("secret_scanning") or {}).get("status"),
        "push_protection": (security.get("secret_scanning_push_protection") or {}).get("status"),
        "private_reports": api(f"repos/{repo}/private-vulnerability-reporting")["enabled"],
        "immutable_releases": api(f"repos/{repo}/immutable-releases")["enabled"],
    }
    workflow = api(f"repos/{repo}/actions/permissions/workflow")
    found["pipeline_token"] = workflow["default_workflow_permissions"]
    found["bots_approve_reviews"] = workflow["can_approve_pull_request_reviews"]
    found["actions"] = api(f"repos/{repo}/actions/permissions")
    found["environments"] = environments(repo)
    found["deploy_keys"] = [{"title": k["title"], "read_only": k["read_only"]} for k in api(f"repos/{repo}/keys")]
    names = {x["name"]: x["id"] for x in api(f"repos/{repo}/rulesets")}
    found["rulesets"] = []
    for written in rulesets:
        one = api(f"repos/{repo}/rulesets/{names[written['name']]}") if written["name"] in names else {}
        found["rulesets"].append({k: one.get(k) for k in written})
    extra = sorted(set(names) - {x["name"] for x in rulesets})
    found["rulesets"] += [{"name": n, "note": "on GitHub, not written"} for n in extra]
    return found


def end_of_key(repo: str) -> str | None:
    """The day on which the login of this run ends, as GitHub says it; None when it has no end."""
    result = subprocess.run(["gh", "api", "--include", f"repos/{repo}"], capture_output=True, text=True, check=False)
    if result.returncode:
        raise LookupError(f"end of the key: {result.stderr.strip()}")
    found = END.search(result.stdout.replace("\r\n", "\n").split("\n\n", 1)[0])
    return found[1] if found else None


def key_gaps(end: str | None, written: str, today: datetime.date, in_the_job: bool) -> list[str]:
    """The end date of the key is the written one and not near. The login of a person has no end and is not compared."""
    if end is None:
        return [f"{KEY}: GitHub names no end date, written {written}"] if in_the_job else []
    out = [] if end == written else [f"{KEY}: ends {end} on GitHub, written {written}"]
    left = (datetime.date.fromisoformat(end) - today).days
    if left <= SOON:
        out.append(f"{KEY}: ends {end}, in {left} days: the Developer makes a new read-only key")
    return out


def norm(value: object) -> object:
    """Order does not count in lists of rules and checks."""
    if isinstance(value, dict):
        return {k: norm(v) for k, v in value.items()}
    if isinstance(value, list):
        return sorted((norm(v) for v in value), key=lambda v: json.dumps(v, sort_keys=True))
    return value


def differences(written: dict, found: dict) -> list[str]:
    """Each written setting that GitHub does not have."""
    written = json.loads(json.dumps(written))
    for e in written.get("environments", []):
        e.pop("note", None)  # explanation for people, not a setting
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
        until = next(k["expires"] for k in json.loads(KEYS.read_text(encoding="utf-8"))["secrets"] if k["name"] == KEY)
        today = datetime.datetime.now(datetime.UTC).date()
        bad += key_gaps(end_of_key(repo), until, today, os.environ.get("GITHUB_ACTIONS") == "true")
    except LookupError as error:
        print(f"settings: cannot be read, so not checked: {error}")
        return 1
    print("\n".join(bad))
    print(f"settings: {len(written) - 1} written settings of {repo}, {len(bad)} difference(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
