# Checklist audit · Batch 3 RE-AUDIT — DK Bond Tracker database design (db-claude lane)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any file, do not run git write commands, and do not touch the DrawDB MCP canvas. Report in your reply only.**

Everything in `design/db/checklist_audit/batch03_brief.md` still applies: the same checkpoints, the same rules, the same reply format. This is the re-audit after the fixes. Audit the HEAD of `db-claude` (report the hash).

## What changed since the first round
- **First-round reports:** `design/db/checklist_audit/reports/batch03_agy.txt`, `batch03_opencode.txt`.
- **Fix commit:** the HEAD commit named "checklist batch 3 fixes".
- **`design/db/conventions.md`** now writes every Select line:
  - §1 version window and upgrade owner;
  - §2 style guide, full words + abbreviation list, same concept = same name, no type names, ≤ 63 characters, role prefix, `id` exceptions, contract enum codes verbatim, the `is_` prefix over the `_on` suffix;
  - §3 NOT NULL and boolean defaults with the named exceptions, INR currency;
  - §4 NFC, collation, ms ↔ RFC 3339 round trip;
  - §6 notation, colour map, title format, layout, contrast (measured), the SQL import hand-check;
  - §9 Select gate record.
- **Diagrams (DrawDB MCP import → export):** the conceptual title is corrected to v0.2.3; all three legends carry the colour and line key; `design/db/erd/README.md` has the shared baseline and the level map.
- **SVGs** (`design/db/tools/gen_docs.py`): crow's-foot / bar / circle markers on both ends, and lines anchored on facing box sides and drawn beneath the boxes.
- **Linter:** `design/db/physical/tests/test_p9_lint.py` (names, lengths, abbreviations, no type names, prefixes, singular tables, STRICT, no REAL, types by suffix, booleans, NULL-safe dates).
- **Tests:** 89 OK. Review record: `docs/reviews/2026-12-10-db-select-conventions-review.md`.
- **The gate sign-off by the product owner / tech lead is PENDING** until this re-audit returns. Judge S5-7.3 / S5-7.6 by whether everything else is ready, and say so.

## Reply
Use exactly the format of the batch brief §4, with these TAG lines:
- AGY: `TAG: DB-CHECKLIST-B3-R2 <PASS|PASS-WITH-MINORS|FAIL>`
- OpenCode: `TAG: DB-CHECKLIST-B3-R2-OC <PASS|PASS-WITH-MINORS|FAIL>`
