"""Unit tests for the deterministic rubric + demo pipeline.

Run with either:
  python3 -m unittest discover -s tests
  pytest tests/
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.pipeline import analyze_token
from app.scorer import Features, score_token
from app.solana_rpc import is_valid_mint


def good() -> Features:
    return Features(
        liquidity_usd=400_000, fdv_usd=2_000_000, top1_pct=6.0, top10_pct=28.0,
        dev_pct=1.0, mint_authority_active=False, freeze_authority_active=False,
        rpc_match=True, gt_score=85.0, volume24h_usd=800_000,
        pool_age_hours=24 * 14, volatility_pct=12.0)


def rug() -> Features:
    return Features(
        liquidity_usd=2_000, fdv_usd=5_000_000, top1_pct=55.0, top10_pct=85.0,
        dev_pct=30.0, mint_authority_active=True, freeze_authority_active=True,
        rpc_match=False, gt_score=15.0, volume24h_usd=3_000,
        pool_age_hours=2.0, volatility_pct=90.0)


class TestScorer(unittest.TestCase):
    def test_good_token_passes(self):
        r = score_token(good())
        self.assertGreaterEqual(r.score, 70)
        self.assertEqual(r.verdict, "PASS")
        self.assertEqual(r.hard_flags, [])

    def test_rug_token_avoids_with_flags(self):
        r = score_token(rug())
        self.assertLess(r.score, 45)
        self.assertEqual(r.verdict, "AVOID")
        self.assertIn("liquidity_below_5k_usd", r.hard_flags)
        self.assertIn("top1_holder_above_40pct", r.hard_flags)
        self.assertIn("freeze_authority_with_concentrated_holders", r.hard_flags)
        self.assertIn("coingecko_rpc_mismatch", r.hard_flags)

    def test_components_sum_to_score(self):
        r = score_token(good())
        self.assertAlmostEqual(sum(r.components.values()), r.score, delta=0.6)

    def test_score_bounds(self):
        self.assertGreaterEqual(score_token(rug()).score, 0)
        self.assertLessEqual(score_token(good()).score, 100)


class TestMintValidation(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(is_valid_mint("11111111111111111111111111111111"))
        self.assertTrue(is_valid_mint("So11111111111111111111111111111111111111112"))

    def test_invalid(self):
        self.assertFalse(is_valid_mint(""))
        self.assertFalse(is_valid_mint("not base58!!"))
        self.assertFalse(is_valid_mint("abc"))


class TestDemoPipeline(unittest.TestCase):
    def test_analyze_demo_fixture(self):
        os.environ["DEMO_MODE"] = "1"
        try:
            result = analyze_token("11111111111111111111111111111111")
        finally:
            os.environ.pop("DEMO_MODE", None)
        self.assertTrue(result["demo_mode"])
        self.assertIn(result["verdict"], ("PASS", "WATCH", "AVOID"))
        self.assertTrue(result["citations"])
        self.assertIn("fixture", result["memo"])
        self.assertIn("CoinGecko", result["attribution"])


if __name__ == "__main__":
    unittest.main()
