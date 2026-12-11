"""Watcher: periodic watchlist re-check + Telegram alerts.

Scheduling uses APScheduler when installed; check_once() itself is
plain stdlib so it can be driven by cron or tests. Telegram alerts use
long-polling-compatible sendMessage calls (no webhook needed).
"""
from __future__ import annotations

import json
import os
import urllib.request

from .pipeline import analyze_token
from .store import Store


def send_telegram(text: str, token: str | None = None, chat_id: str | None = None) -> bool:
    token = token or os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        return False
    payload = json.dumps({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage", data=payload,
        headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status == 200


def check_once(store: Store, client=None, alert=send_telegram) -> list[dict]:
    """Re-analyze every watchlist mint; alert when a hard flag appears."""
    results = []
    for row in store.list_watch():
        result = analyze_token(row["mint"], client=client)
        store.log_decision(row["mint"], result["score"], result["verdict"],
                           result["hard_flags"])
        if result["hard_flags"]:
            alert(f"SaringSol alert {result['symbol']} ({row['mint']}): "
                  f"skor {result['score']} {result['verdict']}, "
                  f"flags: {', '.join(result['hard_flags'])}")
        results.append(result)
    return results


def start_scheduler(store: Store, interval_minutes: int = 15):
    """Start the APScheduler background job. Returns the scheduler."""
    from apscheduler.schedulers.background import BackgroundScheduler

    scheduler = BackgroundScheduler()
    scheduler.add_job(lambda: check_once(store), "interval",
                      minutes=max(5, interval_minutes))
    scheduler.start()
    return scheduler
