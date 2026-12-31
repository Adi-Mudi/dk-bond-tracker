#!/usr/bin/env python3
"""A page to read whose content stands in a JSON record (tools/records/page.schema.json) and is built from it.

A block is a text (the few inline signs of HTML are allowed: b, code, a, span ...) or an object:
  {"is": "p", "words": "..."}                     one element with words
  {"is": "div", "class": "card", "parts": [...]}  an element with blocks inside
  {"is": "table", "columns": [...], "rows": [...]}
  {"drawing": [...]}                              a drawing (SVG), line by line, as its tool or its author made it
Usage: page_record.py build [--check]    every page from its record; --check: exit 1 when a page is another one
       page_record.py take FILE.html     a page written by hand becomes a record; the page built from it must be the same
"""

import datetime
import html
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record_text as rt

ROOT = rt.ROOT
SCHEMA = "tools/records/page.schema.json"
FOLDERS = ("docs/planning/*.json", "docs/reviews/audits/*.json")
INLINE = {"a", "abbr", "b", "br", "code", "em", "i", "kbd", "small", "span", "strong", "sub", "sup", "button"}
EMPTY = {"br", "hr", "img", "meta", "link", "input"}
RAW = {"svg": "drawing", "script": "script"}


class Tree(HTMLParser):
    """The elements of a page as [tag, attributes, children]; a drawing and a script stay raw text."""

    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = ["", {}, []]
        self.open, self.source, self.raw_from = [self.root], source, None
        self.starts = [0]
        for line in source.split("\n"):
            self.starts.append(self.starts[-1] + len(line) + 1)
        self.feed(source)
        self.close()
        if len(self.open) != 1:
            raise ValueError(f"<{self.open[-1][0]}> is never closed")

    def here(self):
        line, column = self.getpos()
        return self.starts[line - 1] + column

    def handle_starttag(self, tag, attrs):
        if self.raw_from:
            return
        node = [tag, dict(attrs), []]
        self.open[-1][2].append(node)
        if tag in RAW or tag == "style":
            self.raw_from = (tag, self.here(), node)
        elif tag not in EMPTY:
            self.open.append(node)

    def handle_endtag(self, tag):
        if self.raw_from:
            if self.raw_from[0] == tag:
                self.raw_from[2][2] = [self.source[self.raw_from[1] : self.here()] + f"</{tag}>"]
                self.raw_from = None
        elif tag not in EMPTY:
            if self.open[-1][0] != tag:
                raise ValueError(f"</{tag}> closes <{self.open[-1][0]}> at {self.getpos()}")
            self.open.pop()

    def handle_data(self, data):
        if not self.raw_from:
            self.open[-1][2].append(data)

    def handle_comment(self, data):
        if not self.raw_from:
            self.open[-1][2].append(["!", {}, [data.strip()]])


def attributes(values):
    return "".join(f" {k}" if v is None else f' {k}="{html.escape(v)}"' for k, v in values.items())


def is_inline(node):
    return isinstance(node, str) or node[0] in INLINE and all(map(is_inline, node[2]))


def inline(nodes):
    out = []
    for node in nodes:
        if isinstance(node, str):
            out.append(re.sub(r"\s+", " ", html.escape(node, quote=False)))
        else:
            out.append(f"<{node[0]}{attributes(node[1])}>" + ("" if node[0] in EMPTY else inline(node[2]) + f"</{node[0]}>"))
    return "".join(out)


def raw_lines(node):
    return node[2][0].split("\n")


def table(node):
    """columns and rows, when the table is a plain one: one head line of <th>, then lines of <td> without marks on the line."""
    parts = [one for one in node[2] if not isinstance(one, str)]
    grouped = [one[0] for one in parts] == ["thead", "tbody"] and not parts[0][1] and not parts[1][1]
    lines = [row for part in parts for row in part[2] if not isinstance(row, str)] if grouped else parts
    cells = [[cell for cell in row[2] if not isinstance(cell, str)] for row in lines]
    if not lines or any(row[0] != "tr" or row[1] for row in lines) or any(not all(map(is_inline, c[2])) for row in cells for c in row):
        return None
    if any(c[0] != "th" for c in cells[0]) or any(c[0] != "td" for row in cells[1:] for c in row):
        return None

    def cell(one):
        words = inline(one[2]).strip()
        return {"words": words, **one[1]} if one[1] else words

    return {**({"grouped": True} if grouped else {}), "columns": [cell(c) for c in cells[0]], "rows": [[cell(c) for c in row] for row in cells[1:]]}


def blocks(nodes):
    out, words = [], []

    def words_end():
        if text := inline(words).strip():
            out.append(text)
        words.clear()

    for node in nodes:
        if is_inline(node):
            words.append(node)
            continue
        words_end()
        tag, marks, inside = node
        if tag in RAW:
            out.append({RAW[tag]: raw_lines(node)})
            continue
        if tag == "!":
            out.append({"note": inside[0]})
            continue
        block = {"is": tag, **{k: v for k, v in marks.items()}}
        if tag == "table" and (plain := table(node)):
            block |= plain
        elif all(map(is_inline, inside)):
            block["words"] = inline(inside).strip()
        else:
            block["parts"] = blocks(inside)
        out.append(block)
    words_end()
    return out


