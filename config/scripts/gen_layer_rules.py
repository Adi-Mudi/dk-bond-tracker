"""Writes apps/backend/.importlinter.ini: the layer rules for the features that exist now.

apps/backend/.importlinter.all.ini holds the rules for all 13 features (the design). import-linter stops with an error
when a rule names a folder that is not there yet, so this tool leaves out only names without a folder or file.
Run it after adding a feature. --check exits 1 when the written file is stale or a feature folder has no rules."""

import configparser
import sys
from fnmatch import fnmatchcase
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HEAD = "; Written by config/scripts/gen_layer_rules.py from .importlinter.all.ini: do not edit.\n"


def modules(root):
    """Every package and module name under apps/backend."""
    out = set()
    for p in (root / "apps/backend").rglob("*.py"):
        parts = p.relative_to(root / "apps").with_suffix("").parts
        out.add(".".join(parts[:-1] if parts[-1] == "__init__" else parts))
    return out


def build(root):
    have = modules(root)

    def there(name):
        name = name.strip().strip("()").strip()
        return not name.startswith("backend") or any(
            fnmatchcase(m, name) and m.count(".") == name.count(".") for m in have
        )

    full = configparser.ConfigParser(interpolation=None)
    full.read_string((root / "apps/backend/.importlinter.all.ini").read_text(encoding="utf-8"))
    out, text = configparser.ConfigParser(interpolation=None), HEAD
    for s in full.sections():
        row = dict(full[s])
        for key in ("containers", "source_modules", "forbidden_modules", "layers"):
            if key in row and not (key == "layers" and "containers" in row):
                lines = [
                    " | ".join(n.strip() for n in line.split("|") if there(n))
                    for line in row[key].split("\n")
                    if line.strip()
                ]
                row[key] = "\n" + "\n".join(line for line in lines if line)
        if any(not row[k].strip() for k in ("containers", "source_modules", "forbidden_modules", "layers") if k in row):
            continue
        out[s] = row
        text += f"\n[{s}]\n" + "".join(f"{k} = {v}\n".replace("\n", "\n    ").rstrip(" ") for k, v in row.items())
    features = {m.split(".")[3] for m in have if m.startswith("backend.src.features.")}
    ruled = {line.split(".")[-1] for line in full["importlinter:contract:feature-layers"]["containers"].split()}
    return text, sorted(features - ruled)


def main(root=ROOT):
    target = root / "apps/backend/.importlinter.ini"
    text, unruled = build(root)
    bad = [f"feature {f} has no rules in .importlinter.all.ini" for f in unruled]
    if "--check" in sys.argv:
        if target.read_text(encoding="utf-8") != text:
            bad.append("apps/backend/.importlinter.ini is stale: run config/scripts/gen_layer_rules.py")
    else:
        target.write_text(text, encoding="utf-8")
    print(f"layer rules: {text.count('[importlinter:contract')} active, {len(bad)} problem(s)", *bad, sep="\n  ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
