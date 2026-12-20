#!/usr/bin/env python3
"""Non-functional requirements document (requirements checklist 03, non-functional).

GENERATED: docs/planning/non-functional-requirements.md from the ONE source, the locked NFR design
design/nfr/nfr-design.json (baseline_nfr_register + overview_2026_12 + performance / reliability parts). The register
keeps its records; this file is the requirements-level view the checklist asks for: quality goals first, quality tree,
one measurable form, reference conditions, trade-offs, then one table per ISO/IEC 25010:2023 category with ID,
statement, scale, meter, target, condition, owner, priority, verification and status.

Usage: python3 -B docs/reviews/requirements/gen_nfr_requirements.py [--check]
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
SRC = ROOT / "design/nfr/nfr-design.json"
LOCK = ROOT / "design/nfr/lock-record.json"
OUT = ROOT / "docs/planning/non-functional-requirements.md"
VERSION = "0.3.0-dev.1+drive-backup-wording"
DATE = "2026-12-19"
OWNER_ROLE = {
    "PM": "the Developer (product role; drafted by Claude)",
    "W": "the Developer (build role: app and engine)",
    "Developer": "the Developer",
}


def released(v):
    """The version as release.yml leaves it on feat (it removes -dev.N), so this file stays current after the release."""
    return re.sub(r"-dev\.\d+", "", str(v))


PC, RL, CM, OV, UA = "performance_capacity_2026_12", "reliability_2026_12", "compatibility_maintainability_2026_12", "overview_2026_12", "usability_accessibility_2026_12"
TOPICS = [  # checklist topic -> fields of the locked design that set it (one source); "PRD:" = requirement texts
    ("7.1 Compatibility — interoperability, co-existence", [f"{CM}.inputs.integrations_formats", f"{CM}.interop.standards", f"{CM}.interop.coexistence", f"{CM}.interop.export", "NOTE:the Drive backup named here is off until its proofs pass (§8 A2, design/security/backup-encryption.md): until then no backup copy leaves the phone"]),
    ("7.2 Flexibility — scalability, adaptability, installability", [f"{PC}.scale.target", f"{PC}.scale.autoscaling", f"{CM}.flexibility.adaptability", f"{CM}.flexibility.installability"]),
    ("7.3 Safety — harm to people or property", ["NA:NFR-SAFE-NA1", f"{RL}.degraded.fail_safe"]),
    ("7.4 Privacy and compliance — retention, data rights, consent", ["SEC:data_transport_2026_12.retention.periods_and_jobs", "SEC:data_transport_2026_12.retention.subject_requests", "SEC:data_transport_2026_12.retention.minimisation", "SEC:baseline_security_plan.ropa.legal_basis", "SEC:baseline_security_plan.erasure_map.consent_records", f"usability_accessibility_2026_12.principles.engagement", f"{PC}.capacity.storage_logs", "NOTE:the Drive backup named here is off until its proofs pass (§8 A2, design/security/backup-encryption.md): until then no backup copy leaves the phone"]),
    ("7.5 Localisation — locales, text expansion, RTL", [f"{CM}.flexibility.i18n", f"{CM}.flexibility.localisation"]),
    ("7.6 Data quality — accuracy, completeness, timeliness", ["PRD:DS-03", "PRD:DS-04", "PRD:DS-06", "PRD:DBC-17", "PRD:DBC-28"]),
    ("7.7 Operability and support — deploy, rollback, support hours", [f"{CM}.upkeep.delivery", f"{CM}.upkeep.modifiability", "DEP:recovery_2026_12.errors_avoided.rollback_breaks_data", f"{RL}.inputs.service_hours", f"{RL}.readiness.severity"]),
    ("7.8 Cost and energy — run cost, carbon", [f"{PC}.resources.cost", f"{PC}.resources.energy"]),
    ("7.9 Quality in use — effectiveness, efficiency, satisfaction, freedom from risk", [f"{OV}.quality_in_use"]),
    ("7.10 Supportability — diagnostics for support", ["OBS:inputs_2026_12.business.support", "OBS:response_2026_12.decisions.support_intake"]),
    ("10.1 API response time", [f"{PC}.response_time.api", f"{PC}.response_time.tail"]),
    ("10.2 Web vitals", [f"{PC}.client_vitals.web"]),
    ("10.3 Android vitals", [f"{RL}.faultlessness.crash", f"{PC}.client_vitals.android", "NOTE:the per-device-model line (bad behaviour below 8 % on every model) has one model in use — the owner's phone — so it equals the overall line; with no Play console in version 1 the 30-minute soak (NFR-REL-003, 0 crashes) and the release device passes are the measure"]),
    ("10.4 App start and rendering", [f"{PC}.response_time.cold_start", f"{PC}.client_vitals.tactics", "REC:NFR-CAP-003"]),
    ("10.5 Load figures", [f"{PC}.inputs.users_traffic", f"{PC}.capacity.peak", f"{PC}.capacity.data_growth"]),
    ("10.6 App size and battery", [f"{PC}.resources.mobile", f"{PC}.resources.energy", "HO:HO-NFR-05", "OPEN:no APK download-size number is set yet: HO-NFR-05 sets it at the first release build (the size is measured, then the budget is proposed to the Developer)"]),
    ("10.7 Payload and request budgets", [f"{PC}.resources.payload_network"]),
    ("10.8 Background work", [f"{PC}.response_time.async", f"{PC}.resources.mobile"]),
    ("10.9 Server resource limits", [f"{PC}.resources.cpu_memory"]),
    ("10.10 Scale-out time", [f"{PC}.scale.autoscaling"]),
    ("10.11 Data limits", [f"{PC}.capacity.data_growth", f"{PC}.capacity.limits_register"]),
    ("10.12 Sync time", [f"{RL}.client.offline_sync"]),
    ("11.1 Availability as an SLO", [f"{RL}.availability.target", f"{RL}.slo.objective", f"{RL}.slo.error_budget"]),
    ("11.2 RPO and RTO", [f"{RL}.availability.rpo_rto", f"{RL}.availability.mtd"]),
    ("11.3 Degraded behaviour", [f"{RL}.inputs.tiers", f"{RL}.degraded.offline", f"{RL}.degraded.degradation_order"]),
    ("11.4 Durability", [f"{RL}.recovery.durability", f"{RL}.faultlessness.integrity"]),
    ("11.5 Composite availability", [f"{RL}.availability.chain"]),
    ("11.6 SLA looser than SLO", [f"{RL}.slo.sla"]),
    ("11.7 Detection and response times", [f"{RL}.readiness.severity", f"{RL}.slo.burn_alerting", "REC:NFR-OBS-002"]),
    ("11.8 Maintenance windows", [f"{RL}.inputs.service_hours"]),
    ("12.1 Accessibility level", [f"{UA}.conformance.wcag", f"{UA}.conformance.legal", f"{UA}.conformance.en301549"]),
    ("12.2 Usability measures", [f"{UA}.targets.success", f"{UA}.targets.time", f"{UA}.targets.satisfaction"]),
    ("12.3 Learnability", [f"{UA}.principles.learnability", f"{UA}.targets.time"]),
    ("12.4 User error protection", [f"{UA}.principles.error_protection", "NOTE:no error rate per main task is targeted as a number (one user; the UAT walkthrough of NFR-UX-007 records any error it meets)"]),
    ("12.5 Cognitive accessibility", [f"{UA}.interaction.cognitive", f"{UA}.platform.motion_time"]),
    ("13.1 Build and deploy times", ["REC:NFR-MNT-004", f"{CM}.upkeep.delivery"]),
    ("13.2 Code quality limits", [f"{CM}.code_quality.measures", "NOTE:coverage floors per layer are in docs/planning/test-plan.md §8.1; no duplication limit is set"]),
    ("13.3 Platform floor", [f"{CM}.support_matrix.devices", f"{CM}.support_matrix.api_levels", f"{CM}.support_matrix.browsers"]),
    ("13.4 Telemetry targets", ["REC:NFR-OBS-001", "REC:NFR-OBS-002"]),
    ("13.5 Delivery performance", [f"{CM}.upkeep.delivery"]),
    ("13.6 Modularity rules", [f"{CM}.code_quality.modularity", f"{CM}.code_quality.fitness"]),
    ("13.7 Adaptability", [f"{CM}.inputs.change_scenarios", f"{CM}.upkeep.modifiability"]),
    ("13.8 Form factors", [f"{CM}.support_matrix.screens", f"{CM}.support_matrix.resizability"]),
    ("13.9 Export formats", [f"{CM}.interop.export", "NOTE:nothing is ever exported or shared from the app (Developer ruling FE-S-06, PRD AF-A11, ST-X2); there is no export format, and none is planned"]),
    ("13.10 Support hours and response", [f"{RL}.inputs.service_hours", f"{RL}.readiness.severity"]),
]


VR = "verification_2026_12"
LIFECYCLE = [  # how the requirements are written, verified and kept (checklist groups 14–17)
    ("14.1 Every NFR is a number with a unit and conditions", ["RULE:NFR.2", f"{OV}.requirement_form"]),
    ("14.2 Percentile and environment stated", ["RULE:NFR.3", f"{VR}.measurement.percentiles", f"{VR}.measurement.environment"]),
    ("14.3 One requirement = one measurable claim", ["CA:A7_requirement_quality"]),
    ("14.4 Meter named", [f"{OV}.metric_definitions", f"{VR}.measurement.tools", f"{VR}.measurement.as_defined"]),
    ("14.5 Rationale and source", ["COUNT:rationale", f"{OV}.requirement_form"]),
    ("14.6 Solution-free", ["NOTE:six statements name the solution or a design element — NFR-CAP-002 (SQLite single writer with WAL), NFR-REL-006 (WAL recovery), NFR-MNT-002 (a coding rule), NFR-UX-005 (the 5-item bottom bar), NFR-UX-006 (Android Semantics), NFR-FLX-001 (in-place migrations); tools named only in conditions or thresholds are the measuring environment (NFR-MNT-004 pytest / flutter, NFR-REL-001 SQLite writes, NFR-CMP-002 adb update), and NFR-FLX-002's condition still names the retired android-release.yml", "HO:HO-NFR-09"]),
    ("15.1 Must and plan levels", [f"{OV}.levels"]),
    ("16.1 Feature spec notes which targets apply", [f"{VR}.ci.dod", "NOTE:the feature specs are written with the feature-spec checklist (requirements 08); each spec records the categories that apply and any stricter per-feature target"]),
    ("16.2 Test plan verifies each applicable target", [f"{VR}.plan.matrix", "NOTE:docs/planning/test-plan.md maps every ISO 25010 category to test levels (L1–L6), by NFR prefix (NFR-PERF, NFR-CAP, NFR-UX, NFR-REL, NFR-MNT, NFR-OBS) and by id for the others; the per-record evidence is listed when each RTM row gets its test"]),
    ("16.3 Results recorded against the build", [f"{VR}.measurement.environment", f"{VR}.production.retention"]),
    ("16.4 Verification method per NFR", [f"{VR}.rigour.method", "RULE:NFR.4"]),
    ("16.5 Fitness functions in CI", [f"{VR}.ci.perf_budget", f"{VR}.ci.quality_gate", f"{VR}.ci.a11y_gate", f"{CM}.code_quality.fitness"]),
    ("16.6 Production measurement", [f"{VR}.measurement.field", f"{VR}.production.continuous"]),
    ("16.7 Traceability rows", ["COUNT:traceability"]),
    ("17.1 Quarterly target review", ["RULE:NFR.10", f"{VR}.production.quarterly"]),
    ("17.2 A target change bumps a version and re-opens tests", ["RULE:NFR.9"]),
    ("17.3 Waivers expire", [f"{VR}.ci.exceptions", "lock_2026_12.risk.waivers"]),
    ("17.4 Monthly NFR report", [f"{VR}.production.service_report", f"{VR}.production.drift"]),
]


def dig(node, path):
    for k in path.split("."):
        node = node[k]
    return node


def topic_text(n, ref, sec, prd, recs, nas):
    kind, _, rest = ref.partition(":") if ":" in ref.split(".")[0] else ("", "", ref)
    if kind == "SEC":
        return dig(json.loads((ROOT / "design/security/security-design.json").read_text(encoding="utf-8")), rest), "design/security/security-design.json › " + rest
    if kind == "DEP":
        return dig(json.loads((ROOT / "design/deployment/deployment-design.json").read_text(encoding="utf-8")), rest), "design/deployment/deployment-design.json › " + rest
    if kind == "OBS":
        return dig(json.loads((ROOT / "observability/observability-design.json").read_text(encoding="utf-8")), rest), "observability/observability-design.json › " + rest
    if kind == "PRD":
        return prd[rest], f"requirement {rest}"
    if kind == "NA":
        return next(x["decision"] for x in nas if x["id"] == rest), f"register {rest}"
    if kind == "REC":
        r = next(x for x in recs if x["id"] == rest)
        return f"{r['statement']} Target: {r['threshold']} ({r['conditions']}).", f"register {rest}"
    if kind == "HO":
        h = next(x for x in n["handoffs"] if x["id"] == rest)
        return f"{h['item']} (to {h['to']}, {h['status']})", f"design/nfr/nfr-design.json › handoffs › {rest}"
    if kind == "RULE":
        r = next(x for x in n["baseline_nfr_register"]["rules"] if x["id"] == rest)
        return r["rule"], f"register rule {rest}"
    if kind == "CA":
        v = n["current_alignment_2026_12"][rest]
        return " ".join(str(v[x]) for x in ("check", "now", "resolution") if x in v), f"design/nfr/nfr-design.json › current_alignment_2026_12 › {rest}"
    if kind == "COUNT" and rest == "rationale":
        missing = [r["id"] for r in recs if not r.get("rationale")]
        return f"{len(recs) - len(missing)} of {len(recs)} records carry a rationale" + (f"; missing: {', '.join(missing)}" if missing else "") + "; the register approver is the Developer (who asked for every number)", "register records (counted)"
    if kind == "COUNT" and rest == "traceability":
        import csv
        rows = [r for r in csv.DictReader(open(ROOT / "docs/planning/traceability-matrix.csv", encoding="utf-8")) if r["Kind"] == "nfr"]
        ids = {r["ID"] for r in rows}
        missing = [r["id"] for r in recs if r["id"] not in ids]
        return f"{len(rows)} nfr rows in docs/planning/traceability-matrix.csv for {len(recs)} records" + (f"; missing: {', '.join(missing)}" if missing else "; every record has its row"), "docs/planning/traceability-matrix.csv (counted)"
    if kind == "NOTE":
        return "Note — " + rest, "this document"
    if kind == "OPEN":
        return "OPEN — " + rest, "this document"
    v = dig(n, rest)
    if isinstance(v, list):
        v = "; ".join(", ".join(f"{k}: {x[k]}" for x in [i] for k in x) if isinstance(i, dict) else str(i) for i in v)
    return v, "design/nfr/nfr-design.json › " + rest



def cell(v):
    return str(v if v not in (None, "") else "—").replace("|", "/").replace("\n", " ")


def build():
    n = json.loads(SRC.read_text(encoding="utf-8"))
    reg = n["baseline_nfr_register"]
    sec = reg["sections"]
    ov = n["overview_2026_12"]
    perf = n["performance_capacity_2026_12"]
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    cats = sec["4_categories"]
    recs = [r for c in cats for r in c["requirements"]]
    opened = [o for o in sec["6_open_targets"] if str(o.get("status", "")).upper() != "SIGNED"]
    signed = [o for o in sec["6_open_targets"] if str(o.get("status", "")).upper() == "SIGNED"]
    prd_n = len(json.loads((ROOT / "docs/requirements/dk_bond_tracker_global_prd_20261130.json").read_text(encoding="utf-8"))["requirements"])
    nas = [a for c in cats for a in c["na"]]
    L = []
    a = L.append
    a("# Non-functional requirements — DK Bond Tracker")
    a("")
    a("| | |")
    a("|---|---|")
    a(f"| Version | {VERSION} · {DATE} · PROVISIONAL (final signature at step 6.2) |")
    a(f"| Source | GENERATED by `docs/reviews/requirements/gen_nfr_requirements.py` from `design/nfr/nfr-design.json` {released(n['version'])} › register `{reg['id']}` {released(reg['version'])} (locked: `design/nfr/lock-record.json` {released(lock.get('version', '—'))}). Change the register, never this file |")
    a(f"| Owner | the Developer approves every target; category owners in §9 |")
    a(f"| Counts | {len(recs)} measurable requirements · {len(nas)} not-a-concern decisions · {len(cats)} ISO/IEC 25010:2023 categories · {len(opened)} open sign-off items ({', '.join(o['id'] for o in opened)}) and {len(signed)} signed ({', '.join(o['id'] for o in signed)}) |")
    a("")
    a("## 1. Scope, platforms, usage and laws")
    a("")
    a(f"- **In scope:** " + "; ".join(sec["1_scope"]["in_scope"]))
    a(f"- **Out of scope:** " + "; ".join(sec["1_scope"]["out_of_scope"]) + f" (register wording of {reg['date']}; the global PRD now has {prd_n} product requirements)")
    a(f"- **Platforms and constraints:** {ov['constraints']}")
    a("- **Minimum Android level, open:** NFR-CMP-001 says Android 7.0 (API 24, the legacy build); the Android area document (`docs/requirements/dk_bond_tracker_android_psrs_20261109.json`) tests on Android 9+, and the context of use says Android 9+. The Developer confirms the level at the first build (NFR-P1, NFR-P2); until then API 24 is the floor that is tested.")
    a(f"- **Context of use and usage estimates:** {ov['context_of_use']} Users at launch and after 12 months: 1 (the owner; no accounts). Peak concurrency: {perf['capacity']['concurrency']} Region: India.")
    a(f"- **Laws that set quality floors:** {ov['legal_obligations']} (law screen: `docs/planning/problem.md`).")
    a(f"- **Stakeholders consulted:** {ov['stakeholders_owners']} Operations, security, support, accessibility and product are all roles of the one owner (`docs/planning/stakeholders.md`); the Developer's rulings are the recorded session (register approver: {reg['approver']}).")
    a("")
    a("## 2. Order of work")
    a("")
    a("Quality goals → category registry → targets per category → owners and priorities → verification method → approval and baseline. "
      f"Reading order of the design: {ov['read_order']}")
    a("")
    a("## 3. Top quality goals and quality tree")
    a("")
    a(f"**Ranking:** {ov['priority_tradeoffs']['ranking']}")
    a("")
    a("| Quality | Scenario | Importance | Difficulty |")
    a("|---|---|---|---|")
    for u in ov["utility_tree"]:
        a(f"| {cell(u['quality'])} | {cell(u['scenario'])} | {cell(u['importance'])} | {cell(u['difficulty'])} |")
    a("")
    a("| Scenario | Source | Stimulus | Environment | Response | Response measure (requirements) |")
    a("|---|---|---|---|---|---|")
    for s in ov["scenarios"]:
        a(f"| {cell(s['id'])} | {cell(s.get('source'))} | {cell(s.get('stimulus'))} | {cell(s.get('environment'))} | {cell(s.get('response'))} | {cell(s.get('measure'))} |")
    a("")
    a("### Category registry, owners and priorities")
    a("")
    a("| ISO/IEC 25010:2023 category | Verdict | Owner | Requirements | Must | Should | Not a concern |")
    a("|---|---|---|---|---|---|---|")
    for c in cats:
        pr = [str(r.get("priority", "")) for r in c["requirements"]]
        a(f"| {c['iso']} | {c['verdict']} | {c['owner']} = {OWNER_ROLE.get(c['owner'], c['owner'])} | {len(c['requirements'])} | {sum(x.startswith('Must') for x in pr)} | {sum(x.startswith('Should') for x in pr)} | {len(c['na'])} |")
    a("")
    a("Must = blocks the release exit gate; Should = tracked and degrades gracefully (register NFR.12). Priority is set with the target, never during an incident.")
    a("")
    a("## 4. One measurable form")
    a("")
    a(f"Every requirement uses the register template: {sec['2_method']['record_template']}. In the tables below: **Scale** = the metric that is counted, **Meter** = how and where it is measured, **Target** = the threshold (number, unit, percentile), **Condition** = load, device and state.")
    a("")
    a(f"Levels: {ov['levels']} Metric definitions: {ov['metric_definitions']}")
    a("")
    a("## 5. Reference conditions")
    a("")
    a(f"- **Device, network and data:** {ov['context_of_use']}")
    a(f"- **Per call (loopback):** {perf['response_time']['api']}")
    a(f"- **Screens and start:** {perf['response_time']['screen']} {perf['response_time']['cold_start']}")
    a("- **Reference phone model:** not yet named — the Developer's phone model is asked (design handoff HO-NFR-04); every device target names \"reference device\" until then.")
    a("")
    a("## 6. Trade-offs decided")
    a("")
    for c in ov["priority_tradeoffs"]["decided_conflicts"]:
        a(f"- {c} (decided by the Developer's rulings)")
    a("")
    a("## 7. Baseline and feasibility")
    a("")
    a(f"- **Baseline:** {ov['current_state']}")
    a(f"- **Feasibility of the Must targets:** {ov['feasibility']} Budget: zero (no paid service).")
    a("")
    a("## 8. Current status of the register")
    a("")
    a("The approved register is carried unchanged; these notes from the locked design (`current_alignment_2026_12`) say how to read it today:")
    a("")
    for k, v in n["current_alignment_2026_12"].items():
        keys = [x for x in ("now", "check", "resolution") if x in v]
        txt = " ".join(str(v[x]) for x in keys) if keys else "; ".join(f"{x}: {v[x]}" for x in v if x != "baseline")
        a(f"- **{k.split('_', 1)[0]}** ({k.split('_', 1)[1].replace('_', ' ')}): {cell(txt)}")
    a("")
    a("## 9. Requirements by category")
    a("")
    a("Read every table with §8: for example NFR-REL-004 and the Drive half of NFR-REL-002 / REL-007 are inactive until the flag DRIVE_BACKUP is switched on (A2), and the NFR-UX-002 target in use is AA (A7).")
    a("")
    for c in cats:
        owner = OWNER_ROLE.get(c["owner"], c["owner"])
        a(f"### {c['iso']}")
        a("")
        a(f"Verdict: {c['verdict']} · owner: {c['owner']} = {owner}")
        a("")
        if c["requirements"]:
            a("| ID | Statement | Scale | Meter and verification | Target | Condition | Owner | Priority | Status |")
            a("|---|---|---|---|---|---|---|---|---|")
            for r in c["requirements"]:
                a(f"| {r['id']} | {cell(r.get('statement'))} | {cell(r.get('metric'))} | {cell(r.get('verification'))} | {cell(r.get('threshold'))} | {cell(r.get('conditions'))} | {c['owner']} | {cell(r.get('priority'))} | {cell(r.get('status'))} |")
            a("")
        for x in c["na"]:
            a(f"- **{x['id']}** (not a concern): {cell(x.get('decision'))}")
        if c["na"]:
            a("")
    a("## 10. Verification")
    a("")
    a(sec["5_verification_matrix"]["rule"])
    a("")
    a("| Requirements | Verified through |")
    a("|---|---|")
    for r in sec["5_verification_matrix"]["routing"]:
        via = cell(r.get('verify_via'))
        if "pending NFR-P4" in via and signed:
            via += f" (NFR-P4 signed {str(signed[0].get('signed_at', ''))[:10]}: the numbers are set)"
        a(f"| {cell(r.get('nfr_prefix'))} | {via} |")
    a("")
    a("Coverage floors are set once in the Test Plan (`docs/planning/test-plan.md` §8.1, per layer, never one number for the whole product); NFR-MNT-001 keeps the suite green and NFR-MNT-004 is the CI time budget.")
    a("")
    a("## 11. Sign-off items")
    a("")
    a("Open:")
    a("")
    for o in opened:
        a(f"- **{o['id']}** ({o.get('severity', '—')}, owner {o.get('owner', '—')}): {cell(o.get('item'))}")
    a("")
    a("Signed:")
    a("")
    for o in signed:
        a(f"- **{o['id']}** signed {str(o.get('signed_at', ''))[:10]}: {cell(o.get('item'))}")
    a("")
    a("## 12. Review")
    a("")
    q = sec["7_quarterly_review"]
    a(f"{q['rule']} Last review {q['last_review']}; next due {q['next_due']}. A changed target raises the register version and re-runs its proving tests.")
    a("")
    a("## 13. Difference from the checklist")
    a("")
    a("- IDs: the checklist asks for `NFR-NNN`. The register already uses `NFR-<category>-NNN` (for example NFR-PERF-001) in the traceability matrix, the Test Plan and the designs; renaming would break those links, so the category IDs stay. No ID is ever reused.")
    a("- One source: the register in the locked NFR design is the record; this document is generated from it, so the two cannot drift (`--check`).")
    a("")
    prd = {r["id"]: r["text"] for f in ("dk_bond_tracker_global_prd_20261130.json", "db_claude_core_rules_psrs_20261209.json")
           for r in json.loads((ROOT / "docs/requirements" / f).read_text(encoding="utf-8"))["requirements"]}
    a("## 14. Targets by checklist topic")
    a("")
    a("Each topic of the non-functional checklist (groups 7, 10, 11, 12 and 13) with what the locked designs set for it, quoted from its one source. \"Not applicable\" lines are decisions with their reason.")
    a("")
    for title, refs in TOPICS:
        a(f"### {title}")
        a("")
        for ref in refs:
            txt, where = topic_text(n, ref, sec, prd, recs, nas)
            a(f"- {cell(txt)} — *{where}*")
        a("")
    a("## 15. How the requirements are written, verified and kept")
    a("")
    a("Each topic of checklist groups 14–17 with the rule or design part that settles it, quoted from its one source.")
    a("")
    for title, refs in LIFECYCLE:
        a(f"### {title}")
        a("")
        for ref in refs:
            txt, where = topic_text(n, ref, sec, prd, recs, nas)
            a(f"- {cell(txt)} — *{where}*")
        a("")
    a("## 16. Approval and baseline")
    a("")
    a("| Role | Who | Decision | Date |")
    a("|---|---|---|---|")
    for role in ("Product owner", "Architect", "QA lead", "Operations lead"):
        a(f"| {role} | the Developer (one person holds every role, `docs/planning/stakeholders.md`) | approved — PROVISIONAL, recorded by Claude under the Developer's delegation; final signature at step 6.2 | {DATE} |")
    a("")
    a("- Every applicable category has a live number and an owner (§3, §9); the sign-off items still open are listed in §11, the handoffs in §14 and §15.")
    a("- Locks: pass 1 `docs/planning/locks/non-functional-pass1-v0.1.0.json`; whole document `docs/planning/locks/non-functional-requirements-v0.3.0.json`. The register itself is locked by `design/nfr/lock-record.json`.")
    a("- Baseline: this document is baselined with the requirements at step 4.3; the baseline tag is the release tag of the landing that carries it (tags are made only by release.yml).")
    a("- Design · Non-functional Design allocates these targets; it was written from the same register and is locked (`design/nfr/`).")
    a("")
    return "\n".join(L)


def main():
    text = build()
    if "--check" in sys.argv:
        ok = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("non-functional requirements: " + ("current" if ok else "stale — run without --check"))
        return 0 if ok else 1
    OUT.write_text(text, encoding="utf-8")
    print(f"non-functional requirements written: {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
