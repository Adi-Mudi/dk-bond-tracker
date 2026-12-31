"""Which parts did their makers give up? Asked anew each day at the registries, never read from our own lock files.

Used by check_supply_chain.py --online. A part is given up when its makers say so:
  pub.dev  the package is discontinued
  PyPI     the project is archived, deprecated or in quarantine, or marked inactive
  npm      a version we use, or the newest one, is deprecated
  Gradle   the plugin or Android library moved to another name
  all      the makers' own short description says so (deprecated, discontinued, no longer maintained, end of life), or
           the GitHub project it comes from is archived or gone, also for the actions and the tools of the stack register
Our lock files only say which parts we use. Each part that is given up has its own issue, "Replace: PART"; the job
replacement-issue of weekly.yml opens it, never twice, and closes it when the part is used no more.
"""

import json
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/stack"))
import part_lists

TITLE = "Replace: "
LOCKS = ("requirements.lock", "requirements-dev.lock", "requirements-android.lock")
GRADLE = "apps/frontend/android"
BUILD_FILES = ("gradle/libs.versions.toml", "settings.gradle.kts", "build.gradle.kts", "app/build.gradle.kts")
MAVEN = (
    "https://dl.google.com/dl/android/maven2",
    "https://repo.maven.apache.org/maven2",
    "https://plugins.gradle.org/m2",
)
GONE = r"(?:deprecated|discontinued|archived|abandoned|obsolete|retired|unmaintained)"
LEFT = re.compile(  # the makers speak of the part itself; a part that is only named "deprecated" or reads archived files is fine
    rf"^\W*{GONE}\s*(?:$|[\]):;.,!-]|in favou?r|use\b|please\b|since\b)"
    rf"|[\[(]{GONE}[\])]"
    rf"|\b(?:is|are|was|been|being|now)\s+(?:\w+ly\s+|now\s+)?{GONE}\b"
    r"|\b(?:no longer|not)\s+(?:being\s+|actively\s+)*(?:maintained|supported|developed)\b"
    r"|\bunmaintained\b|\bend[- ]of[- ]life\b",
    re.IGNORECASE,
)
PROJECT = re.compile(r"github\.com[/:]([\w.-]+/[\w.-]+)")
SIMPLE = {"Accept": "application/vnd.pypi.simple.v1+json"}


def plain(words):
    """Words of a stranger that go into an issue: one short line that calls nobody and formats nothing."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s.,:;/()+-]", " ", str(words))).strip()[:200]


def told(words):
    """What the makers write about the part in their own short description."""
    return [f"its makers say: {words}"] if LEFT.search(words or "") else []


def project_of(*places):
    found = PROJECT.search(" ".join(str(one) for one in places if one))
    return found[1].removesuffix(".git") if found else None


def of_pub(name, web):
    info = web.json(f"https://pub.dev/api/packages/{name}")
    if info is None:
        return None
    spec = info.get("latest", {}).get("pubspec", {})
    new = info.get("replacedBy")
    why = [f"discontinued on pub.dev, replaced by {new or 'nothing'}"] if info.get("isDiscontinued") else []
    return why + told(spec.get("description")), project_of(spec.get("repository") or spec.get("homepage"))


def of_pypi(name, web):
    page = web.json(f"https://pypi.org/simple/{name}/", SIMPLE)
    info = (web.json(f"https://pypi.org/pypi/{name}/json") or {}).get("info")
    if page is None or info is None:
        return None
    status = page.get("project-status") or {}
    why = []
    if status.get("status", "active") != "active":
        why.append(f"{status['status']} on PyPI {status.get('reason') or ''}")
    if "Development Status :: 7 - Inactive" in (info.get("classifiers") or []):
        why.append("marked inactive on PyPI")
    why += told(info.get("summary"))
    source = ("source", "source code", "repository", "code", "github", "homepage")
    urls = {key.lower(): url for key, url in (info.get("project_urls") or {}).items()}
    return why, project_of(*(urls.get(key) for key in source), info.get("home_page"))


def of_npm(part, web):
    """The versions we use; the newest one knows where the project lives today."""
    name, versions = part
    place = f"https://registry.npmjs.org/{urllib.parse.quote(name, safe='@')}"
    names = (*versions, "latest")
    pages = [web.json(f"{place}/{one}") for one in names]
    if None in pages:
        return None
    source = pages[-1].get("repository") or {}
    why = [
        f"{version} is deprecated on npm: {page['deprecated']}"
        for version, page in zip(names, pages, strict=True)
        if page.get("deprecated")
    ]
    return why + told(pages[-1].get("description")), project_of(
        source.get("url") if isinstance(source, dict) else source
    )


def tree(xml):
    """The page without its name spaces, which each maker writes in another way."""
    root = ET.fromstring(xml)  # noqa: S314 - three fixed registries; Python's own reader opens no outside file
    for one in root.iter():
        one.tag = one.tag.rpartition("}")[2] if isinstance(one.tag, str) else ""
    return root


def pom(where, group, name, version, web):
    page = web.text(f"{where}/{group.replace('.', '/')}/{name}/{version}/{name}-{version}.pom")
    return None if page is None else tree(page)


def of_gradle(part, web):
    """The version we use and the newest one: a library that moved says so only in its newest pages."""
    group, name, version = part
    for where in MAVEN:
        listed = web.text(f"{where}/{group.replace('.', '/')}/{name}/maven-metadata.xml")
        if listed is None:
            continue
        newest = tree(listed).findtext("versioning/release") or version
        pages = [one for v in dict.fromkeys((newest, version)) if (one := pom(where, group, name, v, web)) is not None]
        if not pages:
            continue
        why = []
        for page in pages:
            moved = page.find("distributionManagement/relocation")
            if moved is not None:
                to = [moved.findtext(key) for key in ("groupId", "artifactId")]
                why.append(f"moved to {':'.join(one for one in to if one) or 'another version'}")
            why += told(page.findtext("description"))
        return list(dict.fromkeys(why)), source_of(pages[0], where, web)
    return None


def source_of(page, where, web):
    found = project_of(*(page.findtext(key) for key in ("scm/url", "scm/connection", "url")))
    above = page.find("parent")
    if found or above is None:
        return found
    parent = pom(where, *(above.findtext(key) for key in ("groupId", "artifactId", "version")), web)
    return (
        None if parent is None else project_of(*(parent.findtext(key) for key in ("scm/url", "scm/connection", "url")))
    )


def npm_parts(text):
    packages = json.loads(text("config/settings/api-tools/package-lock.json"))["packages"]
    versions = {}
    for path, one in packages.items():
        if path:
            versions.setdefault(one.get("name") or path.rpartition("node_modules/")[2], set()).add(one["version"])
    return {name: tuple(sorted(every)) for name, every in versions.items()}


def plugin_or_package(name, version):
    """A plugin lies on the server as a package with the name of the plugin twice."""
    group, _, part = name.partition(":")
    return group, part or f"{name}.gradle.plugin", version


def gradle_parts(text):
    """The Android libraries of the lock file and the plugins of the build. Flutter's own parts come with Flutter."""
    locked = re.findall(r"(?m)^([\w.-]+):([\w.-]+):([^=\s]+)=", text(f"{GRADLE}/app/gradle.lockfile"))
    files = [f"{GRADLE}/{one}" for one in BUILD_FILES]
    named = {name: version for (_, name), version in part_lists.parts(files, text).items() if version}
    every = {*locked, *(plugin_or_package(name, version) for name, version in named.items())}
    return {one for one in every if not one[0].startswith(("io.flutter", "dev.flutter"))}


