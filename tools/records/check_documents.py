#!/usr/bin/env python3
"""The documents of the project are the ones their programs write today, their links lead somewhere, and no word is vague.

Usage: check_documents.py                     all three, each named on its own line; exit 1 when one of them finds something
       check_documents.py programs|links|words
       check_documents.py outside            opens every address of another website; only the daily job on GitHub does that
The program for links, lychee, comes with: config/scripts/security.sh links (fixed version, looked at by its checksum). What is compared stands in tools/records/documents.json.
"""

import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import document_list
import record_text as rt

ROOT = Path(__file__).resolve().parents[2]
BOOK = "tools/records/documents.json"
WRITES = re.compile(r"write_text\(|\.write(?:lines)?\(|write_bytes\(|rt\.(save|new)\(|json\.dump\(")
OURS = re.compile(r"^(?:\.agents/settings|config/scripts|docs|design|tools)/.*\.py$")
NOT_OURS = re.compile(r"^tools/workshop-kit/|/test_[^/]*\.py$")
TOP = r"(?:docs|design|tools|config|contracts|apps|db|observability|tests|\.agents|\.github)"
PATH = re.compile(rf"(?<![\w./-]){TOP}/[A-Za-z0-9_./-]*[A-Za-z0-9_]")
ENDING = r"\.(?:json|md|py|csv|ya?ml|html|sql|sh|dart|txt|svg|dsl|xml|kts|toml|lock|ini|puml|drawio|png|jar|gradle)"
FILE = re.compile(rf"(?<![\w./-]){TOP}/[A-Za-z0-9_./-]*{ENDING}(?![\w*<{{…/]|\.\w)")   # a path without marks counts when it names a file
IN_GIT = re.compile(rf"\b([0-9a-f]{{10,40}}):({TOP}/[A-Za-z0-9_./-]*[A-Za-z0-9_])")   # commit:path, the way Git writes a file that is gone
MAIN_TAB_5 = "design/frontend/stitch/confirmed/"   # locked by the Developer; nobody may repair a word or a link there
LINK = re.compile(r"\]\(([^)\s]+)\)")


def git_files():
    return subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()


def run(command, wait=170):
    done = subprocess.run([sys.executable, "-B", *command], cwd=ROOT, capture_output=True, text=True, timeout=wait)
    return done.returncode, (done.stdout + done.stderr).strip().splitlines()


def unknown_programs(book, names):
    """A program that writes and stands nowhere, and a line whose program is gone."""
    known = {name for group in book["programs"].values() for name in group}
    writers = {n for n in names if OURS.search(n) and not NOT_OURS.search(n) and (ROOT / n).is_file() and WRITES.search((ROOT / n).read_text(encoding="utf-8"))}
    out = [f"{name}: writes files and stands in no group of {BOOK}" for name in sorted(writers - known)]
    return out + [f"{BOOK}: {name} is gone; take the line out" for name in sorted(known - set(names))]


def built_again(name, row):
    """Runs the program, compares its files with the ones that stood there, and puts those back."""
    paths = [ROOT / one for one in row["writes"]]
    before = [path.read_bytes() for path in paths]
    (ROOT / "tmp").mkdir(exist_ok=True)
    try:
        code, said = run([name, *row["arguments"].split()])
        out = [f"{path.relative_to(ROOT)} is not the one that {name} writes today" for path, old in zip(paths, before, strict=True) if path.read_bytes() != old]
    finally:
        for path, old in zip(paths, before, strict=True):
            path.write_bytes(old)
    if code:
        return [f"{name} fails: {said[-1:]}"]
    if place := row.get("stands_in"):
        made = ROOT / row["arguments"].split()[-1]
        whole = "".join((ROOT / place).read_text(encoding="utf-8").split())
        out += [f"{place} does not hold: {one.split(chr(10))[0]}" for one in made.read_text(encoding="utf-8").split(";\n") if one.strip() != row.get("but") and "".join(one.split()) not in whole]
        made.unlink()
    return out


