# Contract fixtures (Layer 4 — external boundary)

Saved provider payloads for **offline contract tests** of IF-EXT-001..004 (depository/rating/exchange feeds, Drive, GitHub Releases, Gmail/SMTP).

- **Source of truth (one home):** `legacy/tests/bond_master/fixtures/` — 28 saved samples (NSDL, BSE, NSE, CRISIL, ICRA, CARE, Acuite, India Ratings, RSS, CDSL, blocked-page, etc.), probed live 2026-11-25/26.
- **This folder:** pointer only — fixtures are referenced, never copied (one-source rule, IR.2).
- **Use:** contract conformance tests replay these samples against the response JSON schemas (Test Plan TPL.5 offline rule; SEC-20 validation: timeout/bounds/retry mechanics live in code, never in the contract).

No live-site calls in tests (Test Plan TPL.5). The single NSDL_LIVE=1 opt-in smoke is excluded from the gate.
