#!/usr/bin/env python3
"""One form for every written record: a JSON file with blocks (tools/records/document.schema.json).

A record that was Markdown, CSV or plain text keeps every character: text() gives the old text back exactly.
So a program that read the old file reads text(path) now, and a checksum that was signed stays true.

In a program:  import record_text as rt
               rt.text(path)            the text of a record; any other file is read as it is
               rt.rows(path)            the rows of a table, each as {column: value}
               rt.save(path, new_text)  writes the record; its version goes up by itself, only when the text changed

Usage: record_text.py show FILE          print the record as text
       record_text.py page FILE [OUT]    a page to read in the browser (standard: tmp/records/)
       record_text.py pages [--check]    the pages that are kept in the project: the user guide
       record_text.py put FILE NEW       write the text in NEW into the record FILE
       record_text.py format FILE...     one line for each block, row and point, as the check wants it
"""

import csv
import datetime
import html
import io
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/versioning"))
import record_version as rv  # noqa: E402

SCHEMA = "tools/records/document.schema.json"
PAGES = ("docs/user/**/*.json",)
OWNER = "Claude (tech lead); signed by the Developer"
DEVELOPER = "the Developer"
OWNER_LINE = re.compile(
    r"^(?:(?:[-*] )?(?:\*\*)?Owner(?: and decider)?(?:\*\*)?|Version [^\n]*· owner):(?:\*\*)? *(\S.*)|^\| *(?:\*\*)?Owner(?:\*\*)? *\| *(\S.*)", re.M
)
FENCE = re.compile(r"^(```+|~~~+)(.*)$")
HEADING = re.compile(r"^(#{1,6}) (.*)$")
MARK = re.compile(r"^( *)([-*+]|\d+[.)]) (.*)$")
FIELD = re.compile(r"^([A-Za-z][\w-]*): (.*)$")
VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-dev\.(\d+))?(\+[a-z0-9-]+)$")


def cells(line):
    """The cells of one table line: a bar after a backslash belongs to the cell, which holds it without the backslash."""
    return [one.strip().replace("\\|", "|") for one in re.split(r"(?<!\\)\|", line.strip()[1:-1])]


def table_line(row):
    return "|" + "|".join(f" {one.replace('|', chr(92) + '|')} " if one else " " for one in row) + "|"


def is_table(chunk):
    bars = all(len(one) > 1 and one.startswith("|") and one.endswith("|") for one in chunk)
    return len(chunk) > 1 and bars and re.fullmatch(r"\|[\s:|-]+\|", chunk[1]) is not None


def table_block(chunk):
    head, width = cells(chunk[0]), chunk[1].count("|") - 1
    block = {"columns": head, "rows": [cells(one) for one in chunk[2:]]}
    return block if chunk[1] == "|" + "---|" * width else {**block, "rule": chunk[1]}


def same_width(table):
    """Has every row one cell for each column? A bar inside a cell needs a backslash in the text."""
    return all(len(row) == len(table["columns"]) for row in table["rows"])


def list_tree(chunk):
    """The points of a list, each a text or {"point": text, "points": [...]}; None when the form is not plain."""
    root, stack = [], []
    for line in chunk:
        found = MARK.match(line)
        if not found:
            if not stack or not line.startswith(" " * stack[-1][1]):
                return None
            node = stack[-1][2]
            node["point"] = [*(node["point"] if isinstance(node["point"], list) else [node["point"]]), line[stack[-1][1]:]]
            continue
        indent, mark, words = len(found[1]), found[2], found[3]
        while stack and stack[-1][0] >= indent:
            stack.pop()
        node = {"point": words, "mark": mark, "points": []}
        (stack[-1][2]["points"] if stack else root).append(node)
        stack.append((indent, indent + len(mark) + 1, node))
    return root


def plain_points(nodes, ordered):
    out = []
    for number, node in enumerate(nodes, 1):
        usual = f"{number}." if ordered else "-"
        one = {"point": node["point"]}
        if node["mark"] != usual:
            one["mark"] = node["mark"]
        if node["points"]:
            deeper = node["points"][0]["mark"][0].isdigit()
            one["steps" if deeper else "points"] = plain_points(node["points"], deeper)
        out.append(node["point"] if list(one) == ["point"] and isinstance(node["point"], str) else one)
    return out