KNOWN = {"is", "words", "parts", "columns", "rows", "grouped"}


def built(block, space=""):
    if isinstance(block, str):
        return space + block
    for name in RAW.values():
        if name in block:
            return "\n".join(block[name])
    if "note" in block:
        return f"{space}<!-- {block['note']} -->"
    tag, marks = block["is"], attributes({k: v for k, v in block.items() if k not in KNOWN})
    if "words" in block:
        return f"{space}<{tag}{marks}>" + ("" if tag in EMPTY else f"{block['words']}</{tag}>")
    if "rows" in block:

        def line(row, kind):
            cells = ((c["words"], attributes({k: v for k, v in c.items() if k != "words"})) if isinstance(c, dict) else (c, "") for c in row)
            return f"{space} <tr>" + "".join(f"<{kind}{more}>{words}</{kind}>" for words, more in cells) + "</tr>"

        head, body = line(block["columns"], "th"), "\n".join(line(row, "td") for row in block["rows"])
        inside = f"{space} <thead>\n{head}\n{space} </thead>\n{space} <tbody>\n{body}\n{space} </tbody>" if block.get("grouped") else f"{head}\n{body}"
    else:
        inside = "\n".join(built(one, space + " ") for one in block["parts"])
    return f"{space}<{tag}{marks}>\n{inside}\n{space}</{tag}>"


def page(record, name):
    head = "\n".join(['<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
                      f"<title>{html.escape(record['title'], quote=False)}</title>", *record["style"]])
    body = "\n".join(built(one) for one in record["blocks"])
    note = f"<!-- Built by tools/records/page_record.py from {name}; change that file, never this page. -->"
    return f'<!doctype html>\n<html lang="en">\n<head>\n{note}\n{head}\n</head>\n<body>\n{body}\n</body>\n</html>\n'


def same_form(nodes, inside_words=False):
    """The tree without the blanks that a browser does not show: what must be equal before and after."""
    out = []
    for node in nodes:
        if isinstance(node, str):
            out.append(re.sub(r"\s+", " ", node))
        elif node[0] in RAW or node[0] == "style":
            out.append((node[0], node[2][0]))
        else:
            out.append((node[0], sorted(node[1].items(), key=str), same_form(node[2], node[0] in INLINE)))
    if inside_words:
        return out
    shown = []
    for number, one in enumerate(out):   # a blank at the edge of a block, or beside one, is not shown
        if isinstance(one, str):
            if number == 0 or not_a_word(out[number - 1]):
                one = one.lstrip()
            if number == len(out) - 1 or not_a_word(out[number + 1]):
                one = one.rstrip()
        if one:
            shown.append(one)
    return shown


def not_a_word(one):
    return not isinstance(one, str) and one[0] not in INLINE


def body_of(source):
    tree = Tree(source).root[2]
    top = next(one for one in tree if one[0] == "html")
    head, body = (next(one for one in top[2] if not isinstance(one, str) and one[0] == part) for part in ("head", "body"))
    return head, body


def take(name):
    source = (ROOT / name).read_text(encoding="utf-8")
    head, body = body_of(source)
    inside = {one[0]: one for one in head[2] if not isinstance(one, str)}
    if set(inside) != {"meta", "title", "style"} or body[1]:
        raise SystemExit(f"{name}: the head holds more than title and style, or the body has marks")
    new = name.removesuffix(".html") + ".json"
    record = {
        "$schema": SCHEMA, "id": rt.id_of(name), "title": "".join(inside["title"][2]).strip(), **rt.rv.split("1.0.0-dev.1+page-built-from-its-record"),
        "status": rt.status_of(name), "owner": rt.OWNER, "updatedOn": datetime.datetime.now(datetime.UTC).date().isoformat(),
        "style": raw_lines(inside["style"]), "blocks": blocks(body[2]),
    }
    after = page(record, new)
    old_tree, new_tree = same_form(body[2]), same_form(body_of(after)[1][2])
    if old_tree != new_tree or words_of(body[2]) != words_of(body_of(after)[1][2]):
        raise SystemExit(f"{name}: the page does not come back the same")
    (ROOT / new).write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / name).write_text(after, encoding="utf-8")
    print(f"{new}: {len(words_of(body[2]))} words")


def words_of(nodes):
    """Every word a reader sees, in its order."""
    return [word for node in nodes for word in (node.split() if isinstance(node, str) else words_of(node[2]))]


def records():
    for folder in FOLDERS:
        for path in sorted(ROOT.glob(folder)):
            data = rt.load(path)
            if isinstance(data, dict) and data.get("$schema") == SCHEMA:
                yield path, data


def build(check):
    old = []
    for path, record in records():
        out, new = path.with_suffix(".html"), page(record, path.relative_to(ROOT).as_posix())
        if not out.exists() or out.read_text(encoding="utf-8") != new:
            old.append(out.relative_to(ROOT).as_posix())
            if not check:
                out.write_text(new, encoding="utf-8")
    print(f"pages from records: {len(old)} {'are not the ones of their record, run: page_record.py build' if check else 'written'} {' '.join(old)}")
    return 1 if check and old else 0


def main(args):
    match args:
        case ["build", *rest] if rest in ([], ["--check"]):
            return build(bool(rest))
        case ["take", *names] if names:
            for name in names:
                take(name)
            return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
