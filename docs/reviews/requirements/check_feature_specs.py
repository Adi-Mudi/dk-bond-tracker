#!/usr/bin/env python3
"""Feature spec lint (requirements checklist 08: 2.4, 2.5, 3.x, 4.x, 6.4, 7.6, 8.x, 9.2; template docs/specs/README.md).

Every docs/specs/FEAT-NNN.md is checked: file name = header code = a registry row; the fixed header fields and the
13 headings in order; the content hash; banned vague words in the authored text (the user story and every section
except the derived §11, whose words come from the locked sources); glossary terms; the derived header fields and §11 lines
still match the locked sources (gen_feature_spec.py); no pass 2 content before the outline approval; no scaffold
mark left after pass 1; a retired feature has a Retired spec.

    python3 -B docs/reviews/requirements/check_feature_specs.py
"""
import re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_feature_spec as g  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/records"))
import record_text as rt

VERSION = "1.6.1+review-record-where"
S12_PARTS = ["### Breaking-change test", "### Parallel window", "### Data migration", "### Downstream impact",
             "### Additive changes", "### Launch records"]
S8_PARTS = ["### Test cases", "### Coverage per criterion", "### Results", "### Exploratory charter"]
LEVELS = {"static", "unit", "widget", "contract", "integration", "manual exploratory", "manual"}
S5_PARTS = ["### Happy path", "**Starting state:**", "**Finished when:**", "### Alternate routes", "### Error path for every step",
            "### Failures the app handles", "### Screen states", "### Flow diagram"]
S7_PARTS = ["### Roles", "### Data collected and where it lives", "### Data per criterion", "### New data elements",
            "### History and deletion", "### Error paths, their tests and safe answers"]
FLOW_EDGES = ["Abandonment and return", "Prerequisites", "Multi-actor steps", "Timing and expiry", "Reversal",
              "Cross-device continuation", "End states"]
EDGE_KINDS = ["Empty", "Duplicate", "Permission", "Outside-call failure", "Concurrency", "Boundary values", "Malformed data",
              "Timing and interruption", "Special characters", "Three kinds of empty", "Time", "Must-not rules",
              "Blockers versus accepted risks", "State check", "Network loss mid-action", "Scale limits",
              "Role change mid-session", "Partial success", "Combined conditions", "Error copy", "Offline and sync conflict",
              "App lifecycle", "Rate limit reached", "Edit conflict", "Other user's data", "Deep link into the feature",
              "Old app version"]
BANNED = ["fast", "quickly", "slow", "user-friendly", "user friendly", "easy", "easily", "simple", "simply", "intuitive",
          "robust", "seamless", "appropriate", "appropriately", "adequate", "flexible", "efficient", "as needed",
          "if possible", "where possible", "as appropriate", "etc.", "and so on", "tbd", "tbc", "to be decided",
          "some", "several", "many", "various", "normally", "usually", "should", "may"]


def header(text):
    rows = re.findall(r"^\| ([^|]+?) \| (.*) \|$", text.split("\n## 1. ", 1)[0], re.M)
    return [(k.strip(), v.strip()) for k, v in rows if k.strip()]


def sections(text):
    return re.findall(r"^## (.+)$", text, re.M)


def section_text(text, n):
    parts = re.split(r"^## \d+\. .*$", text, flags=re.M)
    return parts[n].strip() if len(parts) > n else ""


def lint(path, src):
    return lint_text(path.stem, rt.text(path), src, path.name)


