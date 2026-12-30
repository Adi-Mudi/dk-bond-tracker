"""Marks from 1 (poor) to 5 (best) for every part of other people that we use (kit: Adding a Library, 5.2 to 5.10, 12.2, 12.3).

Facts come from public pages (pub.dev, PyPI, GitHub, OpenSSF Scorecard, OSV); only names of public packages are sent. What
no page can tell (our use, unsafe settings, days to replace it) stands in docs/stack/library-judgements.json, written by hand.
The limits in LIMITS turn a fact into a mark. A part with a bad mark needs a line "risk" that says why we keep it; the
Developer reads these lines.

Usage: gen_library_marks.py           read the public pages, write docs/stack/library-marks.json (needs gh) and the lines "upkeep" of the register
       gen_library_marks.py --check   reads only our files: every part of the register has marks for the version we use,
                                      or a reason why it has none; every bad mark has its risk line; the marks fit the limits;
                                      every part of the app says what it offers on a page (kit 6.6)
"""
import json
import re
import statistics
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHANGES, REGISTER, HAND, OUT = "docs/stack/library-changes.json", "docs/stack/stack-register.json", "docs/stack/library-judgements.json", "docs/stack/library-marks.json"
LOCK, NPM_LOCK, APP = "apps/backend/requirements-dev.lock", "config/settings/api-tools/package-lock.json", "apps/frontend"
BAD = 2
ON_A_PAGE = ("right_to_left", "large_letters", "screen_reader")
LIMITS = {
    "docs": "5: help pages and an example · 3: one of them · 1: none (pub.dev points below 80 % take one off)",
    "quality": "5: tests, automatic checks and a change list in the source · 4: two of them · 2: one · 1: none",
    "answers": "days until another person answers, the middle of up to 80 questions and changes that are 1 to 12 months old: 5: 14 · 4: 30 · 3: 60 · 2: 120 · 1: longer",
    "security": "OpenSSF Scorecard, 0 to 10: 5: 7 · 4: 6 · 3: 5 · 2: 4 · 1: lower",
    "people": "how many people make half of the latest 100 changes: 5: three · 4: two · 3: one in a company or foundation · 2: one alone",
    "rhythm": "days since the newest release: 5: 180 · 4: 365 · 3: 540 · 2: 730 · 1: older",
    "size": "other packages it brings: 5: 2 · 4: 5 · 3: 10 · 2: 20 · 1: more",
    "exit": "days of work to replace it: 5: 1 · 4: 3 · 3: 8 · 2: 20 · 1: more",
    "fit": "by hand: does it do our job without workarounds",
    "known": "by hand: how well our helpers know it",
}
STEPS = {"answers": (14, 30, 60, 120), "rhythm": (180, 365, 540, 730), "size": (2, 5, 10, 20), "exit": (1, 3, 8, 20)}
QUERY = """query($o:String!,$n:String!,$s:GitTimestamp!,$i:String!,$p:String!){repository(owner:$o,name:$n){isArchived stargazerCount owner{login __typename} homepageUrl
 isSecurityPolicyEnabled releases(first:40,orderBy:{field:CREATED_AT,direction:DESC}){nodes{publishedAt isPrerelease}} defaultBranchRef{target{... on Commit{history(first:100,since:$s){nodes{author{name user{login}}}}}}}
 refs(refPrefix:"refs/tags/",first:100,orderBy:{field:TAG_COMMIT_DATE,direction:DESC}){nodes{name target{... on Commit{committedDate} ... on Tag{tagger{date} target{... on Commit{committedDate}}}}}}}
 issues:search(query:$i,type:ISSUE,first:40){nodes{... on Issue{createdAt author{login __typename} comments(first:8){nodes{createdAt author{login __typename}}}}}}
 pulls:search(query:$p,type:ISSUE,first:40){nodes{... on PullRequest{createdAt mergedAt author{login __typename} comments(first:8){nodes{createdAt author{login __typename}}} reviews(first:3){nodes{createdAt author{login __typename}}}}}}}"""
