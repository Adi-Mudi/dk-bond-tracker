#!/usr/bin/env python3
"""Checks order-proof.json: every Watchlist rule and board part has a feature, and no feature stands before one it needs."""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
read = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
proof = read("docs/reviews/watchlist-order/order-proof.json")
order = {f["feature"]: f for f in read("docs/build/feature-order.json")["features"]}
rules = {r["requirement_id"] for r in read("docs/planning/dk_bond_tracker_global_rtm_20261130.json")["rows"] if r["requirement_id"].startswith("WL-")}
errors = []

if set(proof["rules"]) != rules:
    errors.append(f"rules differ from the RTM: {sorted(set(proof['rules']) ^ rules)}")
links = {**proof["rules"], **{f"{b['board']}: {b['part']}": b["features"] or b.get("why") for b in proof["board_parts"]}}
for name, features in links.items():
    if not features:
        errors.append(f"{name}: no feature and no reason")
    elif isinstance(features, list):
        errors += [f"{name}: unknown {f}" for f in features if f not in order]
for f, x in order.items():
    named = any(f in v for v in links.values() if isinstance(v, list))
    if x["page"] == "Watchlist" and not named:
        errors.append(f"{f}: a Watchlist feature without a rule or board part")
for n in proof["needs"]:
    if order[n["feature"]]["seq"] < order[n["needs"]]["seq"]:
        errors.append(f"{n['feature']} stands before {n['needs']}: {n['why']}")
portfolio = min(x["seq"] for x in order.values() if x["page"] == "Portfolio")
allowed = set(proof["after_the_portfolio_page"])
late = {f for f, x in order.items() if x["page"] == "Watchlist" and x["seq"] > portfolio}
if late != allowed:
    errors.append(f"Watchlist features after the Portfolio page: {sorted(late ^ allowed)} not explained")

print("\n".join(errors))
print(f"watchlist order: {len(rules)} rules · {len(proof['board_parts'])} board parts · {len(proof['needs'])} needs · {len(errors)} error(s)")
sys.exit(1 if errors else 0)
