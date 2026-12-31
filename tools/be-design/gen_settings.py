#!/usr/bin/env python3
"""Write apps/backend/.env.example from design/backend/settings.json, the one settings list (checklist S10 3.8).

--check fails when the example file is stale, a row is incomplete, runtime-detail.json config_keys names another set,
the engine code reads a name that is not listed, or a listed name is never read (a declaration, a message or a
value that is only set is no reading). A name that waits for its feature says so in waits_for.

Usage: python3 -B tools/be-design/gen_settings.py [--check]
"""
import ast
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
LIST = ROOT / "design/backend/settings.json"
EXAMPLE = ROOT / "apps/backend/.env.example"
SRC = ROOT / "apps/backend/src"
FIELDS = ("name", "type", "unit", "range", "default", "secret", "owner", "read_by", "source", "meaning")
READS = re.compile(r"""(?:environ(?:\.(?:get|pop|setdefault))?\s*[\[(]|getenv\s*\()\s*["']([A-Z][A-Z0-9_]+)["']""")


def example(rows):
    out = ["# Start environment of the engine. Written by tools/be-design/gen_settings.py from design/backend/settings.json: do not edit.",
           "# The app sets these values when it starts the engine; on a computer they are set by hand. Names and samples only, never a secret."]
    for r in rows:
        if r["source"] == "start environment" and "engine" in r["read_by"]:
            unit = f", {r['unit']}" if r["unit"] else ""
            out += ["", f"# {r['meaning']} ({r['type']}{unit}; {r['range']})", f"{r['name']}={r['sample'] if r['default'] is None else r['default']}"]
    kept = [r["name"] for r in rows if "shared/config/engine-settings.json" in r["meaning"]]
    out += ["", "# Not set here, they stand in src/shared/config/engine-settings.json: " + ", ".join(kept) + "; and the fixed limits of the calls to websites"]
    return "\n".join(out) + "\n"


def used(tree):
    """Names whose value the code takes: from the environment, as a constant or as a field of the settings."""
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, ast.Load):
            out.add(node.id if isinstance(node, ast.Name) else node.attr)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("get", "pop", "setdefault", "getenv"):
            out |= {a.value for a in node.args[:1] if isinstance(a, ast.Constant)}
        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant):
            out.add(node.slice.value)
    return out


def main():
    rows = json.loads(LIST.read_text(encoding="utf-8"))["settings"]
    bad = [f"{r.get('name')}: field {f} is missing" for r in rows for f in FIELDS if f not in r]
    for r in rows:
        if r.get("secret") and (r.get("default") is not None or r.get("sample") is not None):
            bad.append(f"{r['name']}: a secret must have no default and no sample")
        if "engine" in r.get("read_by", ()) and r.get("source") == "start environment" and r.get("default") is None and not r.get("sample"):
            bad.append(f"{r['name']}: a sample is needed, because it has no default")
        bad += [f"{r['name']}: {f} is empty" for f in ("type", "range", "owner", "read_by", "source", "meaning") if not str(r.get(f) or "").strip()]
    if bad:
        print(f"settings: {len(bad)} problem(s)", *bad, sep="\n  ")
        return 1
    names = [r["name"] for r in rows]
    bad += [f"{n} is listed twice" for n in sorted(set(names)) if names.count(n) > 1]
    engine = {r["name"] for r in rows if "engine" in r["read_by"]}
    detail = json.loads((ROOT / "design/backend/runtime-config/runtime-detail.json").read_text(encoding="utf-8"))
    keys = {k["key"]: k["default"] for k in detail["config_keys"]}
    bad += [f"{n} is not in both settings.json and runtime-detail config_keys" for n in sorted(engine ^ set(keys))]
    bad += [f"{r['name']}: default {r['default']} differs from config_keys" for r in rows if r["name"] in keys and r["default"] != keys[r["name"]]]
    code = {p: p.read_text(encoding="utf-8") for p in sorted(SRC.rglob("*.py"))}
    bad += [f"{p.relative_to(ROOT)} reads {n}, which is not listed" for p, t in code.items() for n in READS.findall(t) if n not in names]
    read = {name for text in code.values() for name in used(ast.parse(text))}
    waits = {r["name"] for r in rows if len(str(r.get("waits_for") or "")) > 10}
    bad += [f"{n} is listed and never read; name in waits_for what will read it, or remove it" for n in sorted(engine - read - waits)]
    bad += [f"{n} is read now: take waits_for away" for n in sorted(waits & read)]
    text = example(rows)
    if "--check" in sys.argv:
        if not EXAMPLE.exists() or EXAMPLE.read_text(encoding="utf-8") != text:
            bad.append("apps/backend/.env.example is stale")
    else:
        EXAMPLE.write_text(text, encoding="utf-8")
    print(f"settings: {len(rows)} listed, {len(bad)} problem(s)", *bad, sep="\n  ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
