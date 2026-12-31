"""Every way a part of other people comes into the project, read from the files that name it (kit: Adding a Library, 1.5 and 9.6).

  pubspec.yaml              version, git, path or another server; also overrides
  requirements, pyproject.toml      version, address, editable folder (constraints only fix what comes along)
  package.json              all lists of packages; overrides only change what comes along, the lock file shows them
  Android: *.gradle, *.gradle.kts, *.versions.toml     plugins, packages in every spelling, script files from the internet
  .github                   actions and container images
  scripts and workflows     a program that is downloaded (its address, an image, pip, npm, go and the like); the packages of
                            the Android SDK belong to the SDK
  files                     a library that lies in the project as a file: jar, aar, so, whl, dll, dylib

parts(files, read) -> {(kind, name): version}. A part without a version has the version "" and is still a part.
The program checks no form: which sources are allowed is said by config/scripts/check_supply_chain.py.
"""

import json
import re
import tomllib

NOT_OURS = re.compile(r"^(legacy/|tools/workshop-kit/|apps/backend/tests/fixtures/)")
NAME = r"[A-Za-z0-9][\w.-]*"
QUOTED = r"""["']([^"'\n]+)["']"""
TAKES = r"(?:[iI]mplementation|[aA]pi|[oO]nly|classpath|ksp|kapt|[pP]rocessor|[dD]esugaring|create)[\"']?"   # what takes a package in Gradle
COORDINATE = re.compile(rf"^({NAME}):({NAME})(?::([\w.+\[\](),${{}}-]*))?(?::[\w-]+)?(?:@\w+)?$")   # $: a version in a variable
NODE_LISTS = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")


def bare(text, mark):
    """The text without comments; `mark` starts one, but not inside a word or an address."""
    return re.sub(rf"(?m)(^|\s){mark}.*$", r"\1", text)


def app(text):
    """pubspec.yaml: `name: 1.2.3`, or a name with lines below it (git, path, hosted); only `sdk: flutter` is no part."""
    found = {}
    for block in re.findall(r"(?ms)^(?:dev_dependencies|dependency_overrides|dependencies):[ \t]*\n(.*?)(?=^\S|\Z)", bare(text, "#")):
        for name, version, below in re.findall(r"""(?m)^  ["']?(\w+)["']?:[ \t]*(.*)\n?((?:^(?:    .*|[ \t]*)(?:\n|\Z))*)""", block):
            said = " ".join([version, *below.split()]).strip().strip("'\"")
            if not re.fullmatch(r"\{?\s*sdk:\s*flutter\s*\}?", said):
                found["pub", name] = said
    return found


def python_line(line):
    line = line.strip()
    if not line or line.startswith(("--", "-r", "-c", "\\")):
        return {}
    if held := re.match(rf"({NAME})\s*(?:\[[^\]]*\])?\s*(?:@\s*(\S+)|([=<>!~].*))?(?:\s*;.*|\s*\\)?$", line):
        return {("pypi", held[1]): (held[2] or held[3] or "").split(";")[0].strip(" \\").removeprefix("==")}
    return {("pypi", line.removeprefix("-e ").strip()): line}   # an address or a folder without a name


def engine(text):
    return {key: version for line in bare(text, "#").splitlines() for key, version in python_line(line).items()}


def pyproject(text):
    book = tomllib.loads(text)
    lines = [*book.get("project", {}).get("dependencies", []), *book.get("build-system", {}).get("requires", [])]
    for group in (*book.get("project", {}).get("optional-dependencies", {}).values(), *book.get("dependency-groups", {}).values()):
        lines += [one for one in group if isinstance(one, str)]
    return {key: version for line in lines for key, version in python_line(line).items()}


def node(text):
    book = json.loads(text)
    return {("npm", name): version for one in NODE_LISTS for name, version in book.get(one, {}).items()}


def catalog(text):
    """gradle/libs.versions.toml: table form, short form "g:a:v", with and without a version."""
    book, found = tomllib.loads(text), {}
    for kind in ("plugins", "libraries"):
        for one in book.get(kind, {}).values():
            if isinstance(one, str):
                name, _, version = one.rpartition(":")
                if kind == "libraries" and one.count(":") == 1:
                    name, version = one, ""
            else:
                name = one.get("id") or one.get("module") or f"{one.get('group')}:{one.get('name')}"
                version = one.get("version", "")
                if isinstance(version, dict):
                    version = book.get("versions", {}).get(version["ref"], "") if "ref" in version else version
            found["gradle", name] = version if isinstance(version, str) else json.dumps(version, sort_keys=True)
    return found


