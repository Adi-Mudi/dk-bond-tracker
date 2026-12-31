"""Supply chain rules that a pull request must keep (docs/security/supply-chain.json).

Offline, on every pull request (make check):
  actions    every GitHub action is pinned by its full commit and listed in the record
  secrets    every secret name used by a workflow or a settings file is in docs/security/secrets.json
  sources    packages come only from the allowed registries (pub.dev, PyPI, Google Maven, Maven Central,
             the Gradle plugin portal; Flet's index pypi.flet.dev only for the Android Python lock)
  imports    code imports only declared packages; a declared package is imported, is a tool, or has a
             written first-use date that has not passed
  installs   Python packages install only as ready-made wheels and by checksum, npm tools without install scripts
  waivers    no waiver is expired or longer than 90 days
  support    no register component is past its end of support
  duplicates no package in two major versions unless listed with a reason
Online, daily (--online [--given-up FILE]): each part that its makers gave up has its own open issue (given_up.py;
FILE is the list for the job that opens and closes them). No version of a Python package in use is yanked. A package in
the app or named by us without a release for 12 months or with one maker alone has its open issue (replacement_issues);
a second person who does the maker's work counts as a second maker (second_people, second_person.py).
The tools of the stack register (docs/stack/stack-register.json) are asked the same, and for a known weakness of the
version we use, in the makers' own list and in OSV by the commit of that version.
"""

import ast
import datetime
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ask_web
import given_up
import second_person

ROOT = Path(__file__).resolve().parents[2]
TODAY = datetime.date.fromisoformat(
    os.environ.get("DKBT_TODAY") or datetime.datetime.now(datetime.UTC).date().isoformat()
)
REGISTRIES = {
    "pub.dev",
    "PyPI",
    "npm",
    "Google Maven",
    "Maven Central",
    "Gradle plugin portal",
    "Gradle distribution server",
    "Android SDK repository",
    "Google Fonts",
    "Flet package index",
    "GitHub",
    "none",
}


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def record():
    return json.loads(text("docs/security/supply-chain.json"))


def workflows():
    return sorted((ROOT / ".github/workflows").glob("*.yml"))


def check_actions(rec):
    listed = {a["uses"] for a in rec["actions"]}
    out, used = [], set()
    for f in workflows():
        body = f.read_text(encoding="utf-8")
        for m in re.finditer(r"(?m)^\s*-?\s*uses:\s*['\"]?([^\s'\"#]+)", body):
            if m.group(1).startswith("./"):
                continue  # an action of this repository, reviewed with it
            if m.group(1).startswith("docker://") or "@" not in m.group(1):
                out.append(f"{f.name}: {m.group(1)} is not an action pinned by a full commit")
        for m in re.finditer(r"uses: ([^\s@]+)@(\S+)(?: # (v\S+))?", body):
            name, ref, tag = m.groups()
            used.add(f"{name}@{ref}")
            if not re.fullmatch(r"[0-9a-f]{40}", ref) or not tag:
                out.append(f"{f.name}: {name}@{ref} is not pinned by a full commit with its version comment")
            elif f"{name}@{ref}" not in listed:
                out.append(f"{f.name}: {name}@{ref} ({tag}) is not listed in docs/security/supply-chain.json actions")
    out += [f"supply-chain.json lists {u}, which no workflow uses" for u in sorted(listed - used)]
    return out


def check_secrets(_rec):
    inv = json.loads(text("docs/security/secrets.json"))
    names = {n.strip() for s in inv["secrets"] for n in s["name"].split(",")}
    out = [
        f"secrets.json: '{s['name']}' has no {k}" for s in inv["secrets"] for k in ("owner", "rotation") if not s.get(k)
    ]
    used = {}
    out += [
        f".github/workflows/{f.name}: 'secrets: inherit' hands every secret on; name each one"
        for f in workflows()
        if re.search(r"(?m)^\s*secrets:\s*inherit\b", f.read_text(encoding="utf-8"))
    ]
    for f in workflows():
        for n in re.findall(r"secrets(?:\.|\[\s*['\"])([A-Za-z0-9_]+)", f.read_text(encoding="utf-8")):
            used.setdefault(n, f".github/workflows/{f.name}")
    for n in re.findall(r"(?m)^([A-Z][A-Z0-9_]+)=", text(".env.example")):
        used.setdefault(n, ".env.example")
    settings = json.loads(text("design/backend/settings.json"))
    for s in settings.get("settings", []):
        if s.get("secret"):
            used.setdefault(s["name"], "design/backend/settings.json")
    out += [
        f"{where}: secret {n} is not in docs/security/secrets.json"
        for n, where in sorted(used.items())
        if n not in names
    ]
    return out