def python_parts(text):
    return {one for rel in LOCKS for one in re.findall(r"(?m)^([A-Za-z0-9_.-]+)==", text(f"apps/backend/{rel}"))}


def ours(text, hosted, actions, tools):
    """Every part we use: its name in the issue -> (how to ask, what to ask for)."""
    parts = {f"pub:{one}": (of_pub, one) for one in hosted}
    parts |= {f"PyPI:{one}": (of_pypi, one) for one in python_parts(text)}
    parts |= {f"npm:{name}": (of_npm, (name, versions)) for name, versions in npm_parts(text).items()}
    parts |= {f"Gradle:{one[0]}:{one[1]}": (of_gradle, one) for one in gradle_parts(text)}
    parts |= {f"action:{one}": (lambda repo, _: ([], repo), one) for one in actions}
    return parts | {f"tool:{name}": (lambda repo, _: ([], repo), repo) for name, repo in tools}


def states(projects, web):
    """GitHub project -> open, archived, gone, or None when GitHub gave no answer; a hundred in one question."""
    out = dict.fromkeys(projects)
    for start in range(0, len(projects), 100):
        some = dict(enumerate(projects[start : start + 100]))
        asked = " ".join(
            f'r{n}: repository(owner: "{one.split("/")[0]}", name: "{one.split("/")[1]}") {{ isArchived }}'
            for n, one in some.items()
        )
        told = web.github(f"query {{ {asked} }}") or {}
        missing = {
            one["path"][0] for one in told.get("errors", []) if one.get("type") == "NOT_FOUND" and one.get("path")
        }
        for n, one in some.items():
            if said := (told.get("data") or {}).get(f"r{n}"):
                out[one] = "archived" if said["isArchived"] else "open"
            elif f"r{n}" in missing:
                out[one] = "gone"
    return out


def ask(parts, web, each):
    """(given up: part -> why, not read: part -> why). A part that could not be read keeps its issue as it is."""
    given, unread, projects = {}, {}, {}

    def one_part(name):
        """A refused question or a broken page is told for this part alone; all others go on."""
        how, what = parts[name]
        try:
            return how(what, web)
        except (OSError, ValueError, LookupError, AttributeError, TypeError, ET.ParseError) as problem:
            return plain(f"cannot be read: {problem or type(problem).__name__}")

    for part, said in each(one_part, sorted(parts)):
        if isinstance(said, str):
            unread[part] = said
            continue
        if said is None:
            unread[part] = "is not found where it comes from"
            continue
        why, projects[part] = said
        if why:
            given[part] = why
    state = states(sorted({one for one in projects.values() if one}), web)
    for part, project in projects.items():
        if project and state[project] in ("archived", "gone"):
            given.setdefault(part, []).append(f"its GitHub project {project} is {state[project]}")
        elif project and state[project] is None and part not in given:
            unread[part] = f"its GitHub project {project} cannot be read"
    return {part: plain("; ".join(why)) for part, why in given.items()}, unread


def gaps(given, unread, titles):
    """What the daily check reports: titles are those of the open issues."""
    out = [
        f'{part} is given up ({why}), and no open issue "{TITLE}{part}" says how it is replaced'
        for part, why in sorted(given.items())
        if TITLE + part not in titles
    ]
    return out + [f"{part} {why}, so not checked" for part, why in sorted(unread.items())]


def lines(given, unread):
    """The page for the job that writes the issues; the last line proves that the page is whole."""
    rows = [f"given up\t{part}\t{why}" for part, why in sorted(given.items())]
    return "\n".join([*rows, *(f"not read\t{part}\t{why}" for part, why in sorted(unread.items())), "end\t\t"]) + "\n"