TREE = """[.tree[].path] | {tests: any(test("(^|/)(tests?|testing|testdata|spec|__tests__)/|(_test|\\\\.spec|\\\\.test)\\\\.[a-z]+$"; "i")),
 automatic_checks: any(test("^(\\\\.github/workflows/|\\\\.circleci/|\\\\.gitlab-ci|azure-pipelines|\\\\.teamcity/|\\\\.ci)")), change_list: any(test("^([^/]+/){0,2}(change|history|news|release.?notes|whats.?new)[^/]*(/|$)"; "i")),
 example: any(test("(^|/)(examples?|docs?|samples?|site|website)/"; "i"))}"""


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def fetch(address, body=None):
    data = json.dumps(body).encode() if body else None
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(address, data=data, headers={"User-Agent": "library-marks"}), timeout=30) as answer:
                return json.load(answer)
        except urllib.error.HTTPError as problem:
            if problem.code == 404:
                return None
        except OSError:
            continue
    raise SystemExit(f"no answer from {address}")


def gh(*args):
    for _ in range(3):
        told = subprocess.run(["gh", *args], capture_output=True, text=True)
        if told.returncode == 0:
            return json.loads(told.stdout)
    raise SystemExit(told.stderr)


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")) if text else None


def first_answer(item, now):
    """Days until another person answered; without an answer the days until today, and True for "still open"."""
    begin, me = when(item["createdAt"]), (item["author"] or {}).get("login")
    said = [*item["comments"]["nodes"], *item.get("reviews", {}).get("nodes", [])]
    times = [when(c["createdAt"]) for c in said if c["author"] and c["author"]["login"] != me and c["author"].get("__typename") != "Bot"]
    if item.get("mergedAt"):
        times.append(when(item["mergedAt"]))
    return (min(times) - begin).total_seconds() / 86400 if times else (now - begin).total_seconds() / 86400 + 1000


def of_github(repo, now):
    owner, name = repo.split("/")
    year, month = now - timedelta(days=365), now - timedelta(days=30)
    asked = f"repo:{repo} created:{year:%Y-%m-%d}..{month:%Y-%m-%d} sort:created-desc"
    told = gh("api", "graphql", "-f", f"query={QUERY}", "-f", f"o={owner}", "-f", f"n={name}", "-f", f"s={year:%Y-%m-%dT%H:%M:%SZ}", "-f", f"i={asked} is:issue", "-f", f"p={asked} is:pr")["data"]
    r, tree = told["repository"], gh("api", f"repos/{repo}/git/trees/HEAD?recursive=1", "--jq", TREE)
    def dated(nodes):
        return [(t["name"], t["target"].get("committedDate") or (t["target"].get("tagger") or {}).get("date") or t["target"].get("target", {}).get("committedDate")) for t in nodes]

    tags = [t for t in dated(r["refs"]["nodes"]) if re.search(r"\d", t[0]) and not re.search(r"alpha|beta|rc|dev|pre|canary|nightly|\da\d|\db\d|M\d|main", t[0], re.I)]
    people = {}
    for c in (r["defaultBranchRef"] or {"target": {"history": {"nodes": []}}})["target"]["history"]["nodes"]:
        who = (c["author"]["user"] or {}).get("login") or c["author"]["name"] or "?"
        if not re.search(r"\[bot\]|-bot$|^bot|dependabot|renovate|autoroll|github-actions", who, re.I):
            people[who] = people.get(who, 0) + 1
    half, count = sum(people.values()) / 2, 0
    for number in sorted(people.values(), reverse=True):
        if half <= 0:
            break
        half, count = half - number, count + 1
    recent = [i for i in [*told["issues"]["nodes"], *told["pulls"]["nodes"]] if (i["author"] or {}).get("__typename") != "Bot"]
    days = [first_answer(i, now) for i in recent]
    middle = statistics.median(days) if days else None
    card = fetch(f"https://api.securityscorecards.dev/projects/github.com/{repo}")
    badge = next((c["reason"] for c in (card or {}).get("checks", []) if c["name"] == "CII-Best-Practices"), None)
    return {
        "archived": r["isArchived"], "stars": r["stargazerCount"], "run_by": {"Organization": "organisation", "User": "one person"}[r["owner"]["__typename"]],
        "half_of_the_changes_by": count, "changes_of_12_months": sum(people.values()),
        "answer_days": None if middle is None else "no answer yet" if middle >= 1000 else round(middle, 1), "questions_read": len(recent),
        "scorecard": card["score"] if card else None, "best_practices_badge": badge, "security_page": r["isSecurityPolicyEnabled"],
        **tree, "owner": r["owner"]["login"], "help": r["homepageUrl"] or None, "dated": {n: d[:10] for n, d in tags if d},
        "releases": sorted({d[:10] for d in [*(d for _, d in tags), *(x["publishedAt"] for x in r["releases"]["nodes"] if not x["isPrerelease"])] if d}, reverse=True),
    }