def check_sources(_rec):
    out = []
    lock = text("apps/frontend/pubspec.lock")
    for name, body in re.findall(r"(?ms)^  (\w+):\n(.*?)(?=^  \w+:|^sdks:)", lock):
        src = re.search(r"source: (\w+)", body).group(1)
        if src == "hosted" and 'url: "https://pub.dev"' not in body:
            out.append(f"pubspec.lock: {name} comes from another host")
        elif src not in ("hosted", "sdk"):
            out.append(f"pubspec.lock: {name} comes from source '{src}' (only pub.dev or the Flutter SDK)")
    for f in (
        "requirements.txt",
        "requirements-dev.txt",
        "requirements.lock",
        "requirements-dev.lock",
        "requirements-android.lock",
        "constraints-android.txt",
    ):
        for line in text(f"apps/backend/{f}").splitlines():
            allowed = f == "requirements-android.lock" and line == FLET_LINE
            if not allowed and re.match(
                r"#?\s*(-i|--index-url|--extra-index-url|-f|--find-links|--trusted-host)\b|.*(git\+|https?://|file:)",
                line,
            ):
                out.append(f"apps/backend/{f}: '{line.strip()}' names another package source than PyPI")
    for f in (
        "apps/frontend/android/build.gradle.kts",
        "apps/frontend/android/settings.gradle.kts",
        "apps/frontend/android/app/build.gradle.kts",
    ):
        for block in re.findall(r"(?s)repositories\s*\{(.*?)\}", text(f)):
            for entry in [e.strip() for e in block.splitlines() if e.strip()]:
                if entry not in ("google()", "mavenCentral()", "gradlePluginPortal()"):
                    out.append(f"{f}: repository '{entry}' is not allowed (google, mavenCentral, gradlePluginPortal)")
    reg = json.loads(text("docs/stack/stack-register.json"))
    types = {"framework", "library", "plugin", "tool", "sdk", "runtime", "toolchain", "setting", "font", "service"}
    out += [
        f"stack-register {c['id']} {c['name']}: type '{c.get('type')}' is not one of {sorted(types)}"
        for c in json.loads(text("docs/stack/stack-register.json"))["components"]
        if c.get("type") not in types
    ]
    out += [
        f"stack-register {c['id']} {c['name']}: registry '{c.get('registry')}' is not one of the allowed registries"
        for c in reg["components"]
        if c.get("registry") not in REGISTRIES
    ]
    return out


FLET_LINE = "#   --extra-index-url https://pypi.flet.dev --index-strategy unsafe-best-match --no-header --no-annotate"
PY_NAMES = {
    "yaml": "pyyaml",
    "pytest_cov": "pytest-cov",
}


def py_imports(folder):
    found = set()
    for f in (ROOT / folder).rglob("*.py"):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):  # every form: import a, b / from a import b
            if isinstance(node, ast.Import):
                found |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                found.add(node.module.split(".")[0])
    local = {p.stem for p in (ROOT / "apps/backend").rglob("*.py")} | {
        p.name for p in (ROOT / "apps/backend").rglob("*") if p.is_dir()
    }
    local |= {"backend"} | {
        p.stem for p in (ROOT / "tools/db-changelog").glob("*.py")
    }  # the package itself; the migration tool on the path
    return {
        PY_NAMES.get(n, n).lower().replace("_", "-")
        for n in found - set(sys.stdlib_module_names) - local - {"__future__"}
    }


def pins(rel):
    return {m.lower() for m in re.findall(r"(?m)^([A-Za-z0-9_.-]+)==", text(rel))}


