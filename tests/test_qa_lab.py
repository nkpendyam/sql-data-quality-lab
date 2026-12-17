"""Independent checks of the fixture, the SQL report, and the CLI failure signal."""
import csv
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from qa_lab import DEFAULT_INPUT, load_fixture, reconcile


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.source = load_fixture(self.db)

    def test_every_source_row_has_exactly_one_disposition(self):
        rows = self.db.execute(
            "SELECT source_row FROM posted UNION ALL SELECT source_row FROM rejects ORDER BY source_row"
        ).fetchall()
        self.assertEqual([n for (n,) in rows], list(range(2, 12)))
        self.assertEqual(self.source, 10)

    def test_one_accepted_row_per_event_id_not_per_order_id(self):
        self.assertEqual(
            self.db.execute("SELECT COUNT(*), COUNT(DISTINCT event_id) FROM posted").fetchone(),
            (7, 7),
        )
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM posted WHERE order_id = 'O100'").fetchone(),
            (3,),
        )

    def test_rejects_have_expected_source_lines_and_reasons(self):
        self.assertEqual(self.db.execute("SELECT * FROM rejects ORDER BY source_row").fetchall(),
                         [(6, "E04", "duplicate_event"),
                          (8, "E06", "invalid_amount"),
                          (9, "E07", "invalid_type_or_sign")])

    def test_duplicate_is_not_counted_in_accepted_totals(self):
        self.assertEqual(self.db.execute(
            "SELECT source_row, amount_cents FROM posted WHERE event_id = 'E04'"
        ).fetchall(), [(5, 700)])

    def test_refunds_reduce_net_and_anonymous_sale_still_counts(self):
        self.assertEqual(reconcile(self.db, self.source), (10, 7, 3, 7200, -500, 6700, 4200, 2500))

    def test_expected_daily_subtotals(self):
        self.assertEqual(self.db.execute(
            "SELECT event_date, SUM(amount_cents) FROM posted GROUP BY event_date ORDER BY event_date"
        ).fetchall(), [("2026-01-01", 3900), ("2026-01-02", 2800)])

    def test_amount_is_stored_as_integer_cents(self):
        self.assertEqual(self.db.execute("SELECT DISTINCT typeof(amount_cents) FROM posted").fetchall(),
                         [("integer",)])

    def test_source_events_roll_up_to_expected_persisted_orders(self):
        sql = (DEFAULT_INPUT.parent.parent / "sql" / "order_reconciliation.sql").read_text(encoding="utf-8")
        actual = self.db.execute(sql).fetchall()
        self.assertEqual(actual, [("O100", 3, 500), ("O101", 1, 2500), ("O102", 1, 700),
                                  ("O103", 1, 1200), ("O105", 1, 1800)])
        self.assertEqual(sum(cents for _, _, cents in actual), 6700)

    def test_cli_reports_nonzero_exit_when_input_total_drifts_by_one_cent(self):
        # Intentionally regress a copy only; the checked-in source never changes.
        with tempfile.TemporaryDirectory() as temp:
            changed = Path(temp) / "drift.csv"
            with DEFAULT_INPUT.open(newline="", encoding="utf-8") as input_file:
                rows = list(csv.reader(input_file))
            rows[1][-1] = "1001"
            with changed.open("w", newline="", encoding="utf-8") as output_file:
                csv.writer(output_file).writerows(rows)
            script = DEFAULT_INPUT.parent.parent / "qa_lab.py"
            result = subprocess.run(
                [sys.executable, str(script), "--input", str(changed)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("net=6701", result.stdout)
            self.assertIn("FAIL:", result.stdout)


if __name__ == "__main__":
    unittest.main()
