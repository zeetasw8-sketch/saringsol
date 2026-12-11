"""SaringSol FastAPI service.

Run:  uvicorn app.main:app --reload
Demo: DEMO_MODE=1 uvicorn app.main:app   (fixtures, no API key needed)
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from .coingecko import CoinGeckoClient, CoinGeckoError
from .pipeline import analyze_token
from .solana_rpc import is_valid_mint
from .store import Store

app = FastAPI(title="SaringSol", description="Solana long-tail token due-diligence agent")
client = CoinGeckoClient()
store = Store()
WEB_DIR = Path(__file__).resolve().parent.parent / "web"


class AnalyzeRequest(BaseModel):
    mint: str


class WatchRequest(BaseModel):
    mint: str
    owner: str = ""


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (WEB_DIR / "index.html").read_text()


@app.post("/analyze")
def analyze(req: AnalyzeRequest) -> dict:
    try:
        result = analyze_token(req.mint.strip(), client=client)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except CoinGeckoError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    store.log_decision(result["mint"], result["score"], result["verdict"],
                       result["hard_flags"])
    return result


@app.get("/scan")
def scan() -> dict:
    """Agent scans new Solana pools itself (megafilter on Analyst plans)."""
    try:
        payload = client.megafilter()
    except CoinGeckoError:
        payload = client.new_pools()
    pools = []
    for row in payload.get("data") or []:
        attrs = row.get("attributes") or {}
        pools.append({
            "name": attrs.get("name"),
            "reserve_in_usd": attrs.get("reserve_in_usd"),
            "volume_h24_usd": (attrs.get("volume_usd") or {}).get("h24"),
            "pool_created_at": attrs.get("pool_created_at"),
        })
    return {"demo_mode": client.demo_mode, "pools": pools,
            "attribution": "Data by CoinGecko API (https://www.coingecko.com/en/api)"}


@app.post("/watchlist")
def add_watch(req: WatchRequest) -> dict:
    mint = req.mint.strip()
    if not is_valid_mint(mint):
        raise HTTPException(status_code=422, detail="not a valid Solana mint address")
    store.add_watch(mint, owner=req.owner)
    return {"watchlist": store.list_watch(owner=req.owner)}


@app.get("/watchlist")
def list_watch(owner: str = "") -> dict:
    return {"watchlist": store.list_watch(owner=owner)}


@app.get("/log")
def decision_log(limit: int = 50) -> dict:
    return {"decisions": store.list_log(limit=limit)}
