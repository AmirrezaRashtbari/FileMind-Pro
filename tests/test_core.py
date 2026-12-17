import csv
import tempfile
import unittest
from pathlib import Path

from filemind.core import (
    categorize, scan_directory, find_duplicates, build_plan,
    execute_plan, undo_moves, category_summary, export_csv
)

class FileMindTests(unittest.TestCase):
    def test_categories_case_insensitive(self):
        self.assertEqual(categorize(Path("PHOTO.JPG")), "Images")
        self.assertEqual(categorize(Path("report.PDF")), "Documents")
        self.assertEqual(categorize(Path("mystery.xyz")), "Other")

    def test_scan_and_exact_duplicates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "one.txt").write_text("identical")
            (root / "two.txt").write_text("identical")
            (root / "three.txt").write_text("different")
            records = scan_directory(root)
            self.assertEqual(len(records), 3)
            self.assertEqual(len(find_duplicates(records)), 1)

    def test_plan_execute_and_undo(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            incoming, output = root / "incoming", root / "output"
            incoming.mkdir()
            (incoming / "image.png").write_bytes(b"image-data")
            records = scan_directory(incoming)
            plan = build_plan(records, output)
            self.assertEqual(len(plan), 1)
            completed = execute_plan(plan)
            self.assertTrue((output / "Images" / "image.png").exists())
            self.assertEqual(undo_moves(completed), [])
            self.assertTrue((incoming / "image.png").exists())

    def test_category_summary_and_csv_export(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "memo.pdf").write_text("hello")
            records = scan_directory(root)
            summary = category_summary(records)
            self.assertEqual(summary["Documents"]["count"], 1)
            output = root / "report.csv"
            export_csv(records, output)
            with output.open(encoding="utf-8-sig") as handle:
                rows = list(csv.reader(handle))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0][0], "name")

    def test_invalid_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                scan_directory(Path(temp) / "missing")

if __name__ == "__main__":
    unittest.main()
