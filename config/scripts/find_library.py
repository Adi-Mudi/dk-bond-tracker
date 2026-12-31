"""Which published versions of the app hold this library? Searches the parts list (SBOM) beside every release; it only reads.

Usage: python3 -B config/scripts/find_library.py NAME [VERSION] [--repo OWNER/NAME]
       exit 0: found or in no release; exit 1: a release could not be searched, so the answer is not complete
"""

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

REPO = "Adi-Mudi/dk-bond-tracker"
LIST = ".sbom.cdx.json"
OLD_APP = "v"  # only the tags of the app before the rebuild begin with a v


def gh(*args):
    out = subprocess.run(["gh", *args], capture_output=True, text=True, check=False)
    if out.returncode:
        raise LookupError(out.stderr.strip() or "GitHub gave no answer")
    return out.stdout


def short(name):
    return name.lower().replace("_", "-").rsplit("/", 1)[-1].rsplit(":", 1)[-1]


def parts_with(name, version, parts):
    """The parts of one list with this name, written in any usual way (pyyaml, PyYAML, com.x:name)."""
    return sorted(
        {
            f"{one['name']} {one.get('version', '')}"
            for one in parts.get("components", [])
            if short(one["name"]) == short(name) and version in (None, one.get("version"))
        }
    )


def releases(repo):
    """Every published release: its tag, and the name of its parts list or nothing."""
    pages = json.loads(gh("api", "--paginate", "--slurp", f"repos/{repo}/releases?per_page=100"))
    for one in (one for page in pages for one in page if not one["draft"]):
        files = [f["name"] for f in one["assets"]]
        yield (
            one["tag_name"],
            next((f for f in files if f.endswith(LIST)), None),
            any(f.endswith(".apk") for f in files),
        )


def look(repo, name, version, release):
    tag, parts, _ = release
    try:
        text = gh("release", "download", tag, "--repo", repo, "--pattern", parts, "--output", "-")
        return tag, parts_with(name, version, json.loads(text)), None
    except (LookupError, ValueError) as error:
        return tag, [], str(error)


def main(argv):
    args = argparse.ArgumentParser()
    args.add_argument("name")
    args.add_argument("version", nargs="?")
    args.add_argument("--repo", default=REPO)
    given = args.parse_args(argv)
    try:
        every = list(releases(given.repo))
    except LookupError as error:
        print(f"NOT SEARCHED {error}")
        return 1
    lists = [one for one in every if one[1]]
    with ThreadPoolExecutor(8) as pool:  # eight lists at a time
        answers = list(pool.map(lambda one: look(given.repo, given.name, given.version, one), lists))
    old = [tag for tag, parts, app in every if app and not parts and tag.startswith(OLD_APP)]
    missed = [
        f"{tag}: has an app but no parts list" for tag, parts, app in every if app and not parts and tag not in old
    ]
    missed += [f"{tag}: {error}" for tag, _, error in answers if error]
    hits = [(tag, found) for tag, found, _ in answers if found]
    for tag, found in hits:
        print(f"{tag}: {', '.join(found)}")
    for one in missed:
        print(f"NOT SEARCHED {one}")
    if old:
        print(f"the old app has no parts lists: {', '.join(old)}; it is no longer supported")
    print(f"{given.name}: in {len(hits)} of {len(lists)} published versions, {len(missed)} not searched")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