def gradle(text):
    """Build files of Android: a package is a package in every spelling, wherever it stands in the file."""
    text = re.sub(r"(?s)/\*.*?\*/", "", bare(text, "//"))
    found = {("gradle", f"{group}:{name}"): version or "" for group, name, version in
             (m.groups() for m in map(COORDINATE.match, re.findall(QUOTED, text)) if m)}
    for group, name, rest in re.findall(rf"""["']({NAME}):({NAME})(?::["']\s*\+\s*([\w.]+)|["']\s*\)?\s*\{{[^{{}}]*\bversion\s*\{{[^{{}}]*\}})""", text):
        found["gradle", f"{group}:{name}"] = rest or "a version block"   # "g:n:" + v, or version { strictly("1.0") }
    for group, name, version, word in re.findall(rf"{TAKES}\s*\(\s*{QUOTED}\s*,\s*{QUOTED}\s*(?:,\s*(?:{QUOTED}|([\w.]+))\s*)?[,)]", text):
        found["gradle", f"{group}:{name}"] = version or word   # ("g", "n", "1.0")
    for folder in re.findall(rf"\bfileTree\([^\n]*?{QUOTED}", text):
        found["gradle", folder] = "a file"
    for inside in re.findall(r"\(([^()]*\bgroup\s*[=:][^()]*)\)|(\bgroup\s*:[^\n]*)", text):
        given = dict(re.findall(r"\b(version)\s*[=:]\s*([\w.]+)", " ".join(inside)))   # a variable; a text wins
        given |= dict(re.findall(rf"\b(group|name|version)\s*[=:]\s*{QUOTED}", " ".join(inside)))
        if {"group", "name"} <= given.keys():
            found["gradle", f"{given['group']}:{given['name']}"] = given.get("version", "")
    said = rf"(?:\s*\.?\s*version\s*\(?\s*(?:{QUOTED}|(?!version\()([\w.]+)))?"   # version(...) of our settings file reads the catalog
    for name, version, word in re.findall(rf"\bid\s*\(?\s*{QUOTED}\s*\)?{said}", text):
        found["gradle", name] = version or word
    for name, second, version, word in re.findall(rf"\bkotlin\(\s*{QUOTED}\s*(?:,\s*([^()]*(?:\(\))?)\s*)?\){said}", text):
        found["gradle", f"org.jetbrains.kotlin.{name}"] = second.removeprefix("version").strip(" =\"'") or version or word
    for file in re.findall(r"""["']([^"'\n]+\.(?:jar|aar))["']""", text):
        found["gradle", file] = "a file"
    for name in re.findall(rf"\bplugin\s*[=:]\s*{QUOTED}", text):
        found.setdefault(("gradle", name), "")
    for address in re.findall(rf"\bfrom\s*[=:]\s*(?:uri\(\s*)?{QUOTED}", text):
        found["gradle", address] = "a script file"
    return found


FLUTTERS_OWN = "dev.flutter.flutter-plugin-loader"   # a part of Flutter, in Flutter's own folder


def beside_the_catalog(text):
    """The libraries and plugins of a build file that do not come through the catalog: an own version, or a file that has none."""
    return sorted(
        name for (_, name), version in gradle(text).items()
        if version not in ("", "a script file") and "libs.versions." not in version and name != FLUTTERS_OWN
    )


def workflow(text):
    """GitHub: `uses: owner/project/part@commit # v1.2.3`, and container images."""
    found = {}
    for name, ref, said in re.findall(r"""(?m)^\s*(?:-\s*)?["']?uses["']?:\s*["']?([^\s@"'#]+)(?:@([^\s"'#]+))?["']?[ \t]*(?:#[ \t]*(\S+))?""", text):
        if not name.startswith("./"):
            found["action", name if name.startswith("docker:") else "/".join(name.split("/")[:2])] = said or ref
    for image in re.findall(r"""(?m)^\s*(?:-\s*)?(?:image|container):\s*["']?([^\s"'#{]+)""", text):
        found["image", image.partition("@")[0].partition(":")[0]] = image
    return found


PROGRAM = re.compile(r"/releases/download/|\.(?:tar(?:\.\w+)?|t?[gx]z|zip|7z|jar|aar|war|whl|deb|rpm|AppImage|exe|bin|so|sh|py|pl|gem|apk)$")
OURS = re.compile(r"//(?:127\.|localhost)|/dk-bond-tracker/")
IMAGE = re.compile(r"\b((?:ghcr|docker|quay|gcr|registry)\.\w+(?:\.\w+)*/[\w./-]+|mcr\.microsoft\.com/[\w./-]+)(?::([\w.-]+))?")
LOADERS = r"(?:pip3?|pipx|uv tool|uv pip|npm|pnpm|yarn|cargo|gem|brew|apt|apt-get|dnf|go)\s+(?:install|i|add)|npx|uvx"