def three_numbers(versions):
    """Semantic versions: the newest ten names all have three numbers."""
    return bool(versions) and all(re.search(r"(?<![\d.])\d+\.\d+\.\d+(?![\d.])", v) for v in versions[:10])


def majors(dated):
    """The first release of each of the newest three big versions; below 1.0 the second number counts as the big one."""
    first = {}
    for name, day in dated.items():
        found = re.search(r"(\d+)\.(\d+)", name)
        if found:
            big = (int(found[1]), int(found[2]) if found[1] == "0" else 0)
            first[big] = min(first.get(big, (day, name)), (day, name))
    return [{"version": name, "date": day} for _, (day, name) in sorted(first.items(), reverse=True)[:3]]


def big_tags(repo, newest):
    """The days of the newest three big versions of a program on GitHub, asked by the exact names of their tags."""
    found = re.match(r"(.*?)(\d+)(?:\.(\d+))?", newest)
    if not found:
        return []
    before, first, second = found[1], int(found[2]), int(found[3] or 0)
    names = [[f"{before}{n}.0.0", f"{before}{n}.0", f"{before}{n}"] for n in range(first, max(first - 3, 0), -1)] if first else [[f"{before}0.{n}.0"] for n in range(second, max(second - 3, -1), -1)]
    owner, name = repo.split("/")
    when_made = "target{... on Commit{committedDate} ... on Tag{tagger{date} target{... on Commit{committedDate}}}}"
    asked = " ".join(f'a{i}_{k}:ref(qualifiedName:"refs/tags/{n}"){{name {when_made}}}' for i, group in enumerate(names) for k, n in enumerate(group))
    told = gh("api", "graphql", "-f", f'query={{repository(owner:"{owner}",name:"{name}"){{{asked}}}}}')["data"]["repository"]
    days = [next((t for k in range(3) if (t := told.get(f"a{i}_{k}"))), None) for i in range(len(names))]
    return [{"version": t["name"], "date": (t["target"].get("committedDate") or (t["target"].get("tagger") or {}).get("date") or t["target"]["target"]["committedDate"])[:10]} for t in days if t]


def of_registry(kind, name, source):
    """Release days, points and publisher of a package, and whether its page names the source that we read."""
    def ours(*links):
        return any(f"/{source.lower()}" in str(u).lower() for u in links)

    if kind == "npm":
        info = fetch(f"https://registry.npmjs.org/{name.replace('/', '%2F')}")
        return {"releases": {v: info["time"][v][:10] for v in info["versions"] if re.fullmatch(r"[\d.]+", v)}, "publisher": "npm: " + ", ".join(sorted(m["name"] for m in info["maintainers"])[:5]),
                "names_our_source": ours((info.get("repository") or {}).get("url"))}
    if kind == "pub":
        info, score = fetch(f"https://pub.dev/api/packages/{name}"), fetch(f"https://pub.dev/api/packages/{name}/score")
        tags = score["tags"]
        spec = info["latest"]["pubspec"]
        return {"releases": {v["version"]: v["published"][:10] for v in info["versions"]}, "publisher": (fetch(f"https://pub.dev/api/packages/{name}/publisher") or {}).get("publisherId") or "no publisher that pub.dev has checked",
                "names_our_source": ours(spec.get("repository"), spec.get("homepage"), spec.get("issue_tracker")),
                "points": f"{score['grantedPoints']}/{score['maxPoints']}", "likes": score["likeCount"], "downloads_30_days": score["downloadCount30Days"],
                "favorite": "is:flutter-favorite" in tags, "null_safe": "is:null-safe" in tags, "android": "platform:android" in tags}
    info = fetch(f"https://pypi.org/pypi/{name}/json")
    owned = info.get("ownership") or {}
    who = [owned["organization"]] if owned.get("organization") else sorted({r["user"] for r in owned.get("roles") or []})[:5]
    return {"releases": {v: files[0]["upload_time"][:10] for v, files in info["releases"].items() if files and re.fullmatch(r"[\d.]+", v)},
            "publisher": f"PyPI: {', '.join(who) or '?'}", "names_our_source": ours(*(info["info"].get("project_urls") or {}).values(), info["info"].get("home_page"))}


