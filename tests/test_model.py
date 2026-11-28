"""Smoke tests for the exported model data.

These check that the CSV extracts are internally consistent with the formulas in
METHODOLOGY.md, so an edit to one file that breaks the model is caught.
Standard library only: run with `python -m unittest discover -v`.
"""
import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rows(name):
    with open(ROOT / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


PERSONAS = ["competitive_gamer", "enthusiast_oc", "creator_ai", "premium_diy"]


class ProductData(unittest.TestCase):
    def test_three_products_on_the_same_platform_and_capture_date(self):
        products = rows("data/product-data.csv")
        self.assertEqual(len(products), 3)
        self.assertEqual({p["chipset"] for p in products}, {"X870E"})
        self.assertEqual({p["socket"] for p in products}, {"AM5"})
        self.assertEqual(len({p["captured_date"] for p in products}), 1)

    def test_every_product_has_a_source_row(self):
        sourced = " ".join(s["product_or_topic"] for s in rows("sources/sources.csv"))
        for p in rows("data/product-data.csv"):
            self.assertIn(p["product"].split(" X870E")[0].split()[-1], sourced, p["product"])

    def test_sources_carry_url_and_capture_date(self):
        for s in rows("sources/sources.csv"):
            self.assertTrue(s["url"].startswith("https://"), s)
            self.assertRegex(s["captured_date"], r"^\d{4}-\d{2}-\d{2}$")


class Scores(unittest.TestCase):
    def test_persona_scores_are_on_a_0_to_100_scale(self):
        for r in rows("data/persona-scores.csv"):
            for k in PERSONAS:
                self.assertTrue(0 <= float(r[k]) <= 100, (r["product"], k))

    def test_price_score_follows_the_methodology_formula(self):
        # price score = lowest observed price / scenario price x 100
        lowest = min(float(p["current_observed_price_usd"]) for p in rows("data/product-data.csv"))
        for r in rows("data/price-sensitivity.csv"):
            expected = lowest / float(r["rog_scenario_price_usd"]) * 100
            self.assertAlmostEqual(float(r["rog_price_score"]), expected, places=3)

    def test_rog_average_is_the_mean_of_its_persona_scores(self):
        for r in rows("data/price-sensitivity.csv"):
            mean = sum(float(r[k]) for k in PERSONAS) / len(PERSONAS)
            self.assertAlmostEqual(float(r["rog_average_persona_score"]), mean, places=3)

    def test_current_price_scenario_matches_the_persona_table(self):
        rog = next(r for r in rows("data/persona-scores.csv") if "Crosshair" in r["product"])
        rog_price = next(float(p["current_observed_price_usd"]) for p in rows("data/product-data.csv")
                         if "Crosshair" in p["product"])
        scenario = next(r for r in rows("data/price-sensitivity.csv")
                        if float(r["rog_scenario_price_usd"]) == rog_price)
        for k in PERSONAS:
            self.assertAlmostEqual(float(scenario[k]), float(rog[k]), places=3)


class ClaimRegister(unittest.TestCase):
    def test_every_claim_has_evidence(self):
        claims = rows("data/claim-register.csv")
        self.assertEqual(len(claims), 8)
        for c in claims:
            self.assertTrue(c["evidence"].strip(), c["claim_id"])
            self.assertTrue(c["status"].strip(), c["claim_id"])


if __name__ == "__main__":
    unittest.main()
