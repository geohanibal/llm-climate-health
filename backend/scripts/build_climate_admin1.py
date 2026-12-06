"""Offline build script for regional (Admin1) monthly climate datasets (Option C).

Fetches daily ERA5 reanalysis data from Open-Meteo Historical Weather API for
one representative point per Admin1 unit (`admin1_points_<ISO3>.csv`), using
the exact same daily fields, UTC timezone, and `aggregate_daily` function as
`app.services.climate.fetch_climate`.

Disk cache, retries, pacing & cumulative cost ledger:
- Raw Open-Meteo JSON responses are saved atomically (`*.json.tmp` -> `os.replace`)
  to `backend/.cache/open_meteo/<ISO3>/<pcode>_<start>_<end>.json`.
- Transient network errors (`Timeout`, `ConnectionError`) retry up to 3 times
  with 30 s, 60 s, 120 s waits before stopping cleanly (exit code 2). HTTP 429
  is never retried and stops cleanly immediately.
- `_ledger.json` in each country's cache folder tracks per-file
  `x_ratelimit_cost` and `fetched_utc` across runs for cumulative reporting in
  `.meta.json`.
- After every live request, sleeps `cost * 3600 / hourly_budget` seconds
  (default `--hourly-budget 4500`, safely below Open-Meteo's 5,000/hour and
  600/minute free limits).
- Before every live request, checks `--daily-budget` (default `9500`, counting
  only this run; the API's own counter may include other usage today, so HTTP
  429 handling remains as the safety net). Exceeding the budget stops cleanly
  with exit code 2 without writing the output CSV.

Terms of use (checked 2026-11-26, https://open-meteo.com/en/terms):
- Free non-commercial API: < 10,000 calls/day, 5,000/hour, 600/minute; CC BY 4.0.

Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis — Tasks K2, K4 & K5 / FR-28)
"""

from __future__ import annotations

import argparse
import calendar
import json
import os
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import requests

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import CLIMATE_SOURCES  # noqa: E402
from app.services.case_data import CHANGED_UNITS  # noqa: E402
from app.services.climate import (  # noqa: E402
    OPEN_METEO_FIELDS,
    OPEN_METEO_URL,
    aggregate_daily,
)

SCRIPT_VERSION = "1.2.0"
DATA_DIR = BACKEND_DIR / "app" / "data"
CACHE_ROOT = BACKEND_DIR / ".cache" / "open_meteo"
TERMS_URL = "https://open-meteo.com/en/terms"
TERMS_CHECKED_DATE = "2026-11-26"
ALL_VARIABLES = list(OPEN_METEO_FIELDS.keys())
ALL_DAILY_FIELDS = [OPEN_METEO_FIELDS[v] for v in ALL_VARIABLES]
DEFAULT_HOURLY_BUDGET = 4500.0
DEFAULT_DAILY_BUDGET = 9500.0
RETRY_WAITS_SECONDS = (30, 60, 120)
THA_HISTORICAL_NOTE = (
    "Before the ledger existed: 76 live requests, total X-RateLimit-Cost "
    "15862.29 over 2026-11-26/27 (see THESIS_KNOWLEDGE_BASE.md)"
)


class RateLimitError(RuntimeError):
    """Raised on HTTP 429 from Open-Meteo so the script can stop cleanly."""


class NetworkRetryExhaustedError(RuntimeError):
    """Raised when transient network errors persist after all retries."""


def _default_date_range(iso3: str) -> tuple[date, date]:
    case_csv = DATA_DIR / f"dengue_monthly_admin1_{iso3}.csv"
    if not case_csv.exists():
        raise FileNotFoundError(f"Case file not found for default dates: {case_csv}")
    df = pd.read_csv(case_csv, usecols=["month"])
    min_ym = str(df["month"].min())
    max_ym = str(df["month"].max())
    start = date.fromisoformat(f"{min_ym}-01")
    max_y, max_m = map(int, max_ym.split("-"))
    last_day = calendar.monthrange(max_y, max_m)[1]
    end = date(max_y, max_m, last_day)
    return start, end