def list_block(chunk):
    tree = list_tree(chunk)
    if not tree:
        return None
    ordered = tree[0]["mark"][0].isdigit()
    return {"steps" if ordered else "points": plain_points(tree, ordered)}


def point_lines(points, ordered, indent=0):
    out = []
    for number, one in enumerate(points, 1):
        node = one if isinstance(one, dict) else {"point": one}
        mark = node.get("mark", f"{number}." if ordered else "-")
        first, *rest = node["point"] if isinstance(node["point"], list) else [node["point"]]
        inner = indent + len(mark) + 1
        out += [f"{' ' * indent}{mark} {first}", *(" " * inner + more for more in rest)]
        for name in ("points", "steps"):
            out += point_lines(node.get(name, []), name == "steps", inner)
    return out


def block_lines(block):
    if "heading" in block:
        return ["#" * block["level"] + " " + block["heading"]]
    if "fields" in block:
        return ["---", *(f"{k}: {v}" for k, v in block["fields"].items()), "---"]
    if "columns" in block:
        rule = block.get("rule", "|" + "---|" * len(block["columns"]))
        return [table_line(block["columns"]), rule, *map(table_line, block["rows"])]
    if "code" in block:
        return [block.get("fence", "```") + block.get("language", ""), *block["code"], block.get("fence", "```")]
    if "quote" in block:
        return [f"> {one}" if one else ">" for one in block["quote"]]
    for name in ("points", "steps"):
        if name in block:
            return point_lines(block[name], name == "steps")
    if "lines" in block:
        return block["lines"]
    return block["text"] if isinstance(block["text"], list) else [block["text"]]


def typed(chunk):
    """The block that says what these lines are; it must give the same lines back."""
    ways = []
    if is_table(chunk) and same_width(table := table_block(chunk)):
        ways.append(table)
    if MARK.match(chunk[0]):
        ways.append(list_block(chunk))
    if all(one.startswith(">") for one in chunk):
        ways.append({"quote": [one[2:] if one[1:2] == " " else one[1:] for one in chunk]})
    if not chunk[0].startswith(("|", " ", "<")) and not MARK.match(chunk[0]):
        ways.append({"text": chunk if len(chunk) > 1 else chunk[0]})
    return next((one for one in ways if one and block_lines(one) == chunk), {"lines": chunk})


def kind_of(line):
    """What a line begins: a list goes on until an empty line, a table until a line without a bar."""
    if HEADING.match(line):
        return "heading"
    if FENCE.match(line):
        return "fence"
    if line.startswith("|"):
        return "table"
    if line.startswith(">"):
        return "quote"
    return "list" if MARK.match(line) else "text"


def chunk_end(lines, start):
    first = kind_of(lines[start])
    if first == "heading":
        return start + 1
    if first == "fence":
        fence = FENCE.match(lines[start])[1]
        return next((i + 1 for i in range(start + 1, len(lines)) if lines[i] == fence), len(lines))
    end = start + 1
    while end < len(lines) and lines[end].strip():
        now = kind_of(lines[end])
        if now != first and not (first == "list" and now == "text"):
            break
        end += 1
    return end


def one_block(chunk):
    if found := HEADING.match(chunk[0]):
        return {"heading": found[2], "level": len(found[1])}
    if found := FENCE.match(chunk[0]):
        block = {"code": chunk[1:-1]}
        if found[2]:
            block["language"] = found[2]
        if found[1] != "```":
            block["fence"] = found[1]
        return block if block_lines(block) == chunk else {"lines": chunk}
    return typed(chunk)


def front_fields(lines):
    """The lines between two --- at the top, as fields; how many lines they take."""
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        return None, 0
    end = lines.index("---", 1)
    found = [FIELD.match(one) for one in lines[1:end]]
    if not all(found) or len({one[1] for one in found}) != len(found):
        return None, 0
    return {"fields": {one[1]: one[2] for one in found}}, end + 1


