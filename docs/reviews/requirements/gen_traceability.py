#!/usr/bin/env python3
"""Traceability matrix (requirements checklist 02 documentation, Traceability).

docs/planning/traceability-matrix.json is ONE living file with a row for every feature and every requirement of
every kind. The tool rebuilds every column from its source on every run; nothing is typed into the matrix by hand:

  feature      docs/planning/feature-inventory.json  (+ components, operations, tables from feature-component-map.json)
  requirement  docs/planning/dk_bond_tracker_global_rtm_20261130.json  (attributes from the PRD and the core data rules)
  nfr          design/nfr/nfr-design.json  baseline NFR register
  security     design/security/security-design.json  security requirements SEC-nn
  interface    design/integration/catalog.json  outside interfaces IF-EXT-nnn (design seams)
               docs/planning/interface-requirements.json  interface requirements IR-NNN (§4 inventory, §10 proof)
  constraint   docs/planning/design-constraints.json  design constraints DC-NNN (§3 registry)

  Test file            the tests that name the number, or a test case (TC-n) whose row in a spec names it, or the tests of a
                       feature that a spec links to it (row "Linked requirements")
  GitHub Issue, Defect, Build/Commit, Test result date   docs/build/change-links.json (config/scripts/gen_change_links.py)
                       no release of its own: the newest release that changed one of its tests; every merge needs green tests
  Status Verified, Verified against version              "accepted" in docs/build/features/FEAT-NNN/build-gate.json
  Status Implemented, Partial   a feature with released tests: Implemented when docs/build/feature-order.json says done, Partial
                       while it is in build or has an open defect. A requirement stays Draft: a test that names it proves a part of it

    python3 -B docs/reviews/requirements/gen_traceability.py          # write
    python3 -B docs/reviews/requirements/gen_traceability.py --check  # fail when stale or a gap rule breaks
"""
import csv, io, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_security_requirements import VERIFY  # one source for the SEC verification methods
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "config/scripts"))
from check_tracking import CASE, TEST_NAME, expand, product_links  # one reading of specs and test names
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/records"))
import record_text as rt


def spec_cases(fid):
    """The test cases of the feature's spec (docs/specs/FEAT-NNN.json §8), or the note that the spec comes in the feature loop."""
    p = Path(__file__).resolve().parents[3] / "docs/specs" / f"{fid}.json"
    if not p.exists():
        for group in sorted(P("docs/planning").glob("watchlist-*.json")):  # a short spec that holds several features
            ids = [int(n) for n in re.findall(r"^\| " + re.escape(fid) + r"\.TC-(\d+) \|", rt.text(group), re.M)]
            if ids: return f"{fid}.TC-{min(ids)} … TC-{max(ids)} (docs/planning/{group.name})"
        own = "".join(rt.text(t) for t in (P("apps/frontend/test")).rglob(f"{fid.replace('-', '').lower()}_*.dart"))
        ids = [int(n) for n in re.findall(r"\bTC-(\d+)", own)]
        return f"{fid}.TC-{min(ids)} … TC-{max(ids)} (size S: in the tests)" if ids else "— (written with the feature spec)"
    ids = [int(n) for n in re.findall(r"^\| " + re.escape(fid) + r"\.TC-(\d+) \|", rt.text(p), re.M)]
    return f"{fid}.TC-{min(ids)} … TC-{max(ids)} (docs/specs/{fid}.json §8)" if ids else "— (written with the feature spec)"

ROOT = Path(__file__).resolve().parents[3]
P = lambda p: ROOT / p
OUT = "docs/planning/traceability-matrix.json"
VERSION = "1.5.0+feature-spec-test-cases"

COLS = ["ID", "Kind", "Requirement version", "Description", "Source", "Design element", "Verification method",
        "Test case", "Test file", "GitHub Issue", "Status", "Defect", "Owner", "Build/Commit", "Test result date",
        "Verified against version", "Note"]
# App test folders (design-stage tests under design/ trace to the design's own rules, not to matrix rows).
TEST_DIRS = ["tests", "apps/frontend/test", "apps/frontend/integration_test", "apps/backend/tests"]
TEST_EXEMPT = {"apps/frontend/test/widget_test.dart": "tests the first thin slice (app, engine and database start together), not a feature; replaced with the app shell in step 3"}
# database design proof tests, moved on 2026-12-21 from design/db/physical/tests/ (folder plan 2.5.545, CR-021); they prove the
# locked schema, not a feature, and are traced in design/db/coverage/, so they name no matrix row
TEST_EXEMPT.update({f"tests/integration/{n}.py": "database design proof test (CR-021); traced in design/db/coverage/" for n in (
    "test_p2_rules", "test_p3_indexes", "test_p4_views", "test_p5_storage", "test_p6_migrations", "test_p8_examples",
    "test_p9_concurrency", "test_p9_layout", "test_p9_lint", "test_p10_restore_volume", "test_p11_cr009")})