def fixes(kind, name, releases):
    """The newest 3 known weaknesses: days from the public notice to the release that repairs it (0: repaired before)."""
    found = (fetch("https://api.osv.dev/v1/query", {"package": {"name": name, "ecosystem": {"pub": "Pub", "pypi": "PyPI", "npm": "npm"}[kind]}}) or {}).get("vulns", [])
    own = [v for v in found if v["id"].startswith("GHSA")] or found
    out = []
    for v in sorted(own, key=lambda v: v["published"], reverse=True)[:3]:
        ends = [e["fixed"] for a in v["affected"] if a.get("package", {}).get("name", "").lower() == name.lower() for r in a.get("ranges", []) for e in r["events"] if "fixed" in e]
        days = [(when(releases[e]) - when(v["published"][:10])).days for e in ends if e in releases]
        out.append({"id": v["id"], "notice": v["published"][:10], "days_to_fix": max(0, min(days)) if days else None})
    return out


def brings():
    """package -> how many other packages it brings, from our own lock files."""
    needs = {}
    for block in re.split(r"(?m)^(?=[\w.-]+==)", (ROOT / LOCK).read_text(encoding="utf-8"))[1:]:
        child = block.split("==")[0]
        for parent in re.findall(r"(?m)^    #(?: via)?\s+([\w.-]+)$", block):
            needs.setdefault(parent, set()).add(child)
    for path, one in json.loads((ROOT / NPM_LOCK).read_text(encoding="utf-8"))["packages"].items():
        needs.setdefault(path.rpartition("node_modules/")[2], set()).update(one.get("dependencies", {}))
    told = subprocess.run(["flutter", "pub", "deps", "--json"], cwd=ROOT / APP, capture_output=True, text=True, check=True).stdout
    for one in json.loads(told[told.index("{"):])["packages"]:
        needs.setdefault(one["name"], set()).update(set(one.get("dependencies", [])) - {"flutter"})

    def all_of(name, seen):
        for child in needs.get(name, ()):
            if child not in seen:
                seen.add(child)
                all_of(child, seen)
        return seen

    return {name: len(all_of(name, set()) - {name}) for name in needs}


def step(kind, value):
    return next((5 - n for n, limit in enumerate(STEPS[kind]) if value <= limit), 1)


def marks(facts, hand, day):
    """Every mark that the facts allow; None means that no public page has the fact."""
    g = facts["source"]
    points = [int(x) for x in facts["package"]["points"].split("/")] if facts.get("package", {}).get("points") else None
    page = hand.get("help") or g.get("help")
    docs = 5 if g["example"] and page else 3 if g["example"] or page else 1
    quality = {3: 5, 2: 4, 1: 2, 0: 1}[g["tests"] + g["automatic_checks"] + g["change_list"]]
    people = {0: 1, 1: 2 if g["run_by"] == "one person" else 3, 2: 4}.get(g["half_of_the_changes_by"], 5)
    card, answer = g["scorecard"], g["answer_days"]
    return {
        "fit": hand["fit"], "docs": max(1, docs - 1) if points and points[0] < 0.8 * points[1] else docs, "quality": quality,
        "answers": None if answer is None or hand.get("elsewhere") else 1 if isinstance(answer, str) else step("answers", answer),
        "security": None if card is None else 5 if card >= 7 else 4 if card >= 6 else 3 if card >= 5 else 2 if card >= 4 else 1,
        "people": people, "rhythm": step("rhythm", (when(day) - when(facts["newest_release"])).days) if facts["newest_release"] else None,
        "size": None if facts["brings"] is None else step("size", facts["brings"]), "exit": step("exit", hand["exit_days"]), "known": hand["known"],
    }


