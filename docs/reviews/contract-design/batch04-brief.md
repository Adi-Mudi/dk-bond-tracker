# Checklist audit · Contract design batch 4 — Stage 1 External API (S4, 160 checkpoints)

**Identical brief for both auditors (AGY and OpenCode). READ-ONLY: do not create, edit, move or delete any repository file, and do not run git write commands (scratch copies outside the repo are fine). Report in your reply only.**

Repository (absolute): `/mnt/Just_Do_It/02_Devp_Soft/01_Adi-Mudi/04_Bonds/01_excel_dashboard` · branch `contract-upgrade` · audit the HEAD when you start (report the hash).

## 0. Background
Same system and method as batch 1 (`docs/reviews/contract-design/batch01-brief.md` §0). Batches 1–3 passed with both auditors.
Print the checkpoints: `python3 -B docs/reviews/contract-design/show_batch.py 4` (checklist md5 `aaa57c731042dba2999955a41bd68819`).

## 1. What to audit
**All 160 checkpoints S4-L1-1.1 … S4-L4-12.3.** The author's verdict and evidence per row: `docs/reviews/contract-design/batch04-stage-1.json` (rows[]; counts pass 130, partial 13, n/a 11, pending 6).
Changed in this batch (`git diff 711a7ced -- contracts/`): `contracts/openapi.yaml` 0.4.0-dev.4 — WWW-Authenticate: DKBT-Nonce on all 48 401s; info.description paragraphs on transport and response headers, status codes not used on purpose (403, 428, 503, 426), 414 / 431, the in-flight Idempotency-Key rule; 9 identical 502 bodies now `$ref` components.responses.UpstreamFailed (EX-12 decided). `contracts/catalog.json`: EX-12, HO-CT-04, OD-1 additions, HO-CT-02 client generator. Changelogs.
Main sources: `contracts/openapi.yaml`, `contracts/shared-conventions.json`, `contracts/schemas/`, `contracts/api_style_selection.json`, `contracts/catalog.json` (exceptions EX-1…EX-12, open decisions OD-1…OD-4), `design/backend/api/api-outline.json`, `design/backend/api/api-detail.json`, `design/backend/auth-security/auth-detail.json`, `design/backend/locks/s4-api-pass1-v0.1.0.json`, `.github/workflows/contract-lint.yml`. Local checks you may run: parse, Spectral (`npx @stoplight/spectral-cli lint contracts/openapi.yaml --ruleset contracts/.spectral.yaml`), `~/go/bin/oasdiff breaking` against `git archive origin/feat contracts`.
Judge: is every pass true? Are the n/a and exception-backed rows (no path version / one APK EX-8, no HTTPS on loopback EX-7, 403 / 428 / 503 not used, If-None-Match not used) acceptable decisions, or real gaps? Is the WWW-Authenticate scheme value sound? Is anything wrong that the author marked pass?
Out of scope: later subtabs; the provider schemas (batch 8).

## 2. How to judge
As batch 1 §2.

## 3. Reply format (chat only) — compact
1. Audited commit. 2. Only rows you disagree with (id, your verdict). 3. Findings table: `# | id | PARTIAL/FAIL | REAL/MINOR | what is missing or wrong | evidence | suggested fix (file)`. 4. Counts (agreed / disagreed of 160). 5. Last line exactly: `TAG: CT-CHECKLIST-B4 <PASS|PASS-WITH-MINORS|FAIL>` (AGY) or `TAG: CT-CHECKLIST-B4-OC <…>` (OpenCode).
6. Delivery: send the complete reply to terminal **t29n** with `hc send t29n "$(cat <<'REPORT' … REPORT)"`, then stop.
