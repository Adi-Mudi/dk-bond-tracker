# 2026-12-10 — Select (house rules) review

- **Attendees:** db-claude lane (data modeller); AGY and OpenCode (independent reviewers, checklist batch 3).
- **Reviewed:** `design/db/conventions.md` against checklist S5 (Select): engine, naming, keys, types, time, money, encoding, diagram rules.
- **Findings:**
  - NFC normalisation was not locked;
  - the Select gate record was missing;
  - about 24 rules were not written (abbreviations, style guide, length, role prefix, `id` exceptions, enum styles, NOT NULL / booleans, currency, ms round trip, version window, colour map, notation, layout, contrast, import hand-check);
  - the conceptual title was v0.2.2;
  - the legends had no colour or line key;
  - the SVGs had no crow's-foot markers;
  - there was no linter.
- **Closure:**
  - all fixed in the batch 3 fix commit;
  - a found naming ambiguity (`is_*_on` booleans vs the `_on` date suffix) is recorded as a precedence rule (conventions §2);
  - the linter is `design/db/physical/tests/test_p9_lint.py`.
- **Owner confirmation:** pending. The developer signs the Select gate (conventions §9) after the re-audit.
