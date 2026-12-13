"""Diagram layout rules (checklist S5-3.8, conventions §6): 0 overlapping tables and no relationship line crossing a table,
on all three generated ERD pictures. Paths come from design/db/tools/gen_docs.py (the same code that draws the SVG)."""
import os, sys, unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "design", "db", "tools"))
import gen_docs as G  # noqa: E402


class Layout(unittest.TestCase):
    def test_no_overlapping_tables(self):
        for level in ("conceptual", "logical", "physical"):
            _, boxes = G.routes(level)
            for i, a in enumerate(boxes):
                for b in boxes[i + 1:]:
                    apart = a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0] or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1]
                    self.assertTrue(apart, (level, a, b))

    def test_no_line_crosses_a_table(self):
        for level in ("conceptual", "logical", "physical"):
            paths, boxes = G.routes(level)
            for rid, pts in paths.items():
                for k, (p, q) in enumerate(zip(pts, pts[1:])):
                    for r in boxes:
                        own = (k == 0 and G.hits(pts[0], pts[0], r, 0)) or (k == len(pts) - 2 and G.hits(pts[-1], pts[-1], r, 0))
                        if not own:
                            self.assertFalse(G.hits(p, q, r, 0), (level, rid, k, r))


if __name__ == "__main__":
    unittest.main()