def one(part, hand, small, now):
    source = {"page": f"https://github.com/{hand['source']}", **of_github(hand["source"], now)}
    source["run_by"] = hand.get("run_by") or source["run_by"]
    out = {"name": part["name"], "version": part["version"], "scope": part["scope"], "source": source}
    kind = {"PyPI": "pypi", "pub.dev": "pub", "npm": "npm"}.get(part["registry"])
    out["registry"] = part["registry"]
    dates, named = source.pop("releases"), source.pop("dated")
    if kind:
        out["package"] = of_registry(kind, part["name"], hand["source"])
        dated = out["package"].pop("releases")
        dates = sorted((d for v, d in dated.items() if re.fullmatch(r"[\d.]+", v)), reverse=True)
        named = {v: d for v, d in sorted(dated.items(), key=lambda x: x[1], reverse=True) if re.fullmatch(r"[\d.]+", v)}
        out["package"]["weaknesses"] = fixes(kind, part["name"], dated)
    out["newest_release"] = dates[0] if dates else None
    out["newest_version"], out["three_numbers"], out["majors"] = next(iter(named), None), three_numbers(list(named)), majors(named) if kind else big_tags(hand["source"], next(iter(named), ""))
    out["releases_in_24_months"] = sum((now - when(d + "T00:00:00Z")).days <= 730 for d in dates)
    out["brings"] = small.get(part["name"], 0 if kind else None)
    if hand.get("support_page"):
        lines = fetch(f"https://endoflife.date/api/{hand['support_page']}.json")
        out["support"] = until(hand["support_page"], part["version"], lines)
        out["majors"] = [{"version": str(x["cycle"]), "date": x["releaseDate"]} for x in lines[:3]]
    out["marks"] = marks(out, hand, now.date().isoformat())
    return out


def upkeep(row, own):
    """What the register says about new versions: how often, until when repaired, and the work of the last big steps."""
    days = round(730 / row["releases_in_24_months"]) if row["releases_in_24_months"] else None
    return {"rhythm": f"{row['releases_in_24_months']} releases in 24 months" + (f", about one in {days} days" if days else ""),
            "support": row.get("support") or "the makers name no end day; repairs come with the newest version",
            "last_big_versions": [{**one, "our_work": own.get(one["version"], "none: it was there before we began")} for one in row["majors"]] or "its numbers show no big step"}


def our_work(changes, name):
    """version -> the hours we needed for a big step, from the record of changes."""
    return {c["to"]: f"{c['hours']} hours" for c in changes["changes"] if c["package"] == name and c["kind"] == "raised" and c.get("hours") is not None}


def until(slug, version, lines):
    """The last day of repairs, from endoflife.date."""
    found = max((x for x in lines if f"{version}.".startswith(f"{x['cycle']}.")), key=lambda x: len(str(x["cycle"])), default=None)
    end = found and found.get("eol")
    return None if found is None else f"until {end} (https://endoflife.date/{slug})" if isinstance(end, str) else f"{'ended' if end else 'repaired now, no end day'} (https://endoflife.date/{slug})"


def bad(row):
    """The bad marks, and a part that its makers have closed."""
    return [k for k, v in row["marks"].items() if v is not None and v <= BAD] + (["closed by its makers"] if row["source"]["archived"] else [])