TEST_EXEMPT["tests/integration/test_build_records.py"] = "tests the record checker tools/build-plan/check_build_records.py, not an app feature"
TEST_EXEMPT["tests/integration/test_security_script.py"] = "tests who made the check programs, config/scripts/security.sh, not an app feature"
TEST_EXEMPT["tests/integration/test_planted_mistakes.py"] = "the mistakes that the auditors planted in the checks of a change, not an app feature"
TEST_EXEMPT["tests/integration/test_origin.py"] = "tests the check of the makers' signatures, config/scripts/check_origin.py, not an app feature"
TEST_EXEMPT["tests/integration/test_settings_list.py"] = "tests the list of settings, tools/be-design/gen_settings.py, not an app feature"
TEST_EXEMPT["tests/integration/test_red_first.py"] = "tests the check of repairs, config/scripts/check_red_first.py, not an app feature"
TEST_EXEMPT["tests/integration/test_workshop_kit.py"] = "tests the check of the tools kit, tools/build-plan/check_kit.py, not an app feature"
TEST_EXEMPT["tests/integration/test_kit_audit.py"] = "tests the program of the kit audit, tools/build-plan/kit_audit.py, not an app feature"
TEST_EXEMPT["tests/integration/test_release_look.py"] = "tests the look at all checks before a release, config/scripts/check_green.py, not an app feature"
TEST_EXEMPT["tests/integration/test_version_robot.py"] = "tests the version robot, tools/versioning/robot.py, not an app feature"
TEST_EXEMPT["tests/integration/test_guard_of_the_version_robot.py"] = "tests guard G-008 of the pull requests, .agents/guards/run.py, not an app feature"
TEST_EXEMPT["tests/integration/test_part_lists.py"] = "tests the reader of every list of parts, tools/stack/part_lists.py, not an app feature"
TEST_EXEMPT["tests/integration/test_library_changes.py"] = "tests the records of new, raised and removed libraries, tools/stack/check_library_changes.py, not an app feature"
TEST_EXEMPT["tests/integration/test_contract_lists.py"] = "tests the lists of error codes and page calls, config/scripts/check_contract_lists.py, not an app feature"
TEST_EXEMPT["tests/integration/test_sql_texts.py"] = "tests the check of fixed SQL texts, config/scripts/check_sql.py, not an app feature"
TEST_EXEMPT["tests/integration/test_table_owners.py"] = "tests the check of the writers of each table, config/scripts/check_table_owners.py, not an app feature"
TEST_EXEMPT["tests/integration/test_nodes.py"] = "tests the check of the architecture IDs, config/scripts/check_nodes.py, not an app feature"
TEST_EXEMPT["tests/integration/test_library_doors.py"] = "tests the doors of the outside libraries and the settings file, not an app feature"
TEST_EXEMPT["tests/integration/test_matrix_links.py"] = "tests how the matrix is filled from links, not an app feature"
TEST_EXEMPT["tests/integration/test_part_pages.py"] = "tests the pages of the parts in use, tools/stack/gen_part_pages.py, not an app feature"
TEST_EXEMPT["tests/integration/test_library_options.py"] = "tests the facts of the options we did not choose, tools/stack/gen_library_options.py, not an app feature"
TEST_EXEMPT["tests/integration/test_library_marks.py"] = "tests the marks of the parts of other people, tools/stack/gen_library_marks.py, not an app feature"
TEST_EXEMPT["tests/integration/test_records.py"] = "tests the list of code and its records, config/scripts/check_records.py, not an app feature"
TEST_EXEMPT["tests/integration/test_issue_number.py"] = "tests the check of the issue number in commits, branches and pushes, config/scripts/issue_number.py, not an app feature"
TEST_EXEMPT["tests/integration/test_change.py"] = "tests the check of issue, form and approval, config/scripts/check_change.py, not an app feature"
TEST_EXEMPT["tests/integration/test_closed_faults.py"] = "tests the check of the old closed faults, config/scripts/check_closed_faults.py, not an app feature"
TEST_EXEMPT["tests/integration/test_old_faults.py"] = "tests the repairs of nine old faults of the old web app, which is gone, not an app feature"
TEST_EXEMPT["tests/integration/test_given_up.py"] = "tests the search for parts given up by their makers, config/scripts/given_up.py and the job of weekly.yml, not an app feature"
TEST_EXEMPT["tests/integration/test_same_app.py"] = "tests the comparison of the real app with the tried TEST app, config/scripts/check_same_app.py, not an app feature"
TEST_EXEMPT["tests/integration/test_product_audit.py"] = "tests the comparison of a version with the running app, config/scripts/check_product_audit.py, not an app feature"
TEST_EXEMPT["tests/integration/test_contract_rules.py"] = "tests the planted mistakes of the contract check, config/scripts/check_contract_rules.py, not an app feature"
TEST_EXEMPT["tests/integration/test_ask_web.py"] = "tests how the check programs ask the registries, config/scripts/ask_web.py, not an app feature"
TEST_EXEMPT["tests/integration/test_packed_engine.py"] = "tests the packing of the engine and the look into the finished app, config/scripts/pack_engine.py, not an app feature"
TEST_EXEMPT["tests/integration/test_built_app.py"] = "tests the look into the finished app, config/scripts/check_built_app.py, not an app feature"
TEST_EXEMPT["tests/integration/test_find_library.py"] = "tests the search through the parts lists, config/scripts/find_library.py, not an app feature"
TEST_EXEMPT["tests/integration/test_two_lists_of_libraries.py"] = "tests the list of libraries in the component inventory, docs/reviews/requirements/gen_handoff_files.py, not an app feature"
TEST_EXEMPT["tests/integration/test_stack_checks.py"] = "tests the stack checkers in tools/stack/, not an app feature"
TEST_EXEMPT["tests/integration/test_layer_rules.py"] = "tests the layer rules and config/scripts/gen_layer_rules.py, not an app feature"
TEST_EXEMPT["tests/integration/test_app_import_rules.py"] = "tests the import rules of the app, not an app feature"
TEST_EXEMPT["tests/integration/test_release_lists.py"] = "tests the release tool tools/versioning/release.py, not an app feature"
TEST_EXEMPT["tests/integration/test_tracking.py"] = "tests the check of the numbers, config/scripts/check_tracking.py, not an app feature"
TEST_EXEMPT["tests/integration/test_record_text.py"] = "tests the form of every written record, tools/records/record_text.py, not an app feature"
TEST_EXEMPT["tests/integration/test_record_forms.py"] = "tests the form of every record and the pages built from records, tools/records/, not an app feature"
TEST_EXEMPT["tests/integration/test_adrs.py"] = "tests the check of the decision records, design/architecture/adr/check_adrs.py, not an app feature"
TEST_EXEMPT["tests/integration/test_documents.py"] = "tests links, vague words, programs and code examples of the documents, tools/records/check_documents.py, not an app feature"
TEST_EXEMPT["tests/integration/test_formats.py"] = "tests which file may have which format, tools/records/check_formats.py, not an app feature"
TEST_EXEMPT["tests/integration/test_document_list.py"] = "tests the list of all documents, tools/records/document_list.py, not an app feature"
TEST_EXEMPT["tests/integration/test_record_version.py"] = "tests the three fields of a version, tools/versioning/record_version.py, not an app feature"
TEST_EXEMPT["tests/integration/test_taken_numbers.py"] = "tests that a taken document number is refused, tools/versioning/check_versions.py, not an app feature"
TEST_EXEMPT["tests/integration/test_structure_in_worktree.py"] = "tests the folder check, config/scripts/check_structure.sh, not an app feature"
TEST_EXEMPT["tests/integration/test_lock_record_chain.py"] = "tests the check of the lock records, not an app feature"
TEST_EXEMPT["apps/frontend/test/core/widgets/start_page_test.dart"] = "tests the start and fault pages of the app shell, not one feature"
TEST_EXEMPT["apps/frontend/test/core/theme_fonts_test.dart"] = "tests the fonts of the app theme, not a feature"
TEST_EXEMPT["apps/frontend/test/core/widgets/app_frame_test.dart"] = "tests the frame around every page (AF-A1 to AF-A11); each test carries its FEAT-001 number"
TEST_EXEMPT["apps/frontend/test/core/widgets/glass_title_test.dart"] = "tests the moving name in the top bar of every page (AF-A1); each test carries its FEAT-001 number"
TEST_EXEMPT["apps/frontend/test/core/router/app_router_test.dart"] = "tests the bottom menu, the More sheet and Back for every page, not one feature"
TEST_EXEMPT["apps/frontend/test/core/widgets/app_lock_test.dart"] = "tests the app lock around every page (SEC-02), not one feature"
TEST_EXEMPT["apps/frontend/test/core/network/api_client_test.dart"] = "tests the one client of all features: time limits, repeats, errors"
TEST_EXEMPT["apps/frontend/test/core/network/generated/engine_api_test.dart"] = "generated: every operation of the contract once, not one feature"
TEST_EXEMPT["apps/backend/tests/test_secret_store.py"] = "tests the engine side of the safe storage for secrets, not one feature"
TEST_EXEMPT["apps/frontend/test/core/storage/shell_log_test.dart"] = "tests the log of the app itself (HO-OBS-04), not one feature"
TEST_EXEMPT["apps/frontend/test/core/storage/secret_store_test.dart"] = "tests the app side of the safe storage for secrets, not one feature"
TEST_EXEMPT["apps/backend/tests/test_engine_start.py"] = "tests the engine start that every feature uses, not one feature"
TEST_EXEMPT["apps/frontend/test/core/network/engine_test.dart"] = "tests the engine start that every feature uses, not one feature"
TEST_EXEMPT["tests/integration/test_git_hooks.py"] = "tests the checks before a commit, not one feature"
TEST_EXEMPT["tests/integration/test_code_rules.py"] = "tests the code rules of the build, not one feature"
TEST_EXEMPT["tests/integration/test_licences.py"] = "tests the licence check of the build, not one feature"
TEST_EXEMPT["tests/integration/test_settings.py"] = "tests the settings check of the repository, not one feature"
TEST_EXEMPT["tests/integration/test_verify_release.py"] = "tests the release check of the app files, not one feature"
TEST_EXEMPT["tests/integration/test_supply_chain.py"] = "tests the supply chain check of the repository, not one feature"
TEST_EXEMPT["tests/integration/test_release_files.py"] = "tests the parts list and the notice of the release, not one feature"
TEST_EXEMPT["tests/integration/test_second_person.py"] = "tests the check of the second person, config/scripts/second_person.py, not one feature"
TEST_EXEMPT["tests/integration/test_feature_checklists.py"] = "tests the checker of the feature records with two features as examples, not an app feature"
TEST_EXEMPT["tests/integration/test_trials.py"] = "tests the numbers of the library trials, docs/stack/trials.json, not an app feature"
TEST_EXEMPT["tests/integration/test_journeys_script.py"] = "tests how config/scripts/journeys.sh answers the System UI of the emulator, not an app feature"
# Tests of our own checkers: the numbers in them are planted examples, so they prove no requirement.
PLANTED = {f"tests/integration/test_{name}.py" for name in (
    "build_records", "change", "closed_faults", "documents", "feature_checklists", "matrix_links", "planted_mistakes",
    "record_forms", "records", "settings_list", "stack_checks", "tracking",
)}
STATUS = {"Draft", "Implemented", "Partial", "Verified", "Deferred", "Retired"}
RTM_STATUS = {"accepted": "Draft", "on_hold": "Deferred", "superseded": "Retired"}
# Engine features: their job (design/backend/async-jobs/async-catalog.json) and the database CRUD row that realises it.
ENGINE_JOB = {"FEAT-231": ("midnightJobRun", "SYS-MIDNIGHT"), "FEAT-232": ("alertRules", "SYS-ALERT-RULES"),
              "FEAT-233": ("alertEmailCopy", None), "FEAT-234": ("updateCheck", "CON-checkUpdates"),
              "FEAT-235": ("feedbackOutboxRelay", "CON-sendFeedback"), "FEAT-236": ("firstStart", "SYS-INSTALL SYS-LEGACY-IMPORT"),
              "FEAT-237": ("triggerSync (SyncService.trigger_sync)", "SYS-FETCH-MERGE"), "FEAT-238": ("autoFetchSync", None),
              "FEAT-239": ("watchlistExpiry", None)}


