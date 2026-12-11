"""CoinGecko Pro API client (onchain / GeckoTerminal data).

The API key is read from the COINGECKO_API_KEY environment variable and
is only ever sent as the x-cg-pro-api-key header from the server side.
It is never exposed to the frontend or committed to the repo.

DEMO_MODE=1 serves sanitized recorded fixtures from fixtures/ instead of
calling the API, so judges without a key can still run the agent.
Fixture responses are always labelled with "_fixture": true.
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from pathlib import Path

BASE_URL = "https://pro-api.coingecko.com/api/v3"
FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"

# Endpoint path pattern -> fixture file (DEMO_MODE only).
_FIXTURE_MAP = [
    ("/info", "token_info.json"),
    ("/top_holders", "top_holders.json"),
    ("new_pools", "new_pools.json"),
    ("trending_pools", "new_pools.json"),
    ("megafilter", "new_pools.json"),
    ("/tokens/", "token.json"),
]


class CoinGeckoError(RuntimeError):
    pass


class CoinGeckoClient:
    def __init__(self, api_key: str | None = None, demo_mode: bool | None = None,
                 cache_ttl: float = 120.0):
        self.api_key = api_key if api_key is not None else os.environ.get("COINGECKO_API_KEY", "")
        self.demo_mode = (os.environ.get("DEMO_MODE") == "1") if demo_mode is None else demo_mode
        self.cache_ttl = cache_ttl
        self._cache: dict[str, tuple[float, dict]] = {}

    def _fixture_for(self, path: str) -> dict:
        for needle, filename in _FIXTURE_MAP:
            if needle in path:
                data = json.loads((FIXTURES_DIR / filename).read_text())
                data["_fixture"] = True
                data["_fixture_file"] = filename
                return data
        raise CoinGeckoError(f"no fixture for endpoint {path!r} in DEMO_MODE")

    def get(self, path: str) -> dict:
        """GET a path under BASE_URL, e.g. /onchain/networks/solana/new_pools."""
        now = time.time()
        hit = self._cache.get(path)
        if hit and now - hit[0] < self.cache_ttl:
            return hit[1]
        if self.demo_mode:
            data = self._fixture_for(path)
        else:
            if not self.api_key:
                raise CoinGeckoError(
                    "COINGECKO_API_KEY is not set; set it in .env or run with DEMO_MODE=1")
            req = urllib.request.Request(
                BASE_URL + path,
                headers={"x-cg-pro-api-key": self.api_key, "accept": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.loads(resp.read().decode())
            except Exception as exc:  # HTTPError, URLError, JSON errors
                raise CoinGeckoError(f"CoinGecko request failed for {path}: {exc}") from exc
        self._cache[path] = (now, data)
        return data

    # --- Endpoint helpers (Solana only) ---------------------------------
    def token_info(self, mint: str) -> dict:
        return self.get(f"/onchain/networks/solana/tokens/{mint}/info")

    def token(self, mint: str) -> dict:
        return self.get(f"/onchain/networks/solana/tokens/{mint}?include=top_pools")

    def top_holders(self, mint: str) -> dict:
        return self.get(f"/onchain/networks/solana/tokens/{mint}/top_holders")

    def new_pools(self) -> dict:
        return self.get("/onchain/networks/solana/new_pools")

    def megafilter(self) -> dict:
        # Analyst+ endpoint. no_honeypot is not supported on Solana;
        # good_gt_score + authority/holder checks are used instead.
        return self.get("/onchain/pools/megafilter?networks=solana&checks=good_gt_score")

    def token_prices(self, mints: list[str]) -> dict:
        joined = ",".join(mints)
        return self.get(f"/onchain/simple/networks/solana/token_price/{joined}")

    def wallet_balances(self, address: str) -> dict:
        return self.get(f"/onchain/wallets/{address}/balances?networks=solana")