def dart_imports(folder):
    found = set()
    for f in (ROOT / folder).rglob("*.dart"):
        found |= set(re.findall(r"""(?:import|export)\s+['"]package:(\w+)/""", f.read_text(encoding="utf-8")))
    return found - {"app"}


def pub_section(name):
    m = re.search(rf"(?ms)^{name}:\n(.*?)(?=^\S)", text("apps/frontend/pubspec.yaml") + "\nend:\n")
    return set(re.findall(r"(?m)^  (\w+):", m.group(1))) if m else set()


def check_imports(rec):
    out = []
    run, dev = pins("apps/backend/requirements.txt"), pins("apps/backend/requirements-dev.txt")
    src, tests = py_imports("apps/backend/src"), py_imports("apps/backend/tests")
    out += [f"apps/backend/src imports {n}, which requirements.txt does not declare" for n in sorted(src - run)]
    out += [f"apps/backend/tests import {n}, which no requirements file declares" for n in sorted(tests - run - dev)]
    deps, devdeps = pub_section("dependencies"), pub_section("dev_dependencies")
    lib, test = dart_imports("apps/frontend/lib"), dart_imports("apps/frontend/test")
    test |= dart_imports("apps/frontend/integration_test")
    out += [
        f"apps/frontend/lib imports {n}, which pubspec.yaml dependencies do not declare" for n in sorted(lib - deps)
    ]
    out += [
        f"apps/frontend/test imports {n}, which pubspec.yaml does not declare" for n in sorted(test - deps - devdeps)
    ]
    tools = set(rec["imports"]["tools"])
    waiting = {w["package"]: w for w in rec["imports"]["not_imported_yet"]}
    for name, w in waiting.items():
        if datetime.date.fromisoformat(w["by"]) < TODAY:
            out.append(f"{name}: its first use was due {w['by']} ({w['step']}); use it or remove it")
    unused = (
        (run - src - tests) | (dev - src - tests) | (deps - lib - {"flutter"}) | (devdeps - test - {"flutter_test"})
    )
    out += [
        f"{n} is declared but never imported; remove it, or list it as a tool or with a first-use date"
        for n in sorted(unused - tools - set(waiting))
    ]
    out += [
        f"supply-chain.json imports lists {n}, which is imported now or not declared"
        for n in sorted((tools | set(waiting)) - unused)
    ]
    return out


def check_installs(_rec):
    """Python packages are installed only from ready-made wheels, by checksum: no package runs its own build code."""
    out = []
    files = [*workflows(), ROOT / "Makefile", *sorted((ROOT / "config/scripts").glob("*.sh"))]
    files += sorted((ROOT / ".devcontainer").glob("*.json"))
    for f in files:
        joined = re.sub(r"\\\n\s*", " ", f.read_text(encoding="utf-8"))  # a command over several lines is one command
        for line in joined.splitlines():
            if (
                re.search(r"\b(npx\s+[-@\w]|npm\s+(install|ci|exec)\b)", line)
                and "npm_config_ignore_scripts=true" not in line
            ):
                out.append(f"{f.name}: '{line.strip()}' must set npm_config_ignore_scripts=true (no install scripts)")
            if line.lstrip().startswith("#") or not re.search(r"\bpip3?\s+(install|sync|download)\b", line):
                continue
            if not re.search(r"--only-binary[= ]['\"]?:all:", line) or "--require-hashes" not in line:
                out.append(f"{f.name}: '{line.strip()}' must use --only-binary :all: and --require-hashes")
            if re.search(
                r"(\s-i\s|--index-url|--extra-index-url|--find-links|\s-f\s|--trusted-host|git\+|https?://)", line
            ):
                out.append(f"{f.name}: '{line.strip()}' names another package source than PyPI")
            if "--no-binary" in line:
                out.append(f"{f.name}: '{line.strip()}' must not use --no-binary (source builds run code)")
    return out