def crud_tables(row_ids):
    """The tables of one or more database CRUD rows (space-separated ids), letters joined in CRUD order."""
    found, ids = {}, row_ids.split()
    for r in rt.rows(P("design/db/coverage/crud-matrix.json")):
        if r["feature_id"] in ids:
            for k, v in r.items():
                if k not in ("feature_id", "feature", "build_order", "page", "note") and v:
                    found[k] = "".join(sorted(set(found.get(k, "")) | set(v), key="CRUD".index))
    return ", ".join(f"{k}:{v}" for k, v in found.items()) or None


def fp(*parts):
    """Requirement version of one row: a short fingerprint of its own text, so only a real change makes a link suspect."""
    import hashlib
    return "text " + hashlib.sha256(" | ".join(str(x) for x in parts).encode("utf-8")).hexdigest()[:10]


def load(p):
    return rt.load(P(p))


def walk(x, pred):
    if isinstance(x, dict):
        if pred(x):
            yield x
        for v in x.values():
            yield from walk(v, pred)
    elif isinstance(x, list):
        for v in x:
            yield from walk(v, pred)


def fids(text):
    """FEAT-NNN in every way a test writes it: FEAT240, feat240_, FEAT-240."""
    return re.sub(r"(?i)(?<![a-z0-9])feat[-_]?(\d{3})(?!\d)", r" FEAT-\1 ", text)


