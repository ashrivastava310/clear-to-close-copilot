"""Warm up the running app before a demo (Phase 6).

Re-scores with the active model, then opens the screens a presenter shows so their caches are
filled: the briefing, the order list, Insights and the riskiest orders, including their
plain-English risk explanation (which can take a minute each on a CPU-only laptop).

Usage (from backend/, venv active, with the API running):
    python -m clear_to_close.cli.warm_demo
    python -m clear_to_close.cli.warm_demo --orders 8 --api http://127.0.0.1:8000
"""

from __future__ import annotations

import argparse
import logging
import time
from collections.abc import Callable
from urllib.parse import urlsplit

import httpx

from clear_to_close.infrastructure.config import Settings
from clear_to_close.infrastructure.logging import configure_logging

logger = logging.getLogger("clear_to_close.cli.warm_demo")

DEFAULT_API = "http://127.0.0.1:8000"
EXPLANATION_TIMEOUT = 300.0
_OK = 200
_NOT_FOUND = 404


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Warm up the running app before a demo.")
    parser.add_argument("--api", default=DEFAULT_API, help="address of the running API")
    parser.add_argument("--orders", type=int, default=6, help="riskiest orders to warm up")
    return parser.parse_args(argv)


def warm(client: httpx.Client, orders: int, say: Callable[[str], None] = print) -> list[str]:
    """Calls the API in demo order. Returns the order numbers warmed."""
    started = time.perf_counter()
    run = client.post("/api/v1/scoring/run")
    run.raise_for_status()
    say(f"Re-scored {run.json()['scored']} open orders with model {run.json()['model_version']}.")
    for path, name in (("/api/v1/briefing", "Briefing"), ("/api/v1/insights", "Insights")):
        client.get(path).raise_for_status()
        say(f"{name} ready.")
    queue = client.get("/api/v1/orders")
    queue.raise_for_status()
    picked = [str(o["order_number"]) for o in queue.json()[: max(orders, 0)]]
    say(f"Order list ready. Warming {len(picked)} riskiest orders: {', '.join(picked)}")
    for number in picked:
        client.get(f"/api/v1/orders/{number}").raise_for_status()
        t = time.perf_counter()
        explained = client.get(
            f"/api/v1/orders/{number}/risk-explanation", timeout=EXPLANATION_TIMEOUT
        )
        if explained.status_code == _NOT_FOUND and "FEATURE_DISABLED" in explained.text:
            say(f"  {number}: ready (risk explanation is turned off).")
            continue
        explained.raise_for_status()
        engine = explained.json()["engine"]
        say(f"  {number}: ready, explanation by {engine} in {time.perf_counter() - t:.0f} s.")
    say(f"Done in {time.perf_counter() - started:.0f} s. Present without restarting the backend.")
    return picked


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = _parse(argv)
    if urlsplit(args.api).hostname not in {"127.0.0.1", "localhost", "::1"}:
        logger.error("Warm-up only talks to an API on this machine.")
        return 2
    settings = Settings()
    configure_logging(settings)
    headers = {"X-API-Key": settings.api_key.get_secret_value()}
    try:
        with httpx.Client(
            base_url=args.api, headers=headers, timeout=60.0, trust_env=False
        ) as client:
            warm(client, args.orders)
    except httpx.ConnectError:
        logger.error("The API is not running at %s. Start the app first, then retry.", args.api)
        return 1
    except httpx.HTTPStatusError as exc:
        logger.error("The API answered %s for %s.", exc.response.status_code, exc.request.url.path)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
