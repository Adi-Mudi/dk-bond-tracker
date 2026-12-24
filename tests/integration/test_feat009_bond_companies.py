import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "config/scripts"))

import gen_bond_companies as gen


def row(code, kind="07", name="A  LIMITED"):
    return {"ISIN": f"INE{code}{kind}001", "NAME_OF_ISSUER": name}


class BondCompanies(unittest.TestCase):
    def test_FEAT009_TC84_the_list_keeps_bond_companies_only(self):
        rows = [row(f"{n:04d}") for n in range(gen.FEWEST_COMPANIES)]
        rows += [row("9ABC", "01", "SHARES ONLY"), row("0001", name="A LIMITED"), row("0001", name="OLD NAME")]
        lines = gen.build(rows, "2026-12-23").splitlines()
        self.assertEqual(lines[:2], ["listDate\t2026-12-23", "types\t01 07"])
        self.assertIn("0001\tA LIMITED", lines)
        self.assertNotIn("SHARES ONLY", "".join(lines))
        self.assertEqual(len(lines), 3 + gen.FEWEST_COMPANIES)

    def test_FEAT009_TC84_a_short_list_is_refused(self):
        with self.assertRaises(SystemExit):
            gen.build([row("0001")], "2026-12-23")

    def test_FEAT009_TC84_the_list_of_the_app_has_the_right_form(self):
        lines = gen.OUT.read_text(encoding="utf-8").splitlines()
        self.assertGreater(len(lines), gen.FEWEST_COMPANIES)
        for line in lines[3:]:
            self.assertRegex(line, r"^[0-9][A-Z0-9]{3}\t\S.*$")

    def test_FEAT009_TC93_the_bonds_that_have_not_matured(self):
        def bond(code, rate, day):
            return {"ISIN": f"INE002A{code}", "INTEREST_RATE": rate, "MATURITY_DATE": day}

        rows = [
            bond("08534", "9.050000", "17-Oct-2028"),
            bond("07001", "0.000000", ""),
            bond("08542", "", "31-Dec-9999"),
            bond("08567", "8.000000", "22-Dec-2026"),
            bond("01018", "", ""),
        ]
        self.assertEqual(
            gen.build_bonds(rows, "2026-12-23"), "002A\t07001,,;08534,9.05,20281017;08542,,\n"
        )


if __name__ == "__main__":
    unittest.main()
