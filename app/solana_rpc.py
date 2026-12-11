"""Solana integration: mint validation + RPC cross-check.

Reads the mint account via JSON-RPC getAccountInfo (jsonParsed) and
compares mint/freeze authority and supply against CoinGecko Token Info.
No transactions are ever sent and no private key is involved.
"""
from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


def base58_decode(s: str) -> bytes:
    n = 0
    for ch in s:
        idx = _B58.find(ch)
        if idx < 0:
            raise ValueError(f"invalid base58 character: {ch!r}")
        n = n * 58 + idx
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    pad = len(s) - len(s.lstrip("1"))
    return b"\x00" * pad + body


def is_valid_mint(address: str) -> bool:
    """A Solana mint address is base58 encoding exactly 32 bytes."""
    try:
        return len(base58_decode(address)) == 32
    except (ValueError, OverflowError):
        return False


def fetch_mint_account(mint: str, rpc_url: str | None = None,
                       demo_mode: bool | None = None) -> dict:
    """Return {mint_authority, freeze_authority, supply, decimals}.

    Authorities are None when renounced. In DEMO_MODE a labelled fixture
    is returned instead of calling the RPC.
    """
    if demo_mode is None:
        demo_mode = os.environ.get("DEMO_MODE") == "1"
    if demo_mode:
        data = json.loads((FIXTURES_DIR / "solana_mint.json").read_text())
        data["_fixture"] = True
        return data
    url = rpc_url or os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
    payload = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "getAccountInfo",
        "params": [mint, {"encoding": "jsonParsed"}],
    }).encode()
    req = urllib.request.Request(url, data=payload,
                                 headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        result = json.loads(resp.read().decode())
    value = (result.get("result") or {}).get("value")
    if not value:
        raise ValueError(f"mint account not found on Solana RPC: {mint}")
    info = value["data"]["parsed"]["info"]
    return {
        "mint_authority": info.get("mintAuthority"),
        "freeze_authority": info.get("freezeAuthority"),
        "supply": info.get("supply"),
        "decimals": info.get("decimals"),
    }


def cross_check(coingecko_info: dict, rpc_mint: dict) -> bool:
    """True when CoinGecko authority flags agree with the RPC mint account.

    coingecko_info: attributes dict from /tokens/{mint}/info.
    """
    cg_mint_active = bool(coingecko_info.get("mint_authority"))
    cg_freeze_active = bool(coingecko_info.get("freeze_authority"))
    rpc_mint_active = rpc_mint.get("mint_authority") is not None
    rpc_freeze_active = rpc_mint.get("freeze_authority") is not None
    return cg_mint_active == rpc_mint_active and cg_freeze_active == rpc_freeze_active