def check_waivers(rec):
    out = []
    for w in rec["waivers"]["list"]:
        start, end = datetime.date.fromisoformat(w["opened"]), datetime.date.fromisoformat(w["expires"])
        missing = [k for k in ("finding", "reason", "protection", "owner") if not w.get(k)]
        if missing:
            out.append(f"waiver {w.get('finding')}: no {', '.join(missing)}")
        if end < TODAY:
            out.append(
                f"waiver {w['finding']} expired on {w['expires']}: repair the finding or renew the waiver with a reason"
            )
        if (end - start).days > 90:
            out.append(f"waiver {w['finding']} runs {(end - start).days} days; at most 90")
    return out


def named_parts():
    """The Python packages that we name ourselves."""
    return pins("apps/backend/requirements.txt") | pins("apps/backend/requirements-dev.txt")


def check_second_people(rec):
    return second_person.gaps(rec.get("second_people", []), named_parts(), TODAY)


def check_support(_rec):
    out = []
    for c in json.loads(text("docs/stack/stack-register.json"))["components"]:
        end = c.get("support_end")
        end = end.get("date") if isinstance(end, dict) else end
        if end and datetime.date.fromisoformat(end) < TODAY:
            out.append(
                f"{c['id']} {c['name']} {c['version']}: support ended {end}; replace it or record its replacement date"
            )
    return out


LOCKS = {
    "apps/frontend/android/app/gradle.lockfile": r"(?m)^([^:#\s]+:[^:]+):([^=]+)=",
    "apps/frontend/pubspec.lock": r'(?m)^  (\w+):\n(?:    .*\n)*?    version: "([^"]+)"',
    "apps/backend/requirements.lock": r"(?m)^([A-Za-z0-9_.-]+)==(\S+)",
    "apps/backend/requirements-dev.lock": r"(?m)^([A-Za-z0-9_.-]+)==(\S+)",
    "apps/backend/requirements-android.lock": r"(?m)^([A-Za-z0-9_.-]+)==(\S+)",
}


def check_duplicates(rec):
    allowed = {d["package"] for d in rec["duplicate_versions"]["allowed"]}
    out = []
    for rel, pattern in LOCKS.items():
        seen = {}
        for name, version in re.findall(pattern, text(rel)):
            seen.setdefault(name.lower(), set()).add(version.split(".")[0])
        out += [
            f"{rel}: {p} in major versions {sorted(v)} without a reason in supply-chain.json"
            for p, v in sorted(seen.items())
            if len(v) > 1 and p not in allowed
        ]
    return out


def get_json(url, headers=None, data=None):
    page = ask_web.get(url, headers, data)
    return None if page is None else json.loads(page)


class Web:
    """What given_up.py may ask: the registries and GitHub."""

    json = staticmethod(get_json)

    @staticmethod
    def text(url):
        page = ask_web.get(url)
        return None if page is None else page.decode("utf-8")

    @staticmethod
    def github(query):
        """gh ends with an error when one of the projects is gone, but the page still names all others."""
        for _ in range(3):
            call = ["gh", "api", "graphql", "-f", f"query={query}"]
            res = subprocess.run(call, capture_output=True, text=True, check=False)
            if res.stdout.startswith('{"data"'):
                return json.loads(res.stdout)
            time.sleep(5)
        return None


def each(task, items):
    """(item, answer) of every item in its order; ten questions at a time."""
    items = list(items)
    with ThreadPoolExecutor(10) as pool:
        return zip(items, list(pool.map(task, items)), strict=True)


