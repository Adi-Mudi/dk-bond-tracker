# Hand-over list — Verification (checklist S12-7.25)

Open after the design-time proofs; none is a design change. Items dropped without a target: 0.

| # | Item | Target / lane | Proof expected | Status |
|---|---|---|---|---|
| V1 | On-device GO run: fresh install, upgrade v001 → v002 test build, app smoke test, kill during write (conventions S10, physical P11, migrations M4) | Verification · build step 8 | run log in `evidence-pack.md` | open by phase |
| V2 | Timed restart and restore on the phone; per-release `p8_measure.py` + one real-phone restore (operations O4, O8) | Verification · build step 8, then each release | timings vs targets | open by phase |
| V3 | Engine rule tests and app data-acceptance tests `TC-*` (coverage H4, H9) | Back End + Verification | test run linked to requirement ids | open — backend lane |
| V4 | Liquibase CLI run in CI (migrations M2) | CI first push | `db-migrate.yml` green | open — first push |
| V5 | Auto Backup off, private storage, loopback, encryption checked on the APK; first real-data quality profile (governance G2, G5, G6) | Verification · build step 8 | APK check + profile report | open by phase |
| V6 | v1.1 inputs DBC-H1..H4 (re-buy, expiry approval, auto-fetch, multi-broker) | Developer · v1.1 release plan | waiver: out of MVP, reviewed at the v1.1 plan (`coverage/README.md`, 67 / 71 = 94.4 %) | waived for MVP (Developer) |
| V8 | Rights requests on the device: erasure (Remove leaves no trace, uninstall, Drive backup delete) run on the phone; export is N/A in MVP (owner ruling ST-D1) | Developer · build step 8 | erasure run log in `evidence-pack.md` | open by phase |
| V7 | GO / NO-GO sign-off and 72-hour hypercare + day-14 audit | Developer + backend lane · build step 8 | `go-live-plan.md` table | open by phase |
