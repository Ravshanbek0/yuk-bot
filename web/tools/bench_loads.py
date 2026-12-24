"""Time GET /api/v1/loads against a running server and print p50 / p95 / max per scenario.

This is the command behind the "/loads p95" figure in docs/DECISIONS.md. It uses only the
standard library and sends requests one after another, so it measures the server's time
for one request at a time (database + serialisation + HTTP), not how many it can serve at once.

The numbers only mean something on a database that is big enough, and the script says
nothing about that: it prints the base URL and the sample counts, and the person running it
records the table size. The public throttle (240 requests a minute) would stop a benchmark
quickly, so run it against a server started with a higher limit, for example:

    THROTTLE_PUBLIC=100000/min uvicorn config.asgi:application --port 8200

Usage:

    python web/tools/bench_loads.py --base-url http://127.0.0.1:8200 --rounds 40
"""

import argparse
import json
import statistics
import sys
import time
from datetime import date, timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DEEP_PAGES = 100  # 100 pages of 100 rows: the last request starts 10 000 rows into history


def fetch(base: str, path: str, params: dict[str, str]) -> tuple[float, dict]:
    url = f"{base}/api/v1{path}"
    if params:
        url += "?" + urlencode(params)
    request = Request(url, headers={"Accept": "application/json"})
    started = time.perf_counter()
    try:
        with urlopen(request, timeout=30) as response:
            body = response.read()
    except HTTPError as error:
        sys.exit(f"{url} -> HTTP {error.code}: {error.read()[:200]!r}")
    except URLError as error:
        sys.exit(f"{url} -> {error.reason}")
    elapsed = (time.perf_counter() - started) * 1000
    return elapsed, json.loads(body)


def percentile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(share * (len(ordered) - 1))))]


def scenarios() -> dict[str, dict[str, str]]:
    month_ago = (date.today() - timedelta(days=30)).isoformat()
    return {
        "active, newest (the default list)": {},
        "active, origin + destination": {"origin": "tashkent", "destination": "samarkand"},
        "active, origin region": {"origin_region": "tashkent-region"},
        "active, cargo type": {"cargo_type": "cement"},
        "active, truck type + weight range": {
            "truck_type": "refrigerator",
            "weight_min": "5",
            "weight_max": "20",
        },
        "active, price range in UZS": {
            "currency": "UZS",
            "price_min": "2000000",
            "price_max": "6000000",
        },
        "history, first page (status=all)": {"status": "all"},
        "history, expired only": {"status": "expired"},
        "history, one route (status=all)": {
            "status": "all",
            "origin": "tashkent",
            "destination": "samarkand",
        },
        "history, last 30 days": {"status": "all", "posted_from": month_ago},
    }


def walk_history(base: str, pages: int) -> list[float]:
    """Follow next_cursor deeper and deeper into history; every page is one sample."""
    times: list[float] = []
    cursor = None
    for _ in range(pages):
        params = {"status": "all", "limit": "100"}
        if cursor:
            params["cursor"] = cursor
        elapsed, body = fetch(base, "/loads", params)
        times.append(elapsed)
        cursor = body["next_cursor"]
        if not cursor:
            break
    return times


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", default="http://127.0.0.1:8200")
    parser.add_argument("--rounds", type=int, default=40, help="requests per scenario")
    parser.add_argument("--warmup", type=int, default=5, help="untimed requests per scenario")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    results: dict[str, list[float]] = {}
    for name, params in scenarios().items():
        for _ in range(args.warmup):
            fetch(base, "/loads", params)
        results[name] = [fetch(base, "/loads", params)[0] for _ in range(args.rounds)]
    walk_history(base, 3)  # warm the deep path too
    deep = [t for _ in range(max(1, args.rounds // 20)) for t in walk_history(base, DEEP_PAGES)]
    results[f"history, paging {DEEP_PAGES} pages deep (limit=100)"] = deep

    width = max(len(name) for name in results)
    print(f"{'scenario'.ljust(width)}  {'n':>5}  {'p50 ms':>8}  {'p95 ms':>8}  {'max ms':>8}")
    for name, times in results.items():
        print(
            f"{name.ljust(width)}  {len(times):>5}  {statistics.median(times):>8.1f}  "
            f"{percentile(times, 0.95):>8.1f}  {max(times):>8.1f}"
        )
    everything = [t for times in results.values() for t in times]
    print(
        f"{'ALL requests together'.ljust(width)}  {len(everything):>5}  "
        f"{statistics.median(everything):>8.1f}  {percentile(everything, 0.95):>8.1f}  "
        f"{max(everything):>8.1f}"
    )


if __name__ == "__main__":
    main()