def issue_is_open(number):
    res = subprocess.run(
        ["gh", "issue", "view", str(number), "--json", "state", "--jq", ".state"],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode == 0 and res.stdout.strip() == "OPEN"


def without_release(released, rec, reasons=None):
    """Parts whose last release is older than 12 months, or with another reason, that no open issue watches."""
    issues, reasons = {one["package"]: one["issue"] for one in rec["replacement_issues"]}, reasons or {}
    limit = (TODAY - datetime.timedelta(days=365)).isoformat()
    out = []
    for name, day in sorted(released.items()):
        old = day is None or day < limit
        why = [one for one in (f"last release {day or 'not found'}" * old, reasons.get(name)) if one]
        if why and not (name in issues and issue_is_open(issues[name])):
            out.append(f"{name}: {' and '.join(why)}, and no open issue says how it is replaced")
        elif not why and name in issues:
            out.append(f"{name}: released {day} again; take it out of supply-chain.json replacement_issues")
    return out


def upkeep():
    """Every package we name or that stands in the app: the day of its last release, and why it may be left alone some day."""
    own = {"flutter", "flutter_localizations", "flutter_test", "integration_test"}  # parts of the Flutter SDK
    in_the_app = re.findall(r"(?m)^([A-Za-z0-9_.-]+)==", text("apps/backend/requirements-android.lock"))
    engine = {*in_the_app, *pins("apps/backend/requirements.txt"), *pins("apps/backend/requirements-dev.txt")}
    app = {*hosted(), *pub_section("dependencies"), *pub_section("dev_dependencies")} - own
    days, reasons = {}, {}

    def of_the_app(name):
        info = get_json(f"https://pub.dev/api/packages/{name}") or {}
        maker = (get_json(f"https://pub.dev/api/packages/{name}/publisher") or {}).get("publisherId")
        return info.get("latest", {}).get("published", "")[:10] or None, bool(maker)

    def of_the_engine(name):
        info = get_json(f"https://pypi.org/pypi/{name}/json") or {}
        known = info.get("ownership") or {}
        makers = bool(known.get("organization")) or len({one["user"] for one in known.get("roles") or []}) > 1
        return max((one["upload_time"][:10] for one in info.get("urls") or []), default=None), makers

    for name, (day, makers) in [*each(of_the_app, sorted(app)), *each(of_the_engine, sorted(engine))]:
        days[name] = day
        if not makers:
            reasons[name] = "one maker alone"
    return days, reasons


def left_by_makers(rec, page):
    """Every part that was given up, each with its own open issue; page is the list for the job that writes them."""
    actions = {"/".join(one["uses"].split("@")[0].split("/")[:2]) for one in rec["actions"]}
    parts = given_up.ours(text, hosted(), actions, [(name, repo) for name, _, repo, *_ in tools()])
    given, unread = given_up.ask(parts, Web, each)
    if page:
        Path(page).write_text(given_up.lines(given, unread), encoding="utf-8")
    listed = ["gh", "issue", "list", "--state", "open", "--limit", "10000", "--json", "title", "--jq", ".[].title"]
    res = subprocess.run(listed, capture_output=True, text=True, check=False)
    if res.returncode:
        return ["the open issues cannot be read, so nobody knows if each given up part has its own"]
    return given_up.gaps(given, unread, set(res.stdout.splitlines()))


def hosted():
    parts = re.findall(r"(?ms)^  (\w+):\n(.*?)(?=^  \w+:|^sdks:)", text("apps/frontend/pubspec.lock"))
    return {name for name, body in parts if "source: hosted" in body}


def tools():
    """The parts of the register that come from no list of packages: (name, version, GitHub project, registry)."""
    hand = json.loads(text("docs/stack/library-judgements.json"))["parts"]
    for one in json.loads(text("docs/stack/stack-register.json"))["components"]:
        if one["registry"] not in ("PyPI", "pub.dev") and one["id"] in hand:
            part = hand[one["id"]]
            repo = part.get("versions", part["source"])
            yield one["name"], exact(one["version"], part.get("exact")), repo, one["registry"], part


def exact(version, place):
    """The whole number of the version; the register keeps only the line (3.13) of some, a file of ours the rest."""
    return re.search(place["pattern"], text(place["file"]))[1] if place else version


def osv(question):
    body = json.dumps(question).encode()
    return get_json("https://api.osv.dev/v1/query", data=body) or {}


def published(tool, commit):
    """Known weaknesses of exactly this source, by the commit of its version (OSV reads CVE, GHSA and the makers' own lists)."""
    name, version, _, _, part = tool
    questions = [{"commit": commit}] if commit else []
    questions += [{"package": one, "version": version} for one in part.get("osv", [])]
    found = {}
    for one in (weak for question in questions for weak in osv(question).get("vulns", [])):
        if (one.get("database_specific") or {}).get("severity") != "LOW":
            found[one["id"]] = {one["id"], *one.get("aliases", [])}
    return found


def newest_gap(tool):
    """A part whose makers publish no list of weaknesses: each new number of its line is read by a person."""
    name, version, _, _, part = tool
    if not (where := part.get("newest")):
        return []
    told = json.dumps(ask_github(f"repos/{where['repo']}/releases/latest", "--jq", "{tag_name}"))
    newest = re.search(where["pattern"], told)
    if not newest:
        return [f"{name}: its page of new versions cannot be read, so not checked"]
    return [] if newest[1] == version else [f"{name}: {newest[1]} is out, we use {version}; read what it repairs"]


def numbers(version):
    return [int(n) for n in re.findall(r"\d+", version)][:4]


def side(ours, limit):
    """-1, 0 or 1: our version against a limit. None: ours is too short to say, like 21 against 21.0.4."""
    for mine, one in zip(ours, limit, strict=False):
        if mine != one:
            return 1 if mine > one else -1
    if len(ours) < len(limit):
        return None
    return 1 if any(ours[len(limit) :]) else 0


IS_TRUE = {
    "<": lambda n: n < 0,
    "<=": lambda n: n <= 0,
    ">": lambda n: n > 0,
    ">=": lambda n: n >= 0,
    "=": lambda n: n == 0,
}


def touches(version, span):
    """Is this version inside a span like ">= 5.3, <= 8.14.8", "< 2 || >= 3, < 4" or "3.6.14.1-3.41.2.1"?
    None: the words are not understood, or our version is too short; then a person reads the warning."""
    answers = [inside(numbers(version), part) for part in span.split("||")]
    return True if True in answers else None if None in answers else False


def inside(ours, span):
    if two := re.fullmatch(r"\s*v?([\d.]+)\s*-\s*v?([\d.]+)\s*", span):
        limits = [(">=", two[1]), ("<=", two[2])]
    else:
        limits = re.findall(r"(<=|>=|<|>|=)\s*v?(\d[\w.]*)", span)
    sides = [(sign, side(ours, numbers(limit))) for sign, limit in limits]
    answers = [None if n is None else IS_TRUE[sign](n) for sign, n in sides]
    return False if False in answers else None if None in answers or not answers else True


NEWEST = """query($o:String!,$n:String!,$a:String!,$b:String!){repository(owner:$o,name:$n){
 releases(first:1,orderBy:{field:CREATED_AT,direction:DESC}){nodes{publishedAt}}
 refs(refPrefix:"refs/tags/",first:1,orderBy:{field:TAG_COMMIT_DATE,direction:DESC}){nodes{target{
  ... on Commit{committedDate} ... on Tag{tagger{date}}}}}
 a:object(expression:$a){oid} b:object(expression:$b){oid}}}"""


def ask_github(*args):
    for _ in range(3):
        res = subprocess.run(["gh", "api", *args], capture_output=True, text=True, check=False)
        if not res.returncode:
            return json.loads(res.stdout)
        time.sleep(5)
    return None


def tool_state(tool):
    """What GitHub and npm say about one tool: (name, last release, weaknesses, notes)."""
    name, version, repo, _, part = tool
    owner, project = repo.split("/")
    named = part.get("tags", {}).get(version) or (part["tag"].format(version) if "tag" in part else None)
    tags = [named] * 2 if named else [f"v{version.removeprefix('v')}", version]
    asked = ("-f", f"o={owner}", "-f", f"n={project}", "-f", f"a={tags[0]}^{{commit}}", "-f", f"b={tags[1]}^{{commit}}")
    told = ask_github("graphql", "-f", f"query={NEWEST}", *asked)
    known = ask_github(f"repos/{repo}/security-advisories?state=published&per_page=100")
    if told is None or known is None:
        return name, None, [], [f"{name}: {repo} cannot be read, so not checked"]
    r = told["data"]["repository"]
    commit = (r.get("a") or r.get("b") or {}).get("oid")
    notes, weak = newest_gap(tool), []
    if not commit:
        notes.append(f"{name}: {repo} has no version {version}, so its weaknesses cannot be looked up; name its tag")
    listed = published(tool, commit)
    dates = [n["publishedAt"] for n in r["releases"]["nodes"]]
    for tag in r["refs"]["nodes"]:
        dates.append(tag["target"].get("committedDate") or (tag["target"].get("tagger") or {}).get("date"))
    for one in known:
        if one["severity"] not in ("high", "critical"):
            continue
        found = one["vulnerabilities"] or []
        own = [v for v in found if (v.get("package") or {}).get("name", "").lower() == name.lower()]
        spans = [v.get("vulnerable_version_range") or "" for v in own or found]
        answers = [touches(version, span) for span in spans]
        if True in answers:
            weak.append(one["ghsa_id"])
        elif not answers or None in answers:
            notes.append(
                f"{name}: {one['ghsa_id']} names no versions that can be compared ({', '.join(spans) or 'none'}); read it"
            )
    weak += [one for one, names in sorted(listed.items()) if not names & set(weak)]
    return name, max((d[:10] for d in dates if d), default=None), weak, notes


def tool_gaps(states, rec):
    """An old tool needs its open issue; a weakness needs a waiver (docs/security/supply-chain.json)."""
    waived = {w["finding"] for w in rec["waivers"]["list"]} | {r["finding"] for r in rec["advisories_read"]}
    out = without_release({s[0]: s[1] for s in states}, rec | {"replacement_issues": rec["replacement_issues"]})
    for name, _, weak, notes in states:
        out += [f"{name}: known weakness {one} in the version we use" for one in weak if one not in waived]
        out += [note for note in notes if not any(one in note for one in waived)]
    return out


def withdrawn():
    """Every Python package of the locks whose version its makers took back."""
    pinned, out = set(), []
    for rel in (
        "apps/backend/requirements.lock",
        "apps/backend/requirements-dev.lock",
        "apps/backend/requirements-android.lock",
    ):
        pinned |= set(re.findall(r"(?m)^([A-Za-z0-9_.-]+)==(\S+)", text(rel)))
    # every Python package in the locks
    for (name, version), info in each(
        lambda one: get_json(f"https://pypi.org/pypi/{one[0]}/{one[1]}/json"), sorted(pinned)
    ):
        if info is None:
            continue  # an Android wheel only on Flet's index (requirements-android.lock), which has no such data
        if info["info"].get("yanked"):
            out.append(f"PyPI: {name} {version} is yanked: {info['info'].get('yanked_reason')}")
    return out


def upkeep_gaps(rec):
    days, reasons = upkeep()
    for name in second_person.counted(rec.get("second_people", []), named_parts(), TODAY):
        reasons.pop(name, None)
    states = [state for _, state in each(tool_state, tools())]
    known = days.keys() | {state[0] for state in states}
    gone = [
        f"{one['package']} is used no more: take it out of supply-chain.json replacement_issues"
        for one in rec["replacement_issues"]
        if one["package"] not in known
    ]
    return without_release(days, rec, reasons) + tool_gaps(states, rec) + gone


def check_online(rec, page=None):
    """Three searches; one that gets no answer is a problem of its own and does not stop the others."""
    out = []
    for what, search in (
        ("parts given up by their makers", lambda: left_by_makers(rec, page)),
        ("old parts and weak tools", lambda: upkeep_gaps(rec)),
        ("withdrawn Python packages", withdrawn),
        (
            "second people",
            lambda: (
                check_second_people(rec)
                or second_person.untrue(
                    rec.get("second_people", []),
                    ask_github,
                    lambda name: get_json(f"https://pypi.org/pypi/{name}/json"),
                )
            ),
        ),
    ):
        try:
            out += search()
        except ask_web.Refused as problem:
            out.append(f"{what}: {problem}, so not checked to the end")
    return out


CHECKS = {
    "actions": check_actions,
    "secrets": check_secrets,
    "sources": check_sources,
    "imports": check_imports,
    "installs": check_installs,
    "waivers": check_waivers,
    "support": check_support,
    "second people": check_second_people,
    "duplicates": check_duplicates,
}


def main(argv):
    rec = record()
    page = argv[argv.index("--given-up") + 1] if "--given-up" in argv else None
    checks = {"online": lambda one: check_online(one, page)} if "--online" in argv else CHECKS
    problems = [f"{k}: {p}" for k, f in checks.items() for p in f(rec)]
    for p in problems:
        print("ERROR", p)
    print(f"supply chain: {len(checks)} check(s), {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