def blocks_of(text):
    """Markdown as blocks. "gap" is the number of empty lines before a block when it is not one."""
    lines = text.split("\n")
    out, at = [], 0
    first, taken = front_fields(lines)
    if first:
        out, at = [first], taken
    while at < len(lines):
        begin = at
        while at < len(lines) and not lines[at]:
            at += 1
        gap = at - begin
        if at == len(lines):
            break
        end = chunk_end(lines, at)
        block = one_block(lines[at:end])
        if gap != (1 if out else 0):
            block["gap"] = gap
        out.append(block)
        at = end
    return out


def blocks_text(blocks, end="\n"):
    out = []
    for number, block in enumerate(blocks):
        out += [""] * block.get("gap", 1 if number else 0) + block_lines(block)
    return "\n".join(out) + end


def table_text(record):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator=record.get("line_end", "\n"))
    writer.writerow(record["columns"])
    writer.writerows(record["rows"])
    return out.getvalue()


def body_of(text, kind):
    """The part of the record that holds the text."""
    if kind == "table":
        all_rows = list(csv.reader(io.StringIO(text, newline="")))
        body = {"columns": all_rows[0], "rows": all_rows[1:]}
        return {**body, "line_end": "\r\n"} if "\r\n" in text else body
    end = text[len(text.rstrip("\n")):]
    body = {} if end == "\n" else {"end": end}
    if kind == "plain":
        return {**body, "blocks": [{"lines": text.rstrip("\n").split("\n")}]}
    return {**body, "blocks": blocks_of(text[: len(text) - len(end)])}


def text_of(record):
    if "blocks" in record:
        return blocks_text(record["blocks"], record.get("end", "\n"))
    return table_text(record)


def is_record(data):
    return isinstance(data, dict) and str(data.get("$schema", "")).endswith(SCHEMA)


def id_of(name):
    return re.sub(r"^(docs|design)/", "", name.rsplit(".", 1)[0]).replace("/", "-")


def status_of(name):
    return "finished" if name.startswith("docs/reviews/") else "in use"


def owner_in(words):
    """The owner that a text names in its line "Owner: ..." or in its table of facts; else the usual one."""
    found = OWNER_LINE.search(words)
    return DEVELOPER if found and re.match(r"(?:the )?Developer\b", found[1] or found[2]) else OWNER


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def text_in(raw, name):
    """The text inside the content of a file: a record gives its old text, any other file stays as it is."""
    if str(name).endswith(".json") and SCHEMA in raw[:300]:
        data = json.loads(raw)
        if is_record(data):
            return text_of(data)
    return raw


def now(name, root=ROOT):
    """Where a file is today that was Markdown, CSV, YAML or plain text when somebody named it: a JSON file with the same name."""
    new = re.sub(r"\.(?:md|csv|txt|yaml)$", ".json", name)
    moved = new != name and not (root / name).exists() and (root / new).is_file()
    return new if moved and (name.endswith(".yaml") or is_record(load(root / new))) else name


def new(name, text, words, day, written=None):
    """A record made from this text, with its header."""
    kind = {"csv": "table", "txt": "plain"}.get(name.rsplit(".", 1)[1], "document")
    body = body_of(text, kind)
    first = next((b["heading"] for b in body.get("blocks", []) if "heading" in b), None)
    return {
        "$schema": SCHEMA,
        "id": id_of(name),
        "title": (first or Path(name).stem.replace("-", " ").replace("_", " ").capitalize())[:300],
        **rv.split(f"1.0.0+{words}" if written else f"1.0.0-dev.1+{words}"),
        "status": status_of(name),
        "owner": owner_in(text),
        "updatedOn": day,
        **({"generated_by": written} if written else {}),
        **body,
    }


def text_at(commit, name):
    """The text of a record in an older commit, also when it was Markdown or CSV there."""
    for one in (name, *(re.sub(r"\.json$", end, name) for end in (".csv", ".md", ".txt"))):
        if (raw := git("show", f"{commit}:{one}")) is not None:
            return text_in(raw, one)
    raise FileNotFoundError(f"{name} is not in {commit}")


def text(path):
    return text_in(Path(path).read_text(encoding="utf-8"), path)


