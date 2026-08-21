import csv
import tempfile
import unittest
from pathlib import Path

from purchase_transformer.config import DEFAULT_CONFIG, merge_configs
from purchase_transformer.processor import process_csv_file


class ProcessorTests(unittest.TestCase):
    def test_neutral_default_group_can_be_processed_as_dry_run(self):
        header = [
            "Header", "group-001", "", "header-ref", "", "supplier", "term",
            "attention", "location", "", "requester",
        ]
        line = [
            "Line", "1", "item description", "12.50", "2", "EA", "category", "",
            "aux", "general", "segment-2", "segment-3", "42", "product", "2026-01-01",
            "coa", "account name", "manufacturer", "part-number", "source-part",
        ]
        header.extend([""] * (len(line) - len(header)))

        config = merge_configs(DEFAULT_CONFIG, {"lookup_tables": {}})
        with tempfile.TemporaryDirectory() as temp_dir:
            source_path = Path(temp_dir) / "neutral-input.csv"
            with source_path.open("w", newline="", encoding="utf-8") as handle:
                csv.writer(handle).writerows([header, line])

            output_file, stats = process_csv_file(str(source_path), config, dry_run=True)

        self.assertIsNone(output_file)
        self.assertEqual(stats.total_groups, 1)
        self.assertEqual(stats.default_billing_groups, 1)
        self.assertEqual(stats.default_billing_lines, 1)
        self.assertEqual(stats.total_output_records, 3)
        self.assertFalse(stats.errors)


if __name__ == "__main__":
    unittest.main()