def page_gaps(parts, hand):
    """Each part of the app says what it offers on a page, for the version in use, or why it draws nothing."""
    drawn, silent = hand["on_the_page"], hand["draws_nothing"]
    in_app = {i for i, c in parts.items() if c["scope"] == "app"}
    out = [f"{i} {parts[i]['name']}: neither in on_the_page nor in draws_nothing of {HAND}" for i in sorted(in_app - {*drawn, *silent})]
    out += [f"{i}: is no part of the app, and {HAND} says what it draws" for i in sorted({*drawn, *silent} - in_app)]
    out += [f"{i}: draws something and draws nothing" for i in sorted({*drawn} & {*silent})]
    out += [f"{i}: no reason why it draws nothing" for i, why in silent.items() if not why.strip()]
    for i, told in drawn.items():
        out += [f"{i}: {k} is empty" for k in ON_A_PAGE if not str(told.get(k) or "").strip()]
        out += [] if told.get("sources") else [f"{i}: no source"]
        out += [] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(told.get("read_on"))) else [f"{i}: no day of the reading"]
        if i in parts and told.get("version") != parts[i]["version"]:
            out.append(f"{i} {parts[i]['name']}: on_the_page was read for {told.get('version')}, we use {parts[i]['version']}")
    return out


def problems(register, hand, given, changes=None):
    changes = changes or load(CHANGES)
    out, parts = [], {c["id"]: c for c in register["components"]}
    for i, c in parts.items():
        if i in hand["without_marks"]:
            out += [f"{i}: has marks and a reason for none"] if i in hand["parts"] else []
        elif i not in hand["parts"] or i not in given["parts"]:
            out.append(f"{i} {c['name']}: no marks; fill {HAND} and run tools/stack/gen_library_marks.py")
        elif given["parts"][i]["version"] != c["version"]:
            out.append(f"{i} {c['name']}: the marks are for {given['parts'][i]['version']}, we use {c['version']}")
    out += [f"{i}: is not in the register" for i in {*hand["parts"], *hand["without_marks"], *given["parts"]} - parts.keys()]
    out += page_gaps(parts, hand)
    for i, row in given["parts"].items():
        mine = hand["parts"].get(i)
        if not mine or i not in parts:
            continue
        if parts[i].get("upkeep") != upkeep(row, our_work(changes, row["name"])):
            out.append(f"{i} {row['name']}: the register has no or old lines on its new versions; run tools/stack/gen_library_marks.py")
        if row["marks"] != marks(row, mine, given["read_on"]):
            out.append(f"{i} {row['name']}: the marks do not fit the facts and limits")
        if bad(row) and len(str(mine.get("risk") or "")) < 20:
            out.append(f"{i} {row['name']}: bad marks for {', '.join(bad(row))}, and no line \"risk\"")
        out += [f"{i} {row['name']}: {k} is empty" for k in ("job", "unsafe", "tools") if not str(mine.get(k) or "").strip()]
    return out


def main(argv):
    register, hand = load(REGISTER), load(HAND)
    if argv != ["--check"]:
        now, small = datetime.now(UTC), brings()
        parts = [c for c in register["components"] if c["id"] in hand["parts"]]
        with ThreadPoolExecutor(10) as pool:
            rows = list(pool.map(lambda c: one(c, hand["parts"][c["id"]], small, now), parts))
        text = {"id": "library-marks", "generated_by": "tools/stack/gen_library_marks.py", "read_on": now.date().isoformat(), "limits": LIMITS,
                "parts": {c["id"]: row for c, row in zip(parts, rows, strict=True)}}
        (ROOT / OUT).write_text(json.dumps(text, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        for c in parts:
            c["upkeep"] = upkeep(text["parts"][c["id"]], our_work(load(CHANGES), c["name"]))
        (ROOT / REGISTER).write_text(json.dumps(register, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    given = load(OUT)
    found = problems(register, hand, given)
    print(*found, sep="\n", end="\n" if found else "")
    if argv != ["--check"]:
        for i, row in given["parts"].items():
            print(i, row["name"], "BAD " + ", ".join(bad(row)) if bad(row) else "good")
    print(f"library marks: {len(given['parts'])} parts, {sum(bool(bad(r)) for r in given['parts'].values())} with a bad mark, {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