def rows(path):
    return list(csv.DictReader(io.StringIO(text(path), newline="")))


def opened(path):
    """Like open(path): a record to be read by a program that wants a file."""
    return io.StringIO(text(path), newline="")


def dump(record):
    """One line for each block, row and point: a change shows only what changed."""

    def flat(value):
        return json.dumps(value, ensure_ascii=False)

    def many(name, values, space):
        if not values:
            return f"{flat(name)}: []"
        inside = ",\n".join(f"{space} {flat(one)}" for one in values)
        return f"{flat(name)}: [\n{inside}\n{space}]"

    def block(one):
        parts = [
            many(k, v, "  ") if isinstance(v, list) and k != "columns" else f"{flat(k)}: {flat(v)}" for k, v in one.items()
        ]
        return "  {" + ", ".join(parts) + "}"

    out = []
    for name, value in record.items():
        if name == "blocks":
            out.append(' "blocks": [\n' + ",\n".join(map(block, value)) + "\n ]")
        elif name == "rows":
            out.append(" " + many(name, value, " "))
        else:
            out.append(f" {flat(name)}: {flat(value)}")
    return "{\n" + ",\n".join(out) + "\n}\n"


def git(*args):
    done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8", check=False)
    return done.stdout if done.returncode == 0 else None


def raised(record, name, words):
    """The next version: one raise for each branch, then only the counter; a generated record has no counter."""
    major, minor, patch, counter, old_words = VERSION.match(rv.joined(record)).groups()
    words = f"+{words}" if words else old_words
    before = git("show", f"HEAD:{name}")
    if before is None or rv.joined(json.loads(before)) != rv.joined(record):
        return rv.joined(record)   # raised already since the last commit
    if counter:
        return f"{major}.{minor}.{patch}-dev.{int(counter) + 1}{words}"
    if "generated_by" in record:
        base = git("show", f"origin/feat:{name}")
        landed = rv.joined(json.loads(base)) if base else None
        if landed != rv.joined(record):
            return f"{major}.{minor}.{patch}{words}"
        return f"{major}.{int(minor) + 1}.0{words}"
    return f"{major}.{int(minor) + 1}.0-dev.1{words}"


def headed(path, record):
    """What a program writes, with the header of every record. The day is the one of the last change, not of the last run."""
    path = Path(path)
    name = path.resolve().relative_to(ROOT).as_posix()
    whole = rv.with_version(record, record["version"])
    out = {}
    for key, value in whole.items():
        out[key] = value
        if key == [one for one in whole if one in rv.FIELDS][-1]:
            out |= {k: v for k, v in (("status", status_of(name)), ("owner", OWNER)) if k not in whole}
            out["updatedOn"] = ""
    old = load(path) if path.exists() else {}
    same = {**old, "updatedOn": ""} == out
    out["updatedOn"] = old["updatedOn"] if same and old.get("updatedOn") else datetime.datetime.now(datetime.UTC).date().isoformat()
    return out


def kind_of_record(record):
    """A table, a document, or plain text: that is one block of lines, and it stays one."""
    if "rows" in record:
        return "table"
    return "plain" if [set(one) - {"gap"} for one in record["blocks"]] == [{"lines"}] else "document"


def save(path, new_text, words=None):
    """Write new_text into the record. Nothing happens when the text is the same. Any other file is written as it is."""
    path = Path(path)
    if path.suffix != ".json" or not path.exists() or not is_record(record := load(path)):
        path.write_text(new_text, encoding="utf-8")
        return True
    if text_of(record) == new_text:
        return False
    kind = kind_of_record(record)
    head = {k: v for k, v in record.items() if k not in ("columns", "rows", "line_end", "end", "blocks")}
    name = path.resolve().relative_to(ROOT).as_posix()
    head = rv.with_version(head, raised(record, name, words))
    head["owner"] = owner_in(new_text)
    head["updatedOn"] = datetime.datetime.now(datetime.UTC).date().isoformat()
    made = {**head, **body_of(new_text, kind)}
    if text_of(made) != new_text:
        raise ValueError(f"{name}: the text does not come back unchanged")
    path.write_text(dump(made), encoding="utf-8")
    return True