def _cache_file_path(iso3: str, pcode: str, start: date, end: date) -> Path:
    return CACHE_ROOT / iso3 / f"{pcode}_{start.isoformat()}_{end.isoformat()}.json"


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(path.name + ".tmp")
    tmp_path.write_text(text, encoding="utf-8")
    os.replace(tmp_path, path)


def _ledger_path(iso3: str) -> Path:
    return CACHE_ROOT / iso3 / "_ledger.json"


def _load_ledger(iso3: str) -> dict[str, dict[str, Any]]:
    path = _ledger_path(iso3)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _record_ledger_entry(iso3: str, cache_filename: str, cost: float | None) -> None:
    ledger = _load_ledger(iso3)
    ledger[cache_filename] = {
        "x_ratelimit_cost": cost,
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
    }
    _atomic_write_text(_ledger_path(iso3), json.dumps(ledger, indent=2, ensure_ascii=False) + "\n")


def _compute_cumulative_stats(iso3: str) -> dict[str, Any]:
    cache_dir = CACHE_ROOT / iso3
    ledger = _load_ledger(iso3)

    cached_files = set()
    if cache_dir.exists():
        cached_files = {
            p.name
            for p in cache_dir.iterdir()
            if p.is_file() and p.name.endswith(".json") and p.name != "_ledger.json"
        }

    all_keys = set(ledger.keys()) | cached_files
    known_cost = 0.0
    unknown_count = 0
    for key in all_keys:
        entry = ledger.get(key)
        if entry is None or entry.get("x_ratelimit_cost") is None:
            unknown_count += 1
        else:
            known_cost += float(entry["x_ratelimit_cost"])

    return {
        "live_requests_total": len(all_keys),
        "total_x_ratelimit_cost_known": round(known_cost, 2),
        "responses_with_unknown_cost": unknown_count,
    }


def _fetch_live_open_meteo(
    iso3: str,
    pcode: str,
    lat: float,
    lon: float,
    start: date,
    end: date,
) -> tuple[dict[str, Any], float | None]:
    """Perform a live Open-Meteo request with retries on transient network errors,
    atomically cache the JSON, record it in `_ledger.json`, and return (payload, cost_or_None)."""
    cache_file = _cache_file_path(iso3, pcode, start, end)
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "daily": ",".join(ALL_DAILY_FIELDS),
        "timezone": "UTC",
    }

    last_exc: Exception | None = None
    for attempt in range(len(RETRY_WAITS_SECONDS) + 1):
        try:
            resp = requests.get(OPEN_METEO_URL, params=params, timeout=60)
            if resp.status_code == 429:
                raise RateLimitError(f"HTTP 429 Too Many Requests at {pcode} ({lat}, {lon})")
            resp.raise_for_status()

            cost_header = resp.headers.get("X-RateLimit-Cost") or resp.headers.get("x-ratelimit-cost")
            cost = float(cost_header) if cost_header is not None else None

            payload = resp.json()
            _atomic_write_text(cache_file, json.dumps(payload))
            _record_ledger_entry(iso3, cache_file.name, cost)
            return payload, cost
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
            last_exc = exc
            if attempt < len(RETRY_WAITS_SECONDS):
                wait_s = RETRY_WAITS_SECONDS[attempt]
                print(
                    f"[{iso3}] Network error at {pcode} ({exc.__class__.__name__}: {exc}); "
                    f"retrying ({attempt + 1}/{len(RETRY_WAITS_SECONDS)}) in {wait_s} s..."
                )
                time.sleep(wait_s)
            else:
                raise NetworkRetryExhaustedError(
                    f"Network error at {pcode} after {len(RETRY_WAITS_SECONDS)} retries: {last_exc}"
                ) from exc

    raise NetworkRetryExhaustedError(f"Network error at {pcode}: {last_exc}")


