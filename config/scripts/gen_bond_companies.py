import csv
import sys
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "apps/frontend/assets/data"
OUT = DATA / "bond_companies.tsv"
BONDS_OUT = DATA / "company_bonds.tsv"
BOND_TYPES = ("07", "08", "A7", "B7", "C7", "D6")
FEWEST_COMPANIES = 5000
LAST_REAL_YEAR = 2099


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


def maturity(text):
    try:
        day = datetime.strptime(f"{text} +0000", "%d-%b-%Y %z").date()
    except ValueError:
        return None
    return day if day.year <= LAST_REAL_YEAR else None


def build_bonds(rows, list_date):
    bonds = defaultdict(list)
    for row in rows:
        isin = row["ISIN"]
        day = maturity(row["MATURITY_DATE"])
        if len(isin) != 12 or not isin.startswith("INE") or isin[7:9] not in BOND_TYPES:
            continue
        if day and day < date.fromisoformat(list_date):
            continue
        rate = float(row["INTEREST_RATE"] or 0)
        bonds[isin[3:7]].append(f"{isin[7:]},{f'{rate:g}' if rate else ''},{day.strftime('%Y%m%d') if day else ''}")
    return "".join(f"{code}\t{';'.join(sorted(of))}\n" for code, of in sorted(bonds.items()))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: gen_bond_companies.py <ISIN.csv of github.com/captn3m0/india-isin-data> <its date>")
    with open(sys.argv[1], encoding="utf-8", newline="") as source:
        table = list(csv.DictReader(source))
    text = build(table, sys.argv[2])
    bonds = build_bonds(table, sys.argv[2])
    OUT.write_text(text, encoding="utf-8")
    BONDS_OUT.write_text(bonds, encoding="utf-8")
    print(f"{OUT.name}: {text.count(chr(10)) - 3} companies, {len(text) // 1024} KB")
    print(f"{BONDS_OUT.name}: {bonds.count(';') + bonds.count(chr(10))} bonds, {len(bonds) // 1024} KB")