def inline(words):
    """The few signs inside a line: `code`, **strong** and [a link](address)."""
    out = html.escape(words, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"\[([^\]]+)\]\((https?://[^)\s\"]+)\)", r'<a href="\2">\1</a>', out)
    return re.sub(r"\[([^\]]+)\]\(([\w./-]+)\.json(#[\w-]+)?\)", r'<a href="\2.html\3">\1</a>', out)


def html_points(points, ordered):
    out = []
    for one in points:
        node = one if isinstance(one, dict) else {"point": one}
        words = " ".join(node["point"]) if isinstance(node["point"], list) else node["point"]
        deeper = "".join(html_points(node[name], name == "steps") for name in ("points", "steps") if name in node)
        number = re.match(r"\d+", node.get("mark", "")) if ordered else None
        out.append(f"<li{f' value={number[0]}' if number else ''}>{inline(words)}{deeper}</li>")
    tag = "ol" if ordered else "ul"
    return f"<{tag}>{''.join(out)}</{tag}>"


def html_table(columns, table_rows):
    head = "".join(f"<th>{inline(one)}</th>" for one in columns)
    body = "".join("<tr>" + "".join(f"<td>{inline(one)}</td>" for one in row) + "</tr>" for row in table_rows)
    return f"<div class=wide><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


def html_block(block):
    if "heading" in block:
        return f"<h{block['level']}>{inline(block['heading'])}</h{block['level']}>"
    if "columns" in block:
        return html_table(block["columns"], block["rows"])
    if "fields" in block:
        return html_table(["Field", "Value"], block["fields"].items())
    for name in ("points", "steps"):
        if name in block:
            return html_points(block[name], name == "steps")
    if "quote" in block:
        return f"<blockquote>{inline(' '.join(block['quote']))}</blockquote>"
    if "text" in block:
        return f"<p>{inline(' '.join(block_lines(block)))}</p>"
    return f"<pre>{html.escape(chr(10).join(block.get('code', block.get('lines', []))))}</pre>"


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{title}</title><style>:root{{color-scheme:light dark}}body{{font:16px/1.5 system-ui,sans-serif;max-width:70rem;margin:0 auto;padding:1rem}}
table{{border-collapse:collapse}}th,td{{border:1px solid #8886;padding:.4rem .6rem;text-align:left;vertical-align:top}}
.wide,pre{{overflow-x:auto}}small{{opacity:.75}}</style></head><body><small>{head}</small>
{body}
</body></html>
"""


def page(record):
    head = f"{record['title']} · {record['updatedOn']} · {record['owner']}"
    if "blocks" in record:
        body = "\n".join(map(html_block, record["blocks"]))
    else:
        body = f"<h1>{html.escape(record['title'])}</h1>{html_table(record['columns'], record['rows'])}"
    return PAGE.format(title=html.escape(record["title"]), head=html.escape(head), body=body)


def pages(check):
    """The committed pages: the user guide and the glossary. A page is built from its record, never written by hand."""
    old = []
    for name in sorted(p for folder in PAGES for p in ROOT.glob(folder)):
        if not is_record(record := load(name)):
            continue
        out, new = name.with_suffix(".html"), page(record)
        if not out.exists() or out.read_text(encoding="utf-8") != new:
            old.append(out.relative_to(ROOT).as_posix())
            if not check:
                out.write_text(new, encoding="utf-8")
    print(f"pages: {len(old)} {'not built from their record, run: record_text.py pages' if check else 'written'} {' '.join(old)}")
    return 1 if check and old else 0


def main(args):
    match args:
        case ["pages", *rest] if rest in ([], ["--check"]):
            return pages(bool(rest))
        case ["show", name]:
            sys.stdout.write(text(name))
        case ["page", name, *rest]:
            out = Path(rest[0]) if rest else ROOT / "tmp/records" / (Path(name).stem + ".html")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(page(load(name)), encoding="utf-8")
            print(out)
        case ["put", name, new]:
            print("written" if save(name, text(new)) else "the text is the same")
        case ["format", *names] if names:
            for name in names:
                Path(name).write_text(dump(load(name)), encoding="utf-8")
        case _:
            print(__doc__)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
