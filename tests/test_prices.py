"""Check the published table against cases with known answers."""

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import analyze


class PriceTests(unittest.TestCase):
    def test_different_baskets_and_ties(self):
        offers = {
            ("a", "2020-02-01", "one"): {"Amazon": 90, "B": 100},
            ("a", "2020-02-01", "two"): {"Amazon": 120, "B": 100},
            ("a", "2020-02-01", "three"): {"Amazon": 100, "B": 100},
            ("a", "2020-01-01", "one"): {"Amazon": 150, "B": 100},
        }
        with patch.object(analyze, "load_all_obs", return_value=offers):
            with redirect_stdout(io.StringIO()) as output:
                analyze.main()
        report = output.getvalue()
        self.assertIn("vs lowest listed: +6.9%", report)  # 310 / 290
        self.assertIn("vs cheapest non-Amazon: +3.3%", report)  # 310 / 300
        self.assertIn("Strictly cheapest | 1 | 33.3%", report)
        self.assertIn("Strictly below | 10.0%", report)
        self.assertIn("Strictly above | 20.0%", report)

    def test_qualified_offers_and_retailer_aliases(self):
        self.assertEqual(
            analyze.distinct_stores({"Amazon (12 inch)": 260, "Amazon": 289}),
            {"Amazon": 289},
        )
        self.assertEqual(
            analyze.distinct_stores({"Home Depot": 10, "The Home Depot": 20}),
            {"Home Depot": 10},
        )

    def test_published_numbers(self):
        with redirect_stdout(io.StringIO()) as output:
            analyze.main()
        built = output.getvalue()
        root = Path(__file__).resolve().parents[1]
        self.assertEqual((root / "analysis_results.txt").read_text(), built)
        for value in [
            "$156,486.02",
            "$147,619.30",
            "$155,171.77",
            "$146,678.29",
            "$154,068.89",
        ]:
            self.assertIn(value, built)
        for value in ["+5.8%", "+0.7%", "12.8%", "23.6%", "43.0%", "58.4%"]:
            self.assertIn(value, built)
            self.assertIn(value, (root / "README.md").read_text())
