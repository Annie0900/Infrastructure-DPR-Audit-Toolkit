import csv
from pathlib import Path
import tempfile
import unittest
from audit import reconcile, DPR_FIELDS, BILL_FIELDS

class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dpr = Path(self.tmp.name) / "dpr.csv"
        self.bill = Path(self.tmp.name) / "bill.csv"
        self.k = ("Demo", "100", "1", "laying", "m")

    def write(self, path, fields, rows):
        with path.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(fields)
            w.writerows(rows)

    def run_case(self, dpr, bill):
        self.write(self.dpr, DPR_FIELDS, dpr)
        self.write(self.bill, BILL_FIELDS, bill)
        return reconcile(self.dpr, self.bill)

    def entry(self, ident, q, day="2026-01-01", key=None):
        return (ident, day, *(key or self.k), q)

    def test_exact_decimal(self):
        r = self.run_case([self.entry("a", ".1"), self.entry("b", ".2")], [(*self.k, ".3")])
        self.assertFalse(r["review_required"])

    def test_over_claim(self):
        r = self.run_case([self.entry("a", "5")], [(*self.k, "7")])
        self.assertEqual(r["rows"][0]["status"], "OVER_CLAIM")
        self.assertTrue(r["review_required"])

    def test_under_claim(self):
        r = self.run_case([self.entry("a", "5")], [(*self.k, "4")])
        self.assertEqual(r["rows"][0]["status"], "UNDER_CLAIM")

    def test_missing_keys(self):
        other = ("Demo", "150", "2", "laying", "m")
        r = self.run_case([self.entry("a", "5")], [(*other, "0")])
        self.assertEqual({x["status"] for x in r["rows"]}, {"DPR_ONLY", "BILL_ONLY"})

    def test_duplicate_id_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate entry ID"):
            self.run_case([self.entry("a", "5"), self.entry("a", "9")], [])

    def test_possible_duplicate_flagged_not_removed(self):
        r = self.run_case([self.entry("a", "5"), self.entry("b", "5")], [(*self.k, "10")])
        self.assertEqual(r["rows"][0]["status"], "MATCH")
        self.assertTrue(r["review_required"])
        self.assertEqual(len(r["possible_duplicate_entries"]), 1)

    def test_separate_dates_not_duplicate(self):
        r = self.run_case([self.entry("a", "5"), self.entry("b", "5", "2026-01-02")], [(*self.k, "10")])
        self.assertFalse(r["review_required"])

    def test_separate_items_and_units(self):
        tee = ("Demo", "100", "1", "tee", "each")
        r = self.run_case([self.entry("a", "5"), self.entry("b", "1", key=tee)],
                          [(*self.k, "5"), (*tee, "1")])
        self.assertEqual(len(r["rows"]), 2)
        self.assertFalse(r["review_required"])

    def test_invalid_quantities(self):
        for q in ("-1", "NaN", "Infinity", "oops", ""):
            with self.subTest(q=q), self.assertRaises(ValueError):
                self.run_case([self.entry("a", q)], [])

    def test_invalid_date(self):
        with self.assertRaises(ValueError):
            self.run_case([self.entry("a", "5", "not-a-date")], [])

    def test_duplicate_bill_rows_aggregate(self):
        r = self.run_case([self.entry("a", "5")], [(*self.k, "2"), (*self.k, "3")])
        self.assertFalse(r["review_required"])

if __name__ == "__main__":
    unittest.main()
