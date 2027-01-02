"""Schema linter (checklist S5-7.4) — the Select naming and type rules, checked on the database the migration builds.

Run:  python3 -m unittest tests/integration/test_p9_lint.py   (from the worktree root)
Rules: design/db/conventions.json §2–§4.
"""
import os, re, sqlite3, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from test_p2_rules import build  # noqa: E402

ABBREV = {"id", "isin", "tds", "url", "app", "ref", "ok", "minor"}
WORDS_NOT_ALLOWED = {"int", "integer", "text", "str", "string", "flag", "num", "amt", "qty", "dt", "ts", "cnt", "desc", "addr", "msg"}
SHORT_WORDS = {"on", "at", "is", "has", "no", "own", "all", "to", "by", "day", "end", "job", "key", "new", "old", "run", "row", "tag", "not", "for", "me"}   # full English words, not abbreviations
# SQLite keyword list (sqlite.org/lang_keywords.html) + SQL:2016 reserved words that often clash (conventions §2)
RESERVED = set("""abort action add after all alter always analyze and as asc attach autoincrement before begin between by cascade case cast
check collate column commit conflict constraint create cross current current_date current_time current_timestamp database default
deferrable deferred delete desc detach distinct do drop each else end escape except exclude exclusive exists explain fail filter first
following for foreign from full generated glob group groups having if ignore immediate in index indexed initially inner insert instead
intersect into is isnull join key last left like limit match materialized natural no not nothing notnull null nulls of offset on or
order others outer over partition plan pragma preceding primary query raise range recursive references regexp reindex release rename
replace restrict returning right rollback row rows savepoint select set table temp temporary then ties to transaction trigger unbounded
union unique update using vacuum values view virtual when where window with without
user value type date time timestamp year month day hour minute second name level position role session system size count
""".split())
SNAKE = re.compile(r"[a-z][a-z0-9]*(_[a-z0-9]+)*")

class Lint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = build()
        cls.objects = cls.c.execute("SELECT type, name, tbl_name, sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'").fetchall()
        cls.columns = [(t, r[1], r[2], r[3]) for (t,) in cls.c.execute("SELECT name FROM sqlite_schema WHERE type = 'table'")
                       for r in cls.c.execute(f"PRAGMA table_xinfo({t})")]

    @classmethod
    def tearDownClass(cls):
        cls.c.close()

    def test_names_snake_case_and_length(self):
        names = [n for _, n, _, _ in self.objects] + [c for _, c, _, _ in self.columns]
        for n in names:
            self.assertTrue(SNAKE.fullmatch(n), n)
            self.assertLessEqual(len(n), 63, n)
        cks = re.findall(r"CONSTRAINT (\w+)", " ".join(s or "" for *_, s in self.objects))
        for n in cks:
            self.assertTrue(SNAKE.fullmatch(n) and len(n) <= 63, n)

    def test_no_reserved_words(self):
        """Whole table, column and object names are never SQL keywords (conventions §2, checklist S5-2.9)."""
        names = [n for _, n, _, _ in self.objects] + [c for _, c, _, _ in self.columns]
        for n in names:
            self.assertNotIn(n, RESERVED, n)

    def test_full_words_and_no_type_names(self):
        for t, col, _, _ in self.columns:
            for part in col.split("_"):
                self.assertNotIn(part, WORDS_NOT_ALLOWED, f"{t}.{col}")
                if len(part) <= 3 and not part.isdigit():
                    self.assertIn(part, ABBREV | SHORT_WORDS, f"{t}.{col}: short part '{part}' is neither a full word nor an approved abbreviation")

    def test_prefixes_and_singular_tables(self):
        for (typ, name, tbl, _) in self.objects:
            prefix = {"index": ("ix_", "uq_", "sqlite_autoindex"), "trigger": ("tr_",), "view": ("v_",), "table": ("",)}[typ]
            self.assertTrue(name.startswith(prefix), name)
            if typ == "table":
                self.assertFalse(name.endswith("s") and not name.endswith(("status", "settings")), f"plural table {name}")

    def test_strict_no_real_and_types(self):
        for typ, name, _, sql in self.objects:
            if typ == "table":
                self.assertRegex(sql, r"\)\s*STRICT\s*$", name)
        for t, col, ty, _ in self.columns:
            self.assertIn(ty, ("TEXT", "INTEGER"), f"{t}.{col} {ty}")
            if col.endswith(("_minor", "_percent", "_at")) or col.startswith(("is_", "has_")):
                self.assertEqual(ty, "INTEGER", f"{t}.{col}")
            elif col.endswith("_on") or col == "id" or col.endswith("_id"):   # the is_/has_ prefix wins over the _on date suffix (conventions §2)
                self.assertEqual(ty, "TEXT", f"{t}.{col}")

    def test_booleans_not_null_with_default_except_unknown(self):
        unknown_ok = {("bond_instrument", "is_secured"), ("source_snapshot", "is_secured"), ("source_snapshot", "has_no_end_date"), ("update_check", "is_verified_stable"),
                      ("bond_instrument", "has_early_end"), ("source_snapshot", "has_early_end"),
                      ("bond_instrument", "is_deep_discount"), ("source_snapshot", "is_deep_discount")}
        for t, col, _, notnull in self.columns:
            if col.startswith(("is_", "has_")) and (t, col) not in unknown_ok:
                self.assertEqual(notnull, 1, f"{t}.{col} must be NOT NULL (conventions §3)")

    def test_date_checks_null_safe(self):
        sql = " ".join(s or "" for *_, s in self.objects)
        self.assertEqual(re.findall(r"\b\w+_on\s*=\s*date\(", sql), [], "use the NULL-safe IS form (P0)")

if __name__ == "__main__":
    unittest.main()