def specs():
    return [rt.text(p) for p in [*sorted(P("docs/specs").glob("FEAT-*.json")), *sorted(P("docs/planning").glob("watchlist-*.json"))]]


def linked_requirements(texts):
    """feature -> the numbers that a spec links to all its tests."""
    out = {}
    for text in texts:
        for line in re.findall(r"(?m)^(?:\| |\*\*)Linked requirements(?: \| |\*\*: )(.*?)(?: \|)?$", text):
            for part in line.split(" · "):
                fid, _, rest = part.partition(": ")
                out.setdefault(fid, set()).update(expand(rest))
    return out


def tests_by_number(known, texts):
    """number of the matrix -> its test files."""
    out, cases = {}, {}
    for folder in TEST_DIRS:
        for f in sorted(P(folder).rglob("*")) if P(folder).exists() else []:
            if not f.is_file() or not re.search(r"(^(test|live)_.*\.py|_test\.dart)$", f.name):
                continue
            name, text = f.relative_to(ROOT).as_posix(), rt.text(f)
            if name in PLANTED:
                continue
            own = set(re.findall(r"FEAT-\d{3}", fids(f.name)))
            for number in set(re.findall(r"(?<![A-Z0-9-])[A-Z]+(?:-[A-Z]+)*-[A-Z]?\d+(?!\d)", fids(f.name + " " + text))) & known:
                out.setdefault(number, set()).add(name)
            for match in TEST_NAME.finditer(text):
                title = fids(match[1] or match[2] or match[3])
                for fid in set(re.findall(r"FEAT-\d{3}", title)) or own:
                    for number in CASE.findall(title):
                        cases.setdefault((fid, int(number)), set()).add(name)
            if own & set(re.findall(r"FEAT-\d{3}", fids(text))):
                for fid in own:
                    for number in CASE.findall(text):
                        cases.setdefault((fid, int(number)), set()).add(name)
    for text in texts:
        links = product_links(text)
        points = {(f, k): expand(row) | links.get(k, set()) for f, k, row in re.findall(r"(?m)^\| (FEAT-\d{3})\.((?:FR|XC|AC)-\d+) \| (.*) \|$", text)}
        for fid, number, row in re.findall(r"(?m)^\| (FEAT-\d{3})\.TC-(\d+) \| (.*) \|$", text):
            named = expand(row)
            for one in {*named, *(x for k in named for x in links.get(k, set()) | points.get((fid, k), set()))} & known:
                if not one.startswith("FEAT-"):
                    out.setdefault(one, set()).update(cases.get((fid, int(number)), ()))
    for fid, wanted in linked_requirements(texts).items():
        for one in wanted & known:
            out.setdefault(one, set()).update(out.get(fid, ()))
    return out


