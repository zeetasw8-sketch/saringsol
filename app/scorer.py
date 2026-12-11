"""Deterministic risk rubric (0-100). No LLM involved in the score.

Weights (see PLAN.md / README):
  liquidity 25, holder concentration 20, authority 20,
  GT Score 15, volume+age 10, price stability 10.
Verdict: >=70 PASS, 45-69 WATCH, <45 AVOID. Hard flags are separate.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class Features:
    liquidity_usd: float = 0.0
    fdv_usd: float = 0.0
    top1_pct: float = 100.0        # % supply held by largest holder
    top10_pct: float = 100.0       # % supply held by top 10 holders
    dev_pct: float = 0.0           # % supply held by creator/dev wallet
    mint_authority_active: bool = True
    freeze_authority_active: bool = True
    rpc_match: bool | None = None  # CoinGecko vs Solana RPC agreement
    gt_score: float = 0.0          # CoinGecko GT Score, 0-100
    volume24h_usd: float = 0.0
    pool_age_hours: float = 0.0
    volatility_pct: float = 100.0  # 24h price swing, %


@dataclass
class ScoreResult:
    score: float
    verdict: str
    components: dict = field(default_factory=dict)
    hard_flags: list = field(default_factory=list)


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _log_scale(value: float, lo: float, hi: float, points: float) -> float:
    """0 points at <=lo, full points at >=hi, log-interpolated between."""
    if value <= lo:
        return 0.0
    if value >= hi:
        return points
    return points * (math.log(value / lo) / math.log(hi / lo))


def score_token(f: Features) -> ScoreResult:
    comp = {}

    # Liquidity (25): absolute reserve + reserve/FDV ratio.
    comp["liquidity"] = _log_scale(f.liquidity_usd, 1_000, 500_000, 18.0)
    if f.fdv_usd > 0:
        ratio = f.liquidity_usd / f.fdv_usd
        comp["liquidity"] += 7.0 * _clamp(ratio / 0.20, 0.0, 1.0)

    # Holder concentration (20): top-10 share + dev share.
    comp["holders"] = 14.0 * _clamp((80.0 - f.top10_pct) / 60.0, 0.0, 1.0)
    comp["holders"] += 6.0 * _clamp((20.0 - f.dev_pct) / 20.0, 0.0, 1.0)

    # Authority (20): renounced mint/freeze + RPC cross-check agreement.
    comp["authority"] = 0.0
    if not f.mint_authority_active:
        comp["authority"] += 8.0
    if not f.freeze_authority_active:
        comp["authority"] += 8.0
    if f.rpc_match is True:
        comp["authority"] += 4.0
    elif f.rpc_match is None:
        comp["authority"] += 2.0  # unchecked: partial credit, flagged in memo

    # GT Score (15).
    comp["gt_score"] = 15.0 * _clamp(f.gt_score / 100.0, 0.0, 1.0)

    # Volume + pool age (10).
    comp["activity"] = _log_scale(f.volume24h_usd, 1_000, 1_000_000, 6.0)
    comp["activity"] += 4.0 * _clamp(f.pool_age_hours / (24 * 7), 0.0, 1.0)

    # Price stability (10): 0% swing = full, >=100% swing = zero.
    comp["stability"] = 10.0 * _clamp(1.0 - f.volatility_pct / 100.0, 0.0, 1.0)

    total = round(sum(comp.values()), 1)
    verdict = "PASS" if total >= 70 else "WATCH" if total >= 45 else "AVOID"

    flags = []
    if f.liquidity_usd < 5_000:
        flags.append("liquidity_below_5k_usd")
    if f.top1_pct > 40.0:
        flags.append("top1_holder_above_40pct")
    if f.freeze_authority_active and f.top10_pct > 50.0:
        flags.append("freeze_authority_with_concentrated_holders")
    if f.rpc_match is False:
        flags.append("coingecko_rpc_mismatch")

    return ScoreResult(score=total, verdict=verdict,
                       components={k: round(v, 1) for k, v in comp.items()},
                       hard_flags=flags)
