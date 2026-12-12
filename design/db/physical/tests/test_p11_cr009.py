"""CR-009 columns (2026-12-13): per-source fetch limits, fetch error detail, snapshot fingerprint, rating direction,
retry counters and the backup check. Each rule is proven both ways: a good value is accepted, a bad one refused.
Built by the real migration (test_p2_rules.build), so the rules tested are the ones the phone gets.

Run:  python3 -m unittest design/db/physical/tests/test_p11_cr009.py   (from the worktree root)
"""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import Base, uid  # noqa: E402

FP = "a" * 64  # a well-formed SHA-256 hex digest


class SeedDefaults(Base):
    def test_seeded_sources_get_fetch_limit_defaults(self):
        rows = self.c.execute("SELECT cache_hours, minute_request_limit, last_error_code, next_retry_at FROM data_source").fetchall()
        self.assertEqual(len(rows), 11)
        self.assertEqual(set(rows), {(168, 30, None, None)})


class DataSourceLimits(Base):
    def setUp(self):
        super().setUp()
        self.src = self.c.execute("SELECT id FROM data_source WHERE source_code = 'nsdl'").fetchone()[0]

    def upd(self, sql, *a):
        self.c.execute(f"UPDATE data_source SET {sql} WHERE id = ?", (*a, self.src))

    def test_good_values(self):
        self.upd("cache_hours = 720, minute_request_limit = 1, last_error_code = 'timeout', next_retry_at = 5")
        self.upd("cache_hours = 1, minute_request_limit = 600, last_error_code = NULL, next_retry_at = NULL")

    def test_bad_values_refused(self):
        self.refused(self.upd, "cache_hours = 0")
        self.refused(self.upd, "cache_hours = 721")
        self.refused(self.upd, "minute_request_limit = 0")
        self.refused(self.upd, "minute_request_limit = 601")
        self.refused(self.upd, "last_error_code = 'ok'")          # only failure outcomes are recorded
        self.refused(self.upd, "next_retry_at = 0")
        self.refused(self.upd, "cache_hours = NULL")


class FetchRunError(Base):
    def run_(self, tag, outcome, **kw):
        cols = {"id": uid(tag), "started_at": len(tag) + 10 + sum(map(ord, tag)), "trigger_code": "refreshIcon", "run_outcome": outcome}
        cols.update(kw)
        self.c.execute(f"INSERT INTO fetch_run({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", tuple(cols.values()))

    def test_error_only_on_runs_that_did_not_succeed(self):
        self.run_("F1", "failed", error_code="fetchFailed", error_detail="NSDL did not answer")
        self.run_("F2", "partial", error_code="rateLimited")
        self.run_("F3", "succeeded")
        self.refused(lambda: self.run_("F4", "succeeded", error_code="fetchFailed"))
        self.refused(lambda: self.run_("F5", "running", error_code="internalError"))

    def test_error_code_is_a_contract_code(self):
        self.refused(lambda: self.run_("F6", "failed", error_code="boom"))

    def test_detail_length(self):
        self.run_("F7", "failed", error_code="fetchFailed", error_detail="x" * 500)
        self.refused(lambda: self.run_("F8", "failed", error_code="fetchFailed", error_detail="x" * 501))


class SnapshotFingerprint(Base):
    def snap(self, run_tag, fp):
        src = self.c.execute("SELECT id FROM data_source WHERE source_code = 'nsdl'").fetchone()[0]
        self.c.execute("INSERT OR IGNORE INTO fetch_run(id, started_at, trigger_code) VALUES (?, ?, 'isinEntry')", (uid(run_tag), sum(map(ord, run_tag))))
        self.c.execute("INSERT INTO source_snapshot(fetch_run_id, bond_instrument_id, data_source_id, fetch_outcome, fetched_at, content_fingerprint) "
                       "VALUES (?, ?, ?, 'ok', 1, ?)", (uid(run_tag), uid("B1"), src, fp))

    def test_fingerprint_is_sha256_hex(self):
        self.snap("R1", FP)
        self.snap("R2", None)
        self.refused(self.snap, "R3", "A" * 64)      # upper case
        self.refused(self.snap, "R4", "a" * 63)      # short
        self.refused(self.snap, "R5", "g" * 64)      # not hex


class RatingDirection(Base):
    def change(self, tag, field, direction):
        src = self.c.execute("SELECT id FROM data_source WHERE source_code = 'crisil'").fetchone()[0]
        self.c.execute("INSERT INTO instrument_change(id, bond_instrument_id, data_source_id, changed_field, old_value, new_value, changed_at, rating_direction) "
                       "VALUES (?, ?, ?, ?, 'AA', 'A', ?, ?)", (uid(tag), uid("B1"), src, field, sum(map(ord, tag)), direction))

    def test_direction_only_on_rating_changes(self):
        self.change("X1", "credit_rating", "downgrade")
        self.change("X2", "credit_rating", None)
        self.change("X3", "coupon_percent", None)
        self.refused(self.change, "X4", "coupon_percent", "upgrade")
        self.refused(self.change, "X5", "credit_rating", "sideways")


class FeedbackAttempts(Base):
    def test_send_attempts(self):
        x = self.c.execute
        x("INSERT INTO feedback_outbox(id, idempotency_key, message_body, route, submitted_at) VALUES (?, ?, 'hello', 'email', 1)",
          (uid("FB1"), "0" * 8 + "-0000-4000-8000-" + "0" * 12))
        self.assertEqual(x("SELECT send_attempts FROM feedback_outbox").fetchone()[0], 0)
        x("UPDATE feedback_outbox SET send_attempts = 3")
        self.refused(x, "UPDATE feedback_outbox SET send_attempts = -1")


class BackupCheck(Base):
    def test_backup_fields_need_a_backup(self):
        x = self.c.execute
        self.refused(x, "UPDATE app_settings SET last_backup_schema_version = 1")          # no backup yet
        self.refused(x, "UPDATE app_settings SET last_backup_hash_algorithm = 'SHA-256'")  # no backup yet
        x("UPDATE app_settings SET last_backup_at = 5, last_backup_schema_version = 1, last_backup_hash_algorithm = 'SHA-256'")
        self.refused(x, "UPDATE app_settings SET last_backup_hash_algorithm = 'MD5'")
        self.refused(x, "UPDATE app_settings SET last_backup_schema_version = 0")


class JobRetry(Base):
    def job(self, tag, day, **kw):
        cols = {"id": uid(tag), "job_type": "rawDataClear", "run_on": day, "started_at": 1}
        cols.update(kw)
        self.c.execute(f"INSERT INTO job_run({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", tuple(cols.values()))

    def test_defaults_and_ranges(self):
        self.job("J1", "2026-12-01")
        self.assertEqual(self.c.execute("SELECT attempt_number, missed_dates_processed FROM job_run").fetchone(), (1, 0))
        self.job("J2", "2026-12-02", attempt_number=2, missed_dates_processed=3)
        self.refused(lambda: self.job("J3", "2026-12-03", attempt_number=0))
        self.refused(lambda: self.job("J4", "2026-12-04", missed_dates_processed=-1))


if __name__ == "__main__":
    unittest.main()