def accepted():
    """feature -> the Developer's acceptance: day, build and the requirement version that was accepted."""
    out = {}
    for f in sorted(P("docs/build/features").glob("FEAT-*/build-gate.json")):
        if one := rt.load(f).get("accepted"):
            out[f.parent.name] = one
    return out


def evidence(rows):
    """Fills the columns of proof from the tests, the change links and the acceptances."""
    known, texts, history = {r["ID"] for r in rows}, specs(), load("docs/build/change-links.json")
    tests, links, yes = tests_by_number(known, texts), history["links"], accepted()
    built = {f["feature"]: {"done": "Implemented", "in build": "Partial"}.get(f["status"]) for f in load("docs/build/feature-order.json")["features"]}
    feature_of = {}
    for fid, wanted in linked_requirements(texts).items():
        for one in wanted:
            feature_of.setdefault(one, fid)
    for r in rows:
        files = sorted(tests.get(r["ID"], ()))
        link = links.get(r["ID"]) or links.get(feature_of.get(r["ID"]), {})
        if files and not link.get("release"):
            newest = max((history["tests"][f] for f in files if f in history["tests"]), key=lambda one: one["pull_request"], default={})
            link = {**link, **newest}
        r["Test file"] = "; ".join(files) or "—"
        r["GitHub Issue"] = ", ".join(f"#{n}" for n in link.get("issues", [])) or "—"
        r["Defect"] = ", ".join(f"#{n}" for n in link.get("defects", [])) or "—"
        r["Build/Commit"] = (link.get("release") if files else None) or "—"
        r["Test result date"] = link["day"] if files and link.get("release") else "—"
        r["Verified against version"] = "—"
        if r["Status"] == "Draft" and r["Build/Commit"] != "—" and built.get(r["ID"]):
            r["Status"] = built[r["ID"]]
        if one := yes.get(r["ID"]):
            r.update({"Status": "Verified", "Build/Commit": one["build"], "Test result date": one["day"], "Verified against version": one["requirement_version"]})
        if files and r["Defect"] != "—" and r["Status"] in ("Draft", "Implemented", "Verified"):
            r["Status"] = "Partial"


