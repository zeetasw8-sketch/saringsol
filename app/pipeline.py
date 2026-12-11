"""Analyze pipeline: CoinGecko data + Solana RPC cross-check -> score + memo.

Every number in the memo carries a citation (endpoint + field + fetch
timestamp). In DEMO_MODE the citations say so explicitly.
"""
from __future__ import annotations

from datetime import datetime, timezone

from .coingecko import CoinGeckoClient
from .memo import build_memo
from .scorer import Features, score_token
from .solana_rpc import cross_check, fetch_mint_account, is_valid_mint


def _f(value, default=0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _attrs(payload: dict) -> dict:
    return (payload.get("data") or {}).get("attributes") or {}


def analyze_token(mint: str, client: CoinGeckoClient | None = None) -> dict:
    if not is_valid_mint(mint):
        raise ValueError(f"not a valid Solana mint address: {mint!r}")
    client = client or CoinGeckoClient()
    fetched_at = datetime.now(timezone.utc).isoformat()
    demo = client.demo_mode

    info_payload = client.token_info(mint)
    token_payload = client.token(mint)
    holders_payload = client.top_holders(mint)
    rpc_mint = fetch_mint_account(mint, demo_mode=demo)

    info = _attrs(info_payload)
    token = _attrs(token_payload)
    holders = _attrs(holders_payload)
    holder_rows = holders.get("holders") or []
    top1 = _f(holder_rows[0].get("percentage")) if holder_rows else 100.0
    distribution = (info.get("holders") or {}).get("distribution_percentage") or {}
    top10 = _f(holders.get("top_10_percentage"), _f(distribution.get("top_10"), 100.0))

    pools = token_payload.get("included") or []
    pool_age_hours = 0.0
    if pools:
        created = (pools[0].get("attributes") or {}).get("pool_created_at")
        if created:
            try:
                dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                pool_age_hours = max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 3600)
            except ValueError:
                pass

    features = Features(
        liquidity_usd=_f(token.get("total_reserve_in_usd")),
        fdv_usd=_f(token.get("fdv_usd")),
        top1_pct=top1,
        top10_pct=top10,
        dev_pct=_f(holders.get("creator_percentage")),
        mint_authority_active=rpc_mint.get("mint_authority") is not None,
        freeze_authority_active=rpc_mint.get("freeze_authority") is not None,
        rpc_match=cross_check(info, rpc_mint),
        gt_score=_f(info.get("gt_score")),
        volume24h_usd=_f((token.get("volume_usd") or {}).get("h24")),
        pool_age_hours=pool_age_hours,
        volatility_pct=abs(_f((token.get("price_change_percentage") or {}).get("h24"))),
    )
    result = score_token(features)

    src = "fixture (DEMO_MODE)" if demo else "live"
    citations = [
        {"field": "gt_score", "value": features.gt_score, "source": src,
         "endpoint": f"/onchain/networks/solana/tokens/{mint}/info", "fetched_at": fetched_at},
        {"field": "liquidity_usd", "value": features.liquidity_usd, "source": src,
         "endpoint": f"/onchain/networks/solana/tokens/{mint}?include=top_pools",
         "fetched_at": fetched_at},
        {"field": "top10_pct", "value": features.top10_pct, "source": src,
         "endpoint": f"/onchain/networks/solana/tokens/{mint}/top_holders",
         "fetched_at": fetched_at},
        {"field": "mint/freeze authority", "value": {
            "mint_authority": rpc_mint.get("mint_authority"),
            "freeze_authority": rpc_mint.get("freeze_authority")},
         "source": src, "endpoint": "Solana RPC getAccountInfo", "fetched_at": fetched_at},
    ]
    memo = build_memo(mint, info.get("symbol", "?"), result, features, citations)
    return {
        "mint": mint,
        "symbol": info.get("symbol"),
        "demo_mode": demo,
        "score": result.score,
        "verdict": result.verdict,
        "components": result.components,
        "hard_flags": result.hard_flags,
        "citations": citations,
        "memo": memo,
        "attribution": "Data by CoinGecko API (https://www.coingecko.com/en/api)",
    }