def programs(book, names):
    def compare(item):
        code, said = run([item[0], *item[1].split()])
        return [f"{item[0]} {item[1]}: {' | '.join(said[-3:])}"] if code else []

    out = unknown_programs(book, names)
    with ThreadPoolExecutor(3) as pool:
        out += [one for found in pool.map(compare, book["programs"]["compared"].items()) for one in found]
    for name, row in book["programs"]["built_again"].items():   # these change files for a moment, so one after the other, after all others
        out += built_again(name, row)
    return out


def words_of(name):
    """What a person reads in a document: the old text of a record, the text of any other file."""
    text = (ROOT / name).read_text(encoding="utf-8")
    data = json.loads(text) if name.endswith(".json") else None
    return rt.text_of(data) if rt.is_record(data) else text


def living(book_of_records):
    """(name, words) of every document that is still used."""
    for name, *_ in book_of_records["rows"]:
        if not document_list.is_finished(book_of_records, name) and name.endswith((".json", ".md")) and (ROOT / name).is_file():
            yield name, words_of(name)


def strings(data):
    """Every text in a JSON file, each name of a field too."""
    if isinstance(data, dict):
        for key, value in data.items():
            yield key
            yield from strings(value)
    elif isinstance(data, list):
        for value in data:
            yield from strings(value)
    elif isinstance(data, str):
        yield data


def everything(book_of_records, names):
    """(name, words) of every document, the finished ones and YAML too."""
    listed = [row[0] for row in book_of_records["rows"]]
    more = [n for n in names if n.endswith((".yaml", ".yml")) and not n.startswith(("legacy/", "tools/workshop-kit/", "design/integration/fixtures/"))]
    for name in dict.fromkeys([*listed, *more]):
        if name.startswith(MAIN_TAB_5) or not (ROOT / name).is_file():
            continue
        text = (ROOT / name).read_text(encoding="utf-8")
        yield name, "\n".join(strings(json.loads(text))) if name.endswith(".json") else text


def broken(name, text, there, gone, used=None):
    """The links and the paths of one document that lead to nothing. `used` collects the lines of the list that were needed."""
    out, folder = [], (ROOT / name).parent
    for target in LINK.findall(text) if name.endswith(".json") else []:   # lychee reads the ones in Markdown and HTML
        if not re.match(r"[a-z]+:|#", target) and not (folder / target.split("#")[0]).exists():
            out.append(f"{name}: the link {target} leads to nothing")
    text = IN_GIT.sub("", text)
    named = set(FILE.findall(text))
    for quoted in re.findall(r"`([^`\n]+)`", text):   # between marks a folder counts too
        named |= {path for path in PATH.findall(quoted) if not re.search(rf"{re.escape(path)}[-_./]*[\[*<{{…]", quoted)}
    for path in sorted(named):
        if path in there or (ROOT / path).exists():
            continue
        fits = [i for i, one in enumerate(gone) if re.search(one["document"], name) and re.search(one["path"], path)]
        if fits and used is not None:
            used.update(fits)
        if not fits:
            out.append(f"{name}: names {path}, which does not exist")
    return out


def not_in_git(documents):
    """A file that is gone is named with a commit that still has it; Git says whether that is true."""
    named = {f"{commit}:{path}": name for name, text in documents for commit, path in IN_GIT.findall(text)}
    done = subprocess.run(["git", "cat-file", "--batch-check"], cwd=ROOT, input="\n".join(named), capture_output=True, text=True, check=True)
    return [f"{name}: names {one}, which Git does not have" for (one, name), said in zip(named.items(), done.stdout.splitlines(), strict=True) if said.endswith(" missing")]


def links(book, names, documents):
    there, gone, used = set(names) | {parent.as_posix() for name in names for parent in Path(name).parents}, book["paths_that_may_be_gone"], set()
    out = [one for name, text in documents for one in broken(name, text, there, gone, used)] + not_in_git(documents)
    out += [f"{BOOK}: no document needs the line {one['document']} {one['path']}; take it out" for i, one in enumerate(gone) if i not in used]
    if not program():
        return [*out, "lychee is not on this computer; config/scripts/security.sh links loads it and runs this check"]
    return out + broken_in_pages(program(), pages(names), ROOT)