def build():
    rows = []
    # features
    fmap = {r["Feature ID"]: r for r in rt.rows(P("docs/planning/feature-component-map.json"))}
    for f in rt.rows(P("docs/planning/feature-inventory.json")):
        m = fmap.get(f["Feature ID"])
        if m:
            design = f"components {m['Components Used']}; {m['API Endpoint']}; tables {m['DB Table(s)']}"
        else:
            job, crud = ENGINE_JOB[f["Feature ID"]]
            tabs = crud_tables(crud) if crud else None
            design = f"job {job} (design/backend/async-jobs/async-catalog.json); " + (f"tables {tabs} (database CRUD row {crud})" if tabs else "tables: none of its own (see the job's consumer)") + "; no screen"
        rows.append({"ID": f["Feature ID"], "Kind": "feature", "Requirement version": fp(f["Feature Name"], f["One-sentence description"], f["Page"], f["Depends On"]),
                     "Description": f"{f['Feature Name']} — {f['One-sentence description']}", "Source": f["Source"],
                     "Design element": design,
                     "Verification method": "test (widget or integration test per the Test Plan levels L2 / L3)" + (" and review (AGY first, Kimi last, high risk)" if f["Risk class"] == "High" else ""),
                     "Test case": spec_cases(f["Feature ID"]), "Status": f["Status"], "Owner": f["Owner"],
                     "Note": f"risk {f['Risk class']}; priority {f['Priority']}"})
    # requirements (RTM) with attributes from the PRD and the core data rules
    attrs = {}
    for p in ("docs/planning/dk_bond_tracker_global_prd_20261130.json", "docs/planning/db_claude_core_rules_psrs_20261209.json"):
        d = load(p)
        for r in d["requirements"]:
            attrs[r["id"]] = (r, p.split("/")[-1], rt.rv.joined(d))
    for r in load("docs/planning/dk_bond_tracker_global_rtm_20261130.json")["rows"]:
        a, f, v = attrs[r["requirement_id"]]
        rows.append({"ID": r["requirement_id"], "Kind": "requirement", "Requirement version": f"{fp(r['requirement_text'], a.get('acceptance_criteria', ''))} · changed {a.get('changed', '—')}",
                     "Description": r["requirement_text"], "Source": a.get("source", "—"),
                     "Design element": ("contract: " + ", ".join(r["contract_items"])) if isinstance(r["contract_items"], list) else r["contract_items"],
                     "Verification method": a.get("verification_method", "—"), "Test case": r["test_case_id"],
                     "Status": RTM_STATUS[r["status"]], "Owner": a.get("owner", "Developer"),
                     "Note": f"area {r['area']}; phase {r['phase']}; priority {a.get('priority', '—')}; covers {r['covers']}"})
    # non-functional
    nfr = load("design/nfr/nfr-design.json")
    for n in walk(nfr, lambda x: re.fullmatch(r"NFR-[A-Z]+-\d{3}", str(x.get("id", ""))) and "statement" in x):
        rows.append({"ID": n["id"], "Kind": "nfr", "Requirement version": fp(n["statement"], n.get("metric"), n.get("threshold"), n.get("conditions")),
                     "Description": f"{n['statement']} (metric: {n.get('metric', '—')}; threshold: {n.get('threshold', '—')})",
                     "Source": f"NFR register (design/nfr/nfr-design.json), status {n.get('status', '—')}; need: {n.get('rationale', '—')}",
                     "Design element": f"— (not yet linked to a design element; register coverage: {n.get('coverage', '—')})",
                     "Verification method": n.get("verification", "—"), "Test case": "— (Test Plan §9)",
                     "Status": "Retired" if n.get("status", "").startswith("retired") else "Draft", "Owner": "Developer", "Note": f"priority {n.get('priority', '—')}"})
    # security
    sec = load("design/security/security-design.json")
    cur = sec.get("current_alignment_2026_12", {}).get("A16_requirement_wording", {}).get("requirements")
    base = {s["id"]: s for s in walk(sec["baseline_security_plan"], lambda x: re.fullmatch(r"SEC-\d+", str(x.get("id", ""))) and "text" in x)}
    for s in ([{**base.get(c["id"], {}), "text": c["text"], "maps_to": c["source"]} for c in cur] if cur else base.values()):
        rows.append({"ID": s["id"], "Kind": "security", "Requirement version": fp(s["text"]),
                     "Description": s["text"], "Source": s.get("maps_to", "—"), "Design element": "design/security/security-design.json controls",
                     "Verification method": VERIFY[s["id"]][0] + " — " + VERIFY[s["id"]][1] + " (Test Plan " + VERIFY[s["id"]][2] + ")",
                     "Test case": "— (Test Plan " + VERIFY[s["id"]][2] + ")", "Status": "Draft", "Owner": "Developer", "Note": "method from docs/planning/security-requirements.json §13"})
    # interfaces
    cat = load("design/integration/catalog.json")
    need = {}
    for m in fmap.values():
        for g in re.findall(r"(Source|GitHub Releases|Google|Feedback desk) gateway", m.get("Vendor", "")):
            need.setdefault(g, []).append(m["Feature ID"])
    GW = {"IF-EXT-001": ["Source"], "IF-EXT-002": ["Google"], "IF-EXT-003": ["GitHub Releases"], "IF-EXT-004": ["Google", "Feedback desk"]}
    seen = {}
    for s in cat["seams"]:
        seen.setdefault(s["interface_id"], []).append(s)
    for iid, ss in sorted(seen.items()):
        providers = ", ".join(sorted({x["provider"] for x in ss}))
        rows.append({"ID": iid, "Kind": "interface", "Requirement version": fp(*[ss[0].get(k) for k in ("purpose", "data_class", "style", "contract")]),
                     "Description": f"{ss[0]['purpose']} ({providers})",
                     "Source": ("needed by FEAT-163 (Google Drive backup, switched off until its proofs pass)" if iid == "IF-EXT-002" else
                                "needed by " + ", ".join(sorted({x for g in GW[iid] for x in need.get(g, [])})) + " (feature map Vendor column)") + "; design/integration/catalog.json",
                     "Design element": "; ".join(sorted({x.get('wrapper', '—') for x in ss})),
                     "Verification method": "test (contract tests against recorded fixtures, design/integration/fixtures)" + (" and review (privacy and security review, tier 1)" if any(x.get("tier") == "1" for x in ss) else ""),
                     "Test case": "— (Test Plan, interface level)", "Status": "Draft", "Owner": "Developer", "Note": f"{len(ss)} seam(s)"})
    # interface requirements IR-NNN (docs/planning/interface-requirements.json §4 inventory, §10 proof)
    ir_doc = rt.text(ROOT / "docs/planning/interface-requirements.json")

    def table(section):
        part = ir_doc.split(section, 1)[1].split("\n## ", 1)[0]
        lines = [l for l in part.splitlines() if l.startswith("| ")]
        head = [c.strip() for c in lines[0].strip().strip("|").split("|")]
        return {c[0]: dict(zip(head, c)) for c in ([x.strip() for x in l.strip().strip("|").split("|")] for l in lines[1:]) if c[0].startswith("IR-")}
    inv, stm = table("## 4. Interface inventory"), table("## 10. Interface statements")
    for iid, r in sorted(inv.items()):
        s = stm.get(iid, {})
        rows.append({"ID": iid, "Kind": "interface", "Requirement version": fp(*[r.get(k) for k in ("Name", "Type", "Direction", "Highest data class (fields)")], s.get("Protocol, data and direction"), s.get("Failure expectation")),
                     "Description": f"{r['Name']} ({r['Type']}, {r['Direction']})",
                     "Source": f"docs/planning/interface-requirements.json §4, §10; criticality {r['Criticality (journey that stops)']}",
                     "Design element": r["Detail designed in"] + ("" if r["Design ID"] in ("—", "") else f"; seam {r['Design ID']}"),
                     "Verification method": s.get("Proof", "—"),
                     "Test case": "— (Test Plan, interface level)", "Status": "Retired" if r["Status"].startswith("retired") else "Draft", "Owner": "Developer", "Note": f"status: {r['Status']}"})
    # design constraints DC-NNN (docs/planning/design-constraints.json §3 registry)
    dc_doc = rt.text(ROOT / "docs/planning/design-constraints.json")
    part = dc_doc.split("## 3. Registry", 1)[1].split("\n## ", 1)[0]
    lines = [l for l in part.splitlines() if l.startswith("| ")]
    head = [c.strip() for c in lines[0].strip().strip("|").split("|")]
    for l in lines[1:]:
        d = dict(zip(head, [c.strip() for c in l.strip().strip("|").split("|")]))
        if not d.get("ID", "").startswith("DC-"):
            continue
        rows.append({"ID": d["ID"], "Kind": "constraint", "Requirement version": fp(d["Constraint"], d["Category"], d["Source"], d["Status"]),
                     "Description": d["Constraint"], "Source": f"{d['Source']} (category {d['Category']}; docs/planning/design-constraints.json)",
                     "Design element": d["Impact"], "Verification method": d["Verification"],
                     "Test case": "— (review or check named in the registry)", "Status": "Draft", "Owner": "Developer",
                     "Note": f"status: {d['Status']}; review {d['Review date']}"})
    evidence(rows)
    return rows