def lint_text(fid, text, src, name=None):
    errs = []
    path = Path(name or f"{fid}.md")
    inv = src["inv"].get(fid)
    if not re.fullmatch(r"FEAT-\d{3}", fid) or inv is None:
        return [f"{path.name}: the file name is not a feature code of docs/planning/feature-inventory.csv"]
    h = header(text)
    keys = [k for k, _ in h]
    if keys != g.HEADER:
        errs.append(f"{fid}: header fields {keys} ≠ the template {g.HEADER}")
    hv = dict(h)
    if hv.get("Feature") != f"{fid} {inv['Feature Name']}":
        errs.append(f"{fid}: Feature field {hv.get('Feature')!r} ≠ registry '{fid} {inv['Feature Name']}'")
    if not text.startswith(f"# {fid} {inv['Feature Name']}\n"):
        errs.append(f"{fid}: title line ≠ code and registry title")
    if sections(text) != g.SECTIONS:
        errs.append(f"{fid}: body headings ≠ the 13 template sections in order")
    if hv.get("Template") != g.TEMPLATE:
        errs.append(f"{fid}: template {hv.get('Template')!r} ≠ {g.TEMPLATE}")
    if hv.get("Status") not in g.STATUSES:
        errs.append(f"{fid}: status {hv.get('Status')!r} not in {g.STATUSES}")
    if not re.fullmatch(r"\d+\.\d+\.\d+", hv.get("Spec version", "")):
        errs.append(f"{fid}: spec version {hv.get('Spec version')!r} is not MAJOR.MINOR.PATCH")
    if hv.get("Content hash") != g.body_hash(text):
        errs.append(f"{fid}: content hash does not match the body (edit without a new version, or hash not refreshed)")
    authored = "\n".join(section_text(text, n) for n in range(1, 14) if n != 11)
    plain = re.sub(r"`[^`]*`|\| (must|should|could) \|", "|", authored.lower() + "\n" + hv.get("User story", "").lower())
    for w in BANNED:
        if re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", plain):
            errs.append(f"{fid}: banned word {w!r} in the body")
    for t in [x.strip() for x in hv.get("Glossary terms", "").split(",") if x.strip()]:
        if t != g.TODO and t not in src["terms"]:
            errs.append(f"{fid}: glossary term {t!r} not in docs/planning/glossary.csv")
    d, r = g.derived(fid, src), g.ruled(fid, src)
    for k in g.DERIVED:
        if hv.get(k) != d[k]:
            errs.append(f"{fid}: header {k!r} drifted from the sources — now {d[k]!r}")
    for k in g.RULED:
        have = {x.strip() for x in hv.get(k, "").split(",")}
        for i in r[k]:
            if i not in have:
                errs.append(f"{fid}: header {k!r} misses the derived ID {i}")
    s11 = section_text(text, 11)
    for line in g.outline(fid, src):
        if line not in s11:
            errs.append(f"{fid}: §11 line drifted from the sources — {line[:80]}…")
    approved = hv.get("Outline approval", "pending") != "pending"
    for n in g.PASS2:
        content = section_text(text, n)
        if not approved and content != g.PASS2_TEXT:
            errs.append(f"{fid}: §{n} holds pass 2 content before the outline approval (README rule 10)")
    s2, s3 = section_text(text, 2), section_text(text, 3)
    if s2 != g.PASS2_TEXT:
        for part in ("### Terms used in the criteria", "### Functional requirements", "### Acceptance criteria", "### Cross-cutting criteria", "### Criteria that do not apply"):
            if part not in s2:
                errs.append(f"{fid}: §2 misses the part {part!r} (README §5)")
        acs = re.findall(r"^\d+\. \*\*" + re.escape(fid) + r"\.AC-(\d+)[^*]*\*\*(.*)$", s2, re.M)
        if not 3 <= len(acs) <= 8:
            errs.append(f"{fid}: §2 has {len(acs)} acceptance criteria, not 3 to 8")
        for n, line in acs:
            if not re.search(r"\bGiven\b.*\bwhen\b.*\bthen\b", line):
                errs.append(f"{fid}: AC-{n} is not Given / When / Then")
            if "Data:" not in line:
                errs.append(f"{fid}: AC-{n} has no 'Data:' line (README §5 rule 8)")
            if not re.search(r"\bthen\b.*\(1\)", line):
                errs.append(f"{fid}: AC-{n} does not number its outcomes (1), (2) … (README §5 rule 7)")
        for xid, xc_text in re.findall(r"^\| " + re.escape(fid) + r"\.XC-(\d+) \| [^|]+ \| (.+) \|$", s2, re.M):
            if not xc_text.startswith("none —") and not re.search(r"\bGiven\b.*\bwhen\b.*\bthen \(1\)", xc_text):
                errs.append(f"{fid}: XC-{xid} is not Given / When / Then with numbered outcomes (README §5 rule 7)")
        s7 = section_text(text, 7)
        if s7 != g.PASS2_TEXT:
            table = dict(re.findall(r"^\| AC-(\d+) \| (.+?) \|$", s7, re.M))
            for n, line in acs:
                data = line.split("Data:", 1)[-1].strip()
                if table.get(n, "").strip() != data:
                    errs.append(f"{fid}: §7 'Data per criterion' row AC-{n} ≠ the §2 data line")
        bare = re.sub(r'"[^"]*"|`[^`]*`', "", s2)
        for m in re.finditer(r"[A-Za-z]\s*/\s*[A-Za-z]", bare):
            errs.append(f"{fid}: §2 has a slash between words ({bare[max(0, m.start() - 15):m.end() + 15]!r}) — write 'and' or 'or'")
        if [int(n) for n, _ in acs] != list(range(1, len(acs) + 1)):
            errs.append(f"{fid}: AC numbers are not 1..n in order")
        frs = re.findall(r"^\| " + re.escape(fid) + r"\.FR-(\d+) \| (.+?) \| (Must|Should|Could) \| ([^|]+) \| (no|yes — from [^|]+) \| ([^|]+) \| (Draft|Implemented|Partial|Verified) \| (test|inspection|analysis|demonstration) \| ([^|]+) \|$", s2, re.M)
        if not frs:
            errs.append(f"{fid}: §2 has no functional-requirement rows in the template shape (README §5 rule 2)")
        elif all(f_[2] == "Must" for f_ in frs):
            errs.append(f"{fid}: every FR is Must — priority gives no guidance")
        fr_ids = {f_[0] for f_ in frs}
        ac_ids = {n for n, _ in acs}
        for f_ in frs:
            for cr in re.findall(r"AC-(\d+)", f_[8]):
                if cr not in ac_ids:
                    errs.append(f"{fid}: FR-{f_[0]} names AC-{cr}, which does not exist")
            if not re.search(r"AC-\d+", f_[8]):
                errs.append(f"{fid}: FR-{f_[0]} is realised by no criterion")
        for n, line in acs:
            named = re.findall(r"FR-(\d+)", line.split("—", 1)[0])
            if not named or any(x_ not in fr_ids for x_ in named):
                errs.append(f"{fid}: AC-{n} names no FR or an FR that does not exist")
        xc = s2.split("### Cross-cutting criteria", 1)[-1]
        for i in [x.strip() for x in hv.get("Security", "").split(",") if x.strip()]:
            if i not in xc:
                errs.append(f"{fid}: §2 has no cross-cutting criterion for {i}")
    if s3 != g.PASS2_TEXT:
        rows3 = re.findall(r"^\| \d+ \| ([^|]+?) \| .* \| (Blocker|Accepted risk[^|]*|Not applicable[^|]*) \|$", s3, re.M)
        kinds = [k_.strip() for k_, _ in rows3]
        if kinds != EDGE_KINDS:
            errs.append(f"{fid}: §3 kinds {kinds} ≠ the README §6 list in order")
    for n, parts in ((5, S5_PARTS), (7, S7_PARTS)):
        sx = section_text(text, n)
        if sx != g.PASS2_TEXT:
            for part in parts:
                if part not in sx:
                    errs.append(f"{fid}: §{n} misses the part {part!r} (README §{n + 2})")
    s6 = section_text(text, 6)
    if s6 != g.PASS2_TEXT:
        edges = re.findall(r"^\| ([^|]+?) \| .+ \|$", s6, re.M)
        if [e for e in edges if e not in ("Edge", "---")] != FLOW_EDGES:
            errs.append(f"{fid}: §6 edges ≠ the README §8 list in order")
    s4 = section_text(text, 4)
    if s4 != g.PASS2_TEXT:
        for part in ("### Business rules", "### Dependencies"):
            if part not in s4:
                errs.append(f"{fid}: §4 misses the part {part!r} (README §11)")
        for line in g.dependencies(fid, src):
            if line and line not in s4:
                errs.append(f"{fid}: §4 dependency line drifted from the sources — {line[:70]}…")
                break
    s12 = section_text(text, 12)
    if s12 != g.PASS2_TEXT:
        for part in S12_PARTS:
            if part not in s12:
                errs.append(f"{fid}: §12 misses the part {part!r} (README §11)")
    if hv.get("Status") in ("In review", "Approved", "Verified") and "NEEDS CLARIFICATION" in text:
        errs.append(f"{fid}: a NEEDS CLARIFICATION marker remains in a spec that is {hv.get('Status')}")
    for m in re.finditer(r"STALE(?! since \d{4}-\d{2}-\d{2}, owner \S)", text):
        errs.append(f"{fid}: STALE marker without 'since YYYY-MM-DD, owner NAME'")
    s10 = section_text(text, 10)
    if s10 != g.PASS2_TEXT:
        for part in ("### Review record", "### Review items"):
            if part not in s10:
                errs.append(f"{fid}: §10 misses the part {part!r} (README §12)")
        for fld in ("Spec version reviewed", "Review checklist", "Reviewers by role", "Where", "In review → verdict", "Outcome", "Rationale", "Open risks", "Conditions and deadlines", "Follow-ups"):
            if f"| {fld} |" not in s10:
                errs.append(f"{fid}: §10 record misses the field {fld!r}")
    if hv.get("Status") in ("Approved", "Verified"):
        s13 = section_text(text, 13)
        if not re.search(r"\*\*Readiness:\*\* (ready|conditionally ready|not ready)", s13):
            errs.append(f"{fid}: §13 states no readiness (ready, conditionally ready, not ready)")
        if f"docs/planning/locks/{fid}-v{hv.get('Spec version')}.json" not in s13:
            errs.append(f"{fid}: §13 names no lock record for version {hv.get('Spec version')}")
        elif not g.P(f"docs/planning/locks/{fid}-v{hv.get('Spec version')}.json").exists():
            errs.append(f"{fid}: lock record docs/planning/locks/{fid}-v{hv.get('Spec version')}.json is missing")
    s8 = section_text(text, 8)
    if s8 != g.PASS2_TEXT:
        for part in S8_PARTS:
            if part not in s8:
                errs.append(f"{fid}: §8 misses the part {part!r} (README §10)")
        tcs = re.findall(r"^\| " + re.escape(fid) + r"\.TC-(\d+) \| ((?:AC|XC)-\d+) \| (\w+) \| .+ \| (\w[\w ]*) \| ([^|]+) \| (critical|scheduled) \|$", s8, re.M)
        if not tcs:
            errs.append(f"{fid}: §8 has no test case rows in the template shape")
        s2c = section_text(text, 2)
        acs_all = set(re.findall(re.escape(fid) + r"\.AC-(\d+)", s2c))
        xcs_all = {x for x, tx in re.findall(r"^\| " + re.escape(fid) + r"\.XC-(\d+) \| [^|]+ \| (.+) \|$", s2c, re.M) if not tx.startswith("none —")}
        covered = {c_ for _, c_, _, _, _, _ in tcs}
        for n_, crit, kind, level, tags, _ in tcs:
            if crit.startswith("AC") and crit[3:] not in acs_all or crit.startswith("XC") and crit[3:] not in xcs_all:
                errs.append(f"{fid}: TC-{n_} names {crit}, which is not a criterion of §2")
            if kind not in ("positive", "negative", "boundary"):
                errs.append(f"{fid}: TC-{n_} kind {kind!r}")
            if level.strip() not in LEVELS:
                errs.append(f"{fid}: TC-{n_} level {level!r}")
            if not re.search(r"(feature|regression|smoke).*· (automated|manual only|candidate)", tags):
                errs.append(f"{fid}: TC-{n_} tags {tags!r} lack a type and an automation status")
        for a_ in sorted(acs_all):
            if f"AC-{a_}" not in covered:
                errs.append(f"{fid}: AC-{a_} has no test case (README §10 rule 1)")
            if not any(c_ == f"AC-{a_}" and kd == "negative" for _, c_, kd, _, _, _ in tcs):
                errs.append(f"{fid}: AC-{a_} has no negative test case (README §10 rule 2)")
        for x_ in sorted(xcs_all):
            if f"XC-{x_}" not in covered:
                errs.append(f"{fid}: XC-{x_} has no test case (README §10 rule 1)")
        sec_xc = set(re.findall(r"^\| " + re.escape(fid) + r"\.XC-(\d+) \| [^|]*SEC-\d+[^|]* \|", s2c, re.M))
        for x_ in sorted(sec_xc):
            if not any(c_ == f"XC-{x_}" and kd == "negative" for _, c_, kd, _, _, _ in tcs):
                errs.append(f"{fid}: security criterion XC-{x_} has no negative test case (README §10 rule 2)")
    rev = hv.get("Reviewer", "").strip()
    if hv.get("Status") == "Approved" and (rev in ("", "pending", g.TODO) or rev == hv.get("Owner", "").strip()):
        errs.append(f"{fid}: an approved spec names no reviewer, or its owner as the reviewer (self-approval)")
    if hv.get("Status") != "Draft-outline" and g.TODO in text:
        errs.append(f"{fid}: scaffold mark {g.TODO} left after pass 1")
    if approved and hv.get("Status") == "Draft-outline":
        errs.append(f"{fid}: outline approved but status still Draft-outline")
    if inv["Status"] == "Retired" and hv.get("Status") != "Retired":
        errs.append(f"{fid}: the feature is retired in the registry but the spec is not")
    return errs


def main():
    src = g.load()
    specs = sorted(g.P("docs/specs").glob("*.md"))
    specs = [p for p in specs if p.name != "README.md"]
    errs = [e for p in specs for e in lint(p, src)]
    for e in errs:
        print("ERROR", e)
    print(f"feature-spec lint: {len(specs)} spec(s) · {len(errs)} error(s)")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