def program():
    return shutil.which("lychee") or shutil.which("lychee", path=str(Path.home() / ".local/bin"))


def pages(names):
    """Every page in Markdown and HTML that is ours; not the kit, the old app, the locked designs and the answers of websites."""
    out = [n for n in names if n.endswith((".md", ".html")) and not n.startswith(("legacy/", "tools/workshop-kit/", "design/frontend/stitch/", "design/integration/fixtures/", "apps/"))]
    out += [n for n in names if n.startswith("apps/") and n.endswith("README.md")]
    return [n for n in out if (ROOT / n).is_file()]


def addresses(documents):
    """address -> the documents that name it, without examples, the phone itself and the websites that the app reads."""
    out = {}
    for name, text in documents:
        if name.startswith(MAIN_TAB_5):
            continue
        for one in re.findall(r"https?://[^\s\"'`<>()\[\]{}|\\…]+", text):
            out.setdefault(one.rstrip(".,;:*"), []).append(name)
    return out


def outside(book, documents):
    """Opens each address once. A website that refuses programs (403, 429) is there; only a missing page and a missing website count."""
    left = re.compile("|".join(one["address"] for one in book["addresses_left_out"]))
    known = {url: names for url, names in addresses(documents).items() if not left.search(url)}
    command = [program(), "--no-progress", "--format", "json", "--max-concurrency", "8", "--timeout", "30", "--max-retries", "2",
               "--accept", "100..=399,401,403,405,406,429,500..=599", "-"]
    done = subprocess.run(command, input="\n".join(known), cwd=ROOT, capture_output=True, text=True, timeout=900)
    if done.returncode not in (0, 2):
        return [f"lychee fails: {done.stderr.strip()[-300:]}"]
    said = json.loads(done.stdout)
    print(f"documents, outside: {said['total']} addresses opened")
    gone = [(one["url"], (one.get("status") or {}).get("text", "")) for rows in said["error_map"].values() for one in rows]
    return [f"{url}: {why}; named in {', '.join(sorted(set(known.get(url) or known.get(url.rstrip('/')) or ['?']))[:3])}" for url, why in gone]


def broken_in_pages(lychee, pages, root):
    command = [lychee, "--offline", "--no-progress", "--include-fragments", "--root-dir", str(root), "--format", "json", *pages]
    done = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=120)
    if done.returncode not in (0, 2):
        return [f"lychee fails: {done.stderr.strip()[-300:]}"]
    said = json.loads(done.stdout)
    return [f"{page}: the link {one['url']} leads to nothing" for page, rows in said["error_map"].items() for one in rows]


def words(book, documents):
    vague = re.compile(rf"(?<![\w-])(?:{'|'.join(map(re.escape, sorted(book['vague_words'], key=len, reverse=True)))})(?![\w-])", re.I)
    out = []
    for name, text in documents:
        for one in [*book["not_vague_here"], *book["vague_and_open"]]:
            if re.search(one["document"], name):
                text = re.sub(one["words"], "", text)
        out += [f"{name}: vague word {m[0]!r} in …{' '.join(text[max(0, m.start() - 40) : m.end() + 30].split())}…" for m in vague.finditer(text)]
    return out


def main(args):
    if len(args) > 1 or args and args[0] not in ("programs", "links", "words", "outside"):
        print(__doc__)
        return 2
    book, names = json.loads((ROOT / BOOK).read_text(encoding="utf-8")), git_files()
    records = json.loads((ROOT / document_list.LIST).read_text(encoding="utf-8"))
    documents = list(living(records) if args == ["outside"] else everything(records, names))
    parts = {"programs": lambda: programs(book, names), "links": lambda: links(book, names, documents), "words": lambda: words(book, documents)}
    bad = 0
    for part in args or parts:
        found = outside(book, documents) if part == "outside" else parts[part]()
        bad += len(found)
        for one in found:
            print("ERROR", one)
        print(f"documents, {part}: {len(found)} problem(s)")
        if part == "words":
            print(f"documents, words: {len(book['vague_and_open'])} open place(s), whose exact fact nothing proves; they stand in {BOOK}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