def name_and_version(address):
    """github.com/owner/project/… is the project; any other address is its file, without the version."""
    held = re.match(r"(?:https?://)?(?:raw\.|api\.)?github(?:usercontent)?\.com/(?:repos/)?[^/]+/([^/@]+)(.*)", address)
    name, rest = held.groups() if held else (address.rstrip("/").rpartition("/")[2], address)
    version = re.search(r"\d+(?:\.\d+)+", rest)
    if not held:
        name = re.split(r"[-_]v?\d", re.sub(r"\.(?:tar\.)?\w+$", "", name) if PROGRAM.search(name) else name)[0]
    return name, version[0] if version else ""


def loaded(line):
    """The words after `pip install`, `npx` and the like: no options, no lists of packages, no folder."""
    for said in re.findall(rf"(?:^|[\s;&|(\"'])(?:{LOADERS})\s+([^;&|\"')]+)", line):
        words = re.sub(r"(?:^|\s)(?:-r|-c|--requirement|--constraint|--index-url|--prefix)\s+\S+", " ", said).split()
        for word in words:
            if re.match(r"[A-Za-z@][\w@./=<>~\[\]-]*$", word) and "$" not in word:
                name, _, version = word.replace("==", "@").rpartition("@") if "@" in word[1:] or "==" in word else (word, "", "")
                yield (name_and_version(name)[0] if name.partition("/")[0] == "github.com" else name), version.lstrip("v")
                if re.search(r"\b(?:npx|uvx)\b", line):
                    break   # what follows are words for that program


def downloads(text):
    """Shell scripts and workflows: every address that curl, wget or our own fetch loads, every image, every package."""
    known = dict(re.findall(r"""(?m)(?:^\s*|;\s*|\bexport\s+)(\w+)(?:=|:\s+)["']?([^\s"'$;]+)["']?(?=\s*(?:;|$))""", text))
    text = re.sub(r"\$\{?(\w+)\}?", lambda m: known.get(m[1], m[0]), re.sub(r"\\\n\s*", " ", bare(text, "#")))
    found = {}
    for line in text.splitlines():
        loads = re.search(r"\b(?:curl|wget|fetch)\b", line) and "/dev/null" not in line
        for address in re.findall(r"""https?://[^\s"'<>)]+""", line):
            if (loads or PROGRAM.search(address)) and not OURS.search(address) and not re.search(r"\$\{?\d", address):   # $1: the caller names it
                name, version = name_and_version(address)
                found["download", name] = version or found.get(("download", name), "")
        for name, version in IMAGE.findall(line):
            found["download", name.rpartition("/")[2]] = version
        for name in re.findall(r"\bdocker\s+pull\s+([\w./-]+)", line):
            found.setdefault(("download", name.rpartition("/")[2]), "")
        found |= {("download", name): version for name, version in loaded(line)}
    return found


def programs(text):
    """Our own Python programs: only the addresses of files that can run."""
    return {("download", name): version for address in re.findall(r"""https?://[^\s"'<>){}]+""", bare(text, "#")) if PROGRAM.search(address) and not OURS.search(address)
            for name, version in [name_and_version(address)]}


READERS = (
    (re.compile(r"(^|/)pubspec\.yaml$"), app),
    (re.compile(r"(^|/)requirements[^/]*\.txt$"), engine),
    (re.compile(r"(^|/)pyproject\.toml$"), pyproject),
    (re.compile(r"(^|/)package\.json$"), node),
    (re.compile(r"\.versions\.toml$"), catalog),
    (re.compile(r"\.gradle(\.kts)?$"), gradle),
    (re.compile(r"^\.github/.*\.ya?ml$"), workflow),
    (re.compile(r"^\.github/.*\.ya?ml$|\.(sh|bash)$|(^|/)(Makefile|Dockerfile)$|(^|/)devcontainer\.json$|^\.githooks/"), downloads),
    (re.compile(r"^(config|tools|docs|apps/backend/src)/.*\.py$"), programs),
)
AS_A_FILE = re.compile(r"\.(jar|aar|so|whl|dll|dylib)$")


def parts(files, read):
    found = {}
    for file in sorted(files):
        if NOT_OURS.match(file):
            continue
        if AS_A_FILE.search(file):
            found["file", file] = "a file in the project"
        for pattern, reader in READERS:
            if pattern.search(file):
                for key, version in reader(read(file)).items():
                    if key[0] == "action" and version not in (known := found.get(key, version)).split(" and "):
                        version = " and ".join(sorted([*known.split(" and "), version]))   # two places use two versions
                    if version or key not in found:   # the place that names a version wins
                        found[key] = version
    return found