def validate(rows):
    errs = []
    ids = [r["ID"] for r in rows]
    if len(ids) != len(set(ids)):
        errs.append("duplicate ID")
    feats = {r["Feature ID"] for r in rt.rows(P("docs/planning/feature-inventory.json"))}
    for r in rows:
        if r["Status"] not in STATUS: errs.append(f"{r['ID']}: status {r['Status']!r}")
        for k in COLS:
            if not str(r[k]).strip(): errs.append(f"{r['ID']}: blank {k}")
        if r["Status"] == "Verified" and (r["Test file"] in ("", "—") or r["Build/Commit"] in ("", "—")):
            errs.append(f"{r['ID']}: Verified without a test file and a build")  # Traceability 4.3, 6.2
        if r["Status"] == "Verified" and r["Verified against version"] != r["Requirement version"]:
            errs.append(f"{r['ID']}: suspect — verified against {r['Verified against version']!r}, requirement is now {r['Requirement version']!r}")  # 4.4
        if r["Status"] in ("Partial", "Verified") and r["Test file"] in ("", "—"):
            errs.append(f"{r['ID']}: {r['Status']} without a test file")  # 4.1, 4.2
        if r["Defect"] != "—" and r["Status"] == "Verified":
            errs.append(f"{r['ID']}: Verified with an open defect")  # Traceability 3.5
        if r["Kind"] == "feature" and r["ID"] not in feats:
            errs.append(f"{r['ID']}: not in the Feature Inventory")
    # 4.5 / 3.4: every app test file names the matrix row it verifies (its file name or a "traces:" line)
    ids = set(ids)
    for d in TEST_DIRS:
        for f in sorted(P(d).rglob("*")) if P(d).exists() else []:
            rel = f.relative_to(ROOT).as_posix()
            if not f.is_file() or not re.search(r"(^test_.*\.py|_test\.dart|\.test\.[jt]s)$", f.name) or rel in TEST_EXEMPT:
                continue
            text = re.sub(r"feat(\d{3})", r"FEAT-\1", f.name) + " " + "".join(f.read_text(encoding="utf-8", errors="ignore").splitlines(True)[:20])
            if not any(i in text for i in re.findall(r"[A-Z]+-[A-Z0-9-]*\d", text) if i in ids):
                errs.append(f"{rel}: test file names no matrix row (orphan test)")
    return errs


def to_csv(rows):
    b = io.StringIO()
    w = csv.DictWriter(b, COLS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return b.getvalue()


def main():
    rows = build()
    errs = validate(rows)
    text = to_csv(rows)
    old = rt.text(P(OUT)) if P(OUT).exists() else None
    for e in errs:
        print("ERROR", e)
    kinds = {}
    for r in rows:
        kinds[r["Kind"]] = kinds.get(r["Kind"], 0) + 1
    summary = " · ".join(f"{k} {v}" for k, v in kinds.items())
    if "--check" in sys.argv:
        print("traceability:", "stale" if text != old else "current", f"· {len(rows)} rows ({summary}) · {len(errs)} error(s)")
        sys.exit(1 if text != old or errs else 0)
    rt.save(P(OUT), text)
    print("traceability written", f"· {len(rows)} rows ({summary}) · {len(errs)} error(s)")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
