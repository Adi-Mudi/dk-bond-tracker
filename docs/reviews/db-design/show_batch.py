"""Print the checkpoints of one audit batch from the database design checklist (read-only).

    python3 -B docs/reviews/db-design/show_batch.py 1        (from the worktree root)
    python3 -B docs/reviews/db-design/show_batch.py --plan   (all batches and their sizes)

Checklist: tools/workshop-kit/checklists/05_design/05_database.json (v1.0.0, 1,001 checkpoints, 13 subtabs) in the main worktree.
Checkpoint ids repeat between subtabs, so every id is printed as S<subtab>-<id>, e.g. S1-2.4.
"""
import json, os, sys

CHECKLIST = "/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard/tools/workshop-kit/checklists/05_design/05_database.json"
# batch → subtab orders. Subtab 2 (Inputs · Path A) is not audited: this design took Path B (with requirements).
BATCHES = {1: [1, 3], 2: [4], 3: [5], 4: [6], 5: [7], 6: [8], 7: [9], 8: [10], 9: [11], 10: [12], 11: [13]}

def load():
    with open(CHECKLIST, encoding="utf-8") as f:
        return json.load(f)

def checkpoints(sub):
    for L in sub["levels"]:
        for g in L.get("groups", []):
            for c in g.get("checkpoints", []):
                yield L, g, c

def main(arg):
    d = load()
    subs = {s["order"]: s for s in d["subtabs"]}
    if arg == "--plan":
        for b, orders in BATCHES.items():
            n = sum(sum(1 for _ in checkpoints(subs[o])) for o in orders)
            print(f"batch {b:2d}: " + " + ".join(f"S{o} {subs[o]['label']}" for o in orders) + f"  ({n} checkpoints)")
        return
    for o in BATCHES[int(arg)]:
        s = subs[o]
        print(f"\n######## S{o} {s['label']} — {s['title']}\n{s.get('lead', '')}")
        last = None
        for L, g, c in checkpoints(s):
            head = (L["label"], g["title"])
            if head != last:
                print(f"\n== {L['label']} · group {g.get('group')}: {g['title']}"); last = head
            print(f"S{o}-{c['id']} {c['title']}: {c['condition']}  [{c.get('citation', '')}]")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "--plan")
