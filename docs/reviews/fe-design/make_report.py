#!/usr/bin/env python3
"""Write docs/planning/front-end-gaps-report.html from developer-list.json (one source, one report).

Usage: python3 -B docs/reviews/fe-design/make_report.py
"""
import base64, html, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PARTS = ["Overview", "Inputs", "Screen map and flows", "Colours, type and spacing", "Texts and language", "Components", "Behaviour",
         "Pages", "App structure and data", "Accessibility", "Speed and quality", "Rules and handover", "Lock"]
d = json.loads((HERE / "developer-list.json").read_text(encoding="utf-8"))
e = html.escape
items, done = d["items"], d["parts_checked"]


def card(x):
    rows = [("What I found", x["point"]), ("Why it matters", x["why"]), ("My suggestion", x["suggestion"][0].upper() + x["suggestion"][1:] + ".")]
    if x.get("file"):
        rows.append(("Where", x["file"]))
    pic = ""
    if x.get("picture"):
        data = base64.b64encode((HERE / x["picture"]).read_bytes()).decode()
        pic = f'<figure><img alt="{e(x["caption"])}" src="data:image/png;base64,{data}"><figcaption>{e(x["caption"])}</figcaption></figure>'
    tags = "".join(f'<span class="tag {c}">{e(t)}</span>' for c, t in (
        ("mis", "misleading text" if x.get("kind") == "misleading" else ""), ("sev", x.get("severity", "")), ("page", x.get("page", ""))) if t)
    if x.get("decision"):
        choice = f"<b>{dict(decided='Decided', waiting='Waiting', blocker='Blocker').get(x['status'], 'Decide before implementation' if x['status'] == 'before implementation' else 'On hold')}:</b> {e(x['decision'])}"
    elif x["type"] == "build":
        choice = "No decision needed: the look stays the same."
    else:
        choice = "<b>Your decision:</b> ☐ do as suggested &nbsp; ☐ leave as it is &nbsp; ☐ something else"
    state = "done" if x.get("status") == "decided" else "build" if x["type"] == "build" and not x.get("decision") else ""
    badge = {"done": '<span class="badge ok">✓ Confirmed</span>', "build": '<span class="badge">No decision needed</span>'}.get(state, "")
    if not state and x.get("status") in ("waiting", "blocker", "on hold", "before implementation"):
        badge = f'<span class="badge wait">{e(x["status"].capitalize())}</span>'
    elif not state:
        badge = '<span class="badge ask">Your answer needed</span>'
    return (f'<article id="{x["id"]}" class="{state}"><h3><span class="id">{x["id"]}</span> {e(x["title"])} {badge}</h3><p class="tags">{tags}</p>{pic}<dl>'
            + "".join(f"<dt>{a}</dt><dd>{e(b)}</dd>" for a, b in rows) + f'</dl><p class="choice">{choice}</p></article>')


def block(kind, title, lead):
    g = [x for x in items if x["type"] == kind]
    return f'<h2>{title} <span class="n">{len(g)}</span></h2><p class="lead">{lead}</p>' + "".join(card(x) for x in g) if g else ""


