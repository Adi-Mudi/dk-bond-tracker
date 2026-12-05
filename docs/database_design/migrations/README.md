# Migrations (step 7)

Process lives HERE — not in physical_design.json (F-PDM-05).

## Migration policy (moved from physical_design 2026-12-05, F-PDM-05)
{
  "home": "docs/database_design/migrations/",
  "naming": "NNNN_name.sql sequential",
  "rules": [
    "ordered",
    "idempotent (IF NOT EXISTS)",
    "one transaction per file",
    "bump user_version only after success",
    "backup before destructive; expand-contract for breaking"
  ],
  "initial_version": 1,
  "files": [
    "0001_init.sql"
  ],
  "existing_install_data_safety": {
    "rule": "Upgrade MUST preserve rows for already-installed users. New structure is additive (expand-contract). Never DROP user tables/data on upgrade.",
    "order": [
      "1. Backup existing bonds.db before any breaking change",
      "2. Expand: ADD columns/indexes via versioned migration (IF NOT EXISTS / ALTER ADD)",
      "3. Backfill defaults for new columns",
      "4. Contract only after dual-read safe and developer-approved \u2014 never in same step as expand",
      "5. Bump PRAGMA user_version only after success",
      "6. Fail loud on unknown user_version (no silent drift)"
    ],
    "old_code": "legacy/src is reference only for data paths; target structure = new schema + versioned migrations, not a rewrite that wipes DB",
    "current_state": "0001_init = fresh empty DB; runtime db.py _ensure ALTER ADD for existing installs; Liquibase empty-DB test PASS; production upgrade wave after backend design",
    "owner": "Developer decision 2026-12-05",
    "date": "2026-12-05"
  }
}

## EXPLAIN QUERY PLAN evidence (F-PDM-06, 2026-12-05)
{
  "payments_by_bond": [
    "SEARCH payment_ledger USING INDEX sqlite_autoindex_payment_ledger_1 (bond_id=?)"
  ],
  "ledger_paid_month": [
    "SEARCH payment_ledger USING INDEX idx_ledger_paid_month (paid=? AND month>? AND month<?)"
  ],
  "alerts_watermark": [
    "SCAN notifications",
    "USE TEMP B-TREE FOR ORDER BY"
  ],
  "alerts_severity": [
    "SEARCH notifications USING INDEX idx_alerts_sev_created (severity=?)"
  ],
  "goals_status": [
    "SEARCH financial_goals USING INDEX idx_goals_status (status=?)"
  ],
  "bonds_watch": [
    "SEARCH bonds USING INDEX idx_bonds_watch_status (watch_state=?)"
  ]
}

## Index note
- idx_ledger_bond REMOVED (redundant with UNIQUE(bond_id, month))
