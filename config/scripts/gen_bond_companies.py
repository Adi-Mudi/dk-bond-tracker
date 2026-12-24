import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "apps/frontend/assets/data/bond_companies.tsv"
BOND_TYPES = ("07", "08", "A7", "B7", "C7", "D6")
FEWEST_COMPANIES = 5000


def build(rows, date):
    names, types = defaultdict(Counter), set()
    for row in rows:
        isin = row["ISIN"]
        if len(isin) != 12 or not isin.startswith("INE"):
            continue
        kind = isin[7:9]
        types.add(kind)
        if kind in BOND_TYPES:
            names[isin[3:7]][" ".join(row["NAME_OF_ISSUER"].split())] += 1
    if len(names) < FEWEST_COMPANIES:
        raise SystemExit(f"only {len(names)} bond companies: the list is not complete, nothing was written")
    head = [("listDate", date), ("types", " ".join(sorted(types))), ("bondTypes", " ".join(BOND_TYPES))]
    body = [(code, max(sorted(count), key=count.__getitem__)) for code, count in sorted(names.items())]
    return "".join(f"{key}\t{value}\n" for key, value in head + body)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: gen_bond_companies.py <ISIN.csv of github.com/captn3m0/india-isin-data> <its date>")
    with open(sys.argv[1], encoding="utf-8", newline="") as source:
        text = build(csv.DictReader(source), sys.argv[2])
    OUT.write_text(text, encoding="utf-8")
    print(f"{OUT.name}: {text.count(chr(10)) - 3} companies, {len(text) // 1024} KB")