n = {k: sum(x["type"] == k for x in items) for k in ("screen", "design", "document", "build")}
assert sum(n.values()) == len(items), "a point has a type that the report does not show"
open_ = [x["id"] for x in items if x["type"] != "build" and not x.get("decision")]
mis = sum(x.get("kind") == "misleading" for x in items)
page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Front-end gaps report</title><style>
:root{{--bg:#eff2f5;--card:#fff;--ink:#18212c;--mute:#525f70;--line:#cfd7e2;--teal:#28595b;--red:#9c3b44;--amber:#8c5409}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}
main{{max-width:900px;margin:0 auto;padding:28px 16px 60px}}h1{{font-size:26px;margin:0 0 6px}}h2{{font-size:20px;margin:36px 0 4px}}h3{{font-size:17px;margin:0 0 6px}}
.lead{{color:var(--mute);margin:0 0 14px}}.n{{font-size:13px;background:var(--teal);color:#fff;border-radius:99px;padding:2px 9px;vertical-align:middle}}
.tiles{{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:18px 0}}.tiles div,article,.box{{background:var(--card);border:1px solid var(--line);border-radius:12px}}
.tiles div{{padding:12px 14px}}.tiles b{{display:block;font-size:24px}}.tiles span{{color:var(--mute);font-size:13px}}
article{{padding:16px 18px;margin:0 0 14px}}.box{{padding:14px 18px;margin:14px 0}}.id{{color:var(--teal);font-weight:700}}
.tags{{margin:0 0 8px}}.tags:empty{{display:none}}.tag{{display:inline-block;font-size:12px;border:1px solid var(--line);border-radius:99px;padding:1px 9px;margin:0 6px 4px 0;color:var(--mute)}}
.tag.sev{{color:var(--red);border-color:var(--red)}}.tag.mis{{color:var(--amber);border-color:var(--amber)}}
figure{{margin:8px 0 12px}}img{{max-width:min(100%,430px);border:1px solid var(--line);border-radius:8px;display:block}}figcaption{{color:var(--mute);font-size:13px;margin-top:4px}}
dl{{display:grid;grid-template-columns:130px 1fr;gap:6px 14px;margin:0}}dt{{font-weight:600}}dd{{margin:0;overflow-wrap:anywhere}}
.choice{{margin:12px 0 0;padding-top:10px;border-top:1px solid var(--line)}}
article.done,article.build{{opacity:.5;background:#f6f8fa}}article.done:hover,article.build:hover{{opacity:1}}
.badge{{display:inline-block;font-size:12px;font-weight:600;border-radius:99px;padding:1px 9px;margin-left:6px;vertical-align:middle;border:1px solid var(--line);color:var(--mute)}}
.badge.ok{{color:var(--teal);border-color:var(--teal)}}.badge.ask{{color:#fff;background:var(--red);border-color:var(--red)}}.badge.wait{{color:var(--amber);border-color:var(--amber)}}ul{{margin:6px 0 0;padding-left:20px}}
@media (max-width:640px){{.tiles{{grid-template-columns:1fr 1fr}}dl{{grid-template-columns:1fr;gap:0}}dd{{margin-bottom:8px}}}}
</style></head><body><main>
<h1>Front-end gaps report</h1>
<p class="lead">DK Bond Tracker · {e(d["date"])} · for the Developer to go through before implementation</p>
<div class="box"><b>You verified the front-end design yourself, and it is good.</b> Nothing in it has been changed and nothing will be without your decision.
This report only lists places where something does not match, is missing, or could mislead the person who builds the app.</div>
<div class="tiles"><div><b>{n["screen"]}</b><span>about the screens</span></div><div><b>{n["design"]}</b><span>decided while trying the app</span></div><div><b>{n["document"]}</b><span>about the texts beside them, {mis} misleading</span></div>
<div><b>{n["build"]}</b><span>only for the builder</span></div><div><b>{done} of 13</b><span>parts checked</span></div></div>
<div class="box"><b>How to read this page:</b> the points you already confirmed are dimmed and marked <span class="badge ok">✓ Confirmed</span> ({sum(x.get("status") == "decided" for x in items)}); notes only for the builder are dimmed too <span class="badge">No decision needed</span> ({sum(x["type"] == "build" and not x.get("decision") for x in items)}). Points marked <span class="badge ask">Your answer needed</span> ({len([x for x in items if x["type"] != "build" and not x.get("decision")])}) and <span class="badge wait">On hold / Waiting / Blocker / Before implementation</span> ({sum(x.get("status") in ("waiting", "blocker", "on hold", "before implementation") for x in items)}) are shown normally.</div>
<p class="lead">The report grows until all 13 parts are checked. <b>Still waiting for your answer: {", ".join(f'<a href="#{i}">{i}</a>' for i in open_)}.</b></p>
{block("screen", "About the screens", "These would change something you see. Nothing is changed without you.")}
{block("design", "Decided while trying the app", "The Developer decided these after the design was locked. The locked boards stay as they are.")}
{block("document", "About the texts beside the screens", "The screens stay exactly as they are. These are missing, out-of-date or contradicting texts.")}
{block("build", "Only for the builder", "The look does not change. These are rules for building it correctly.")}
<h2>Looked at, and not a problem</h2><div class="box"><ul>{"".join(f"<li>{e(x)}</li>" for x in d["checked_and_not_a_problem"])}</ul></div>
<h2>What has been checked</h2><div class="box"><ul>{"".join(f"<li>{i}. {p}: {'checked' if i <= done else 'being checked now' if i <= 12 else 'still to do'}</li>" for i, p in enumerate(PARTS, 1))}</ul></div>
</main></body></html>
"""
# The checkpoint list the Developer works through: what must be decided before implementation, and what is
# rechecked after version 1 (Developer, 2026-12-18). Generated from the same source, never edited by hand.
def entry(x):
    return {"id": x["id"], "title": x["title"], "page": x.get("page") or "—", "status": x.get("status", "open"),
            "what_was_found": x["point"], "suggestion": x["suggestion"], "decision": x.get("decision") or "—"}
pending = [x for x in items if x["type"] != "build" and x.get("status") != "decided"]
ck = {"id": "front-end-checkpoints", "title": "Front-end checkpoints", "status": "in use",
      "owner": "Claude (tech lead); signed by the Developer", **{k: d[k] for k in ("version", "versionStage", "versionNote") if k in d}, "updatedOn": d["date"], "date": d["date"],
      "source": "docs/reviews/fe-design/developer-list.json (generated by docs/reviews/fe-design/make_report.py — do not edit by hand)",
      "rule": "Version 1 is released first. Items under before_implementation are decided before the first line of app code; every other open item is rechecked after version 1. The locked front-end design is not edited; a decision updates the requirements and the other documents.",
      "before_implementation": [entry(x) for x in pending if x.get("status") in ("before implementation", "blocker", "waiting")],
      "after_version_1": [entry(x) for x in pending if x.get("status") not in ("before implementation", "blocker", "waiting")],
      "decided": [{"id": x["id"], "title": x["title"], "decision": x["decision"]} for x in items if x.get("status") == "decided"]}
ckp = ROOT / "docs/reviews/post-v1/checkpoints.json"
ckp.parent.mkdir(parents=True, exist_ok=True)
ckp.write_text(json.dumps(ck, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

out = ROOT / "docs/planning/front-end-gaps-report.html"
out.write_text(page, encoding="utf-8")
print(f"{out.relative_to(ROOT)}: {len(items)} points, {done} of 13 parts")