def build_climate_for_country(
    iso3: str,
    start: date | None = None,
    end: date | None = None,
    include_merged_sources: bool = False,
    hourly_budget: float = DEFAULT_HOURLY_BUDGET,
    daily_budget: float = DEFAULT_DAILY_BUDGET,
    no_pace: bool = False,
) -> dict[str, Any]:
    """Fetch & aggregate monthly Admin1 climate for `iso3`."""
    iso3 = iso3.strip().upper()
    points_csv = DATA_DIR / f"admin1_points_{iso3}.csv"
    if not points_csv.exists():
        raise FileNotFoundError(f"Points file not found: {points_csv}")

    if start is None or end is None:
        def_start, def_end = _default_date_range(iso3)
        start = start or def_start
        end = end or def_end

    points_df = pd.read_csv(points_csv, dtype={"admin1_pcode": str, "admin1_name": str})
    if not include_merged_sources and iso3 in CHANGED_UNITS:
        merged_sources = set(CHANGED_UNITS[iso3].keys())
        points_df = points_df[~points_df["admin1_pcode"].isin(merged_sources)].reset_index(drop=True)

    total_provinces = len(points_df)
    already_cached = sum(
        1
        for _, r in points_df.iterrows()
        if _cache_file_path(iso3, str(r["admin1_pcode"]), start, end).exists()
    )
    to_fetch = total_provinces - already_cached

    last_known_cost: float | None = None
    if to_fetch == 0:
        est_str = "0.00 calls, 0s"
    else:
        est_str = "unknown (no prior X-RateLimit-Cost in this run)"

    print(
        f"[{iso3}] Provinces: {total_provinces} total, {already_cached} cached, "
        f"{to_fetch} to fetch; estimated cost & time: {est_str}"
    )

    frames: list[pd.DataFrame] = []
    total_cost = 0.0
    live_requests = 0
    cached_hits = 0

    for idx, row in points_df.iterrows():
        pcode = str(row["admin1_pcode"])
        name = str(row["admin1_name"])
        lat = float(row["lat"])
        lon = float(row["lon"])

        cache_file = _cache_file_path(iso3, pcode, start, end)
        if cache_file.exists():
            payload = json.loads(cache_file.read_text(encoding="utf-8"))
            cached_hits += 1
        else:
            projected_next = total_cost + (last_known_cost if last_known_cost is not None else 0.0)
            if projected_next > daily_budget:
                done_count = idx
                left_count = total_provinces - idx
                print(
                    f"[{iso3}] DAILY BUDGET REACHED ({total_cost:.2f} + {last_known_cost:.2f} > {daily_budget:.2f}). "
                    f"Done: {done_count}/{total_provinces}, Left: {left_count}. "
                    "Re-run tomorrow, the cache continues where it stopped."
                )
                raise SystemExit(2)

            try:
                payload, cost = _fetch_live_open_meteo(iso3, pcode, lat, lon, start, end)
            except RateLimitError as exc:
                done_count = idx
                left_count = total_provinces - idx
                print(
                    f"[{iso3}] RATE LIMITED: {exc}. "
                    f"Done: {done_count}/{total_provinces}, Left: {left_count}. "
                    "Re-run the same command later, the cache continues where it stopped."
                )
                raise SystemExit(2) from exc
            except NetworkRetryExhaustedError as exc:
                done_count = idx
                left_count = total_provinces - idx
                print(
                    f"[{iso3}] NETWORK FAILED: {exc}. "
                    f"Done: {done_count}/{total_provinces}, Left: {left_count}. "
                    "Re-run the same command later, the cache continues."
                )
                raise SystemExit(2) from exc

            if cost is None:
                fallback = last_known_cost if last_known_cost is not None else 1.0
                print(
                    f"[{iso3}] WARNING: X-RateLimit-Cost header missing for {pcode}; "
                    f"using {fallback}"
                )
                cost = fallback
            else:
                last_known_cost = cost

            live_requests += 1
            total_cost += cost
            print(
                f"[{iso3}] ({idx + 1}/{total_provinces}) {pcode} {name}: "
                f"X-RateLimit-Cost={cost} (cumulative={total_cost:.2f})"
            )

            if not no_pace and hourly_budget > 0:
                sleep_seconds = cost * 3600.0 / hourly_budget
                time.sleep(sleep_seconds)

        daily = pd.DataFrame(payload["daily"])
        daily["time"] = pd.to_datetime(daily["time"])
        monthly = aggregate_daily(daily, "month")
        monthly["month"] = monthly["period"] + "-01"
        monthly.insert(0, "admin1_name", name)
        monthly.insert(0, "admin1_pcode", pcode)
        ordered_cols = ["admin1_pcode", "admin1_name", "month", *ALL_DAILY_FIELDS]
        frames.append(monthly[ordered_cols])

    out_df = (
        pd.concat(frames, ignore_index=True)
        .sort_values(["admin1_pcode", "month"])
        .reset_index(drop=True)
    )
    out_csv = DATA_DIR / f"climate_monthly_admin1_{iso3}.csv"
    out_meta = DATA_DIR / f"climate_monthly_admin1_{iso3}.meta.json"
    out_df.to_csv(out_csv, index=False)

    retrieved_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    cumulative = _compute_cumulative_stats(iso3)
    meta_payload: dict[str, Any] = {
        "iso3": iso3,
        "source": "Open-Meteo Historical Weather API (ERA5)",
        "license": CLIMATE_SOURCES["open-meteo-era5"]["license"],
        "terms_url": TERMS_URL,
        "terms_checked_date": TERMS_CHECKED_DATE,
        "point_file": points_csv.name,
        "period": {"start": start.isoformat(), "end": end.isoformat()},
        "variables": ALL_DAILY_FIELDS,
        "provinces": total_provinces,
        "rows": len(out_df),
        "this_run": {
            "live_requests": live_requests,
            "cached_hits": cached_hits,
            "total_x_ratelimit_cost": round(total_cost, 2),
            "hourly_budget": hourly_budget,
            "daily_budget": daily_budget,
        },
        "cumulative": cumulative,
        "retrieved_date": retrieved_date,
        "script_version": SCRIPT_VERSION,
    }
    if iso3 == "THA":
        meta_payload["note"] = THA_HISTORICAL_NOTE

    out_meta.write_text(json.dumps(meta_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"[{iso3}] Wrote {len(out_df)} rows ({total_provinces} provinces) -> {out_csv.name}; "
        f"this_run(live={live_requests}, cached={cached_hits}, cost={total_cost:.2f}); "
        f"cumulative={cumulative}"
    )
    return meta_payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build monthly Admin1 climate CSV from Open-Meteo ERA5.")
    parser.add_argument("iso3", help="ISO3 country code (e.g. THA)")
    parser.add_argument("--start", type=date.fromisoformat, default=None, help="Start date YYYY-MM-DD")
    parser.add_argument("--end", type=date.fromisoformat, default=None, help="End date YYYY-MM-DD")
    parser.add_argument(
        "--include-merged-sources",
        action="store_true",
        help="Also fetch points for source units in CHANGED_UNITS (e.g. TH38).",
    )
    parser.add_argument(
        "--hourly-budget",
        type=float,
        default=DEFAULT_HOURLY_BUDGET,
        help="Max API cost per hour for pacing sleeps (default: 4500).",
    )
    parser.add_argument(
        "--daily-budget",
        type=float,
        default=DEFAULT_DAILY_BUDGET,
        help=(
            "Max API cost for this run (default: 9500). Counts only this run; "
            "the API's own counter may include other usage today (HTTP 429 stays as safety net)."
        ),
    )
    parser.add_argument(
        "--no-pace",
        action="store_true",
        help="For tests only: skip sleeping after live requests.",
    )
    args = parser.parse_args(argv)
    build_climate_for_country(
        args.iso3,
        start=args.start,
        end=args.end,
        include_merged_sources=args.include_merged_sources,
        hourly_budget=args.hourly_budget,
        daily_budget=args.daily_budget,
        no_pace=args.no_pace,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
