"""Offline build script for regional (Admin1) monthly climate datasets (Option C).

Fetches daily ERA5 reanalysis data from Open-Meteo Historical Weather API for
one representative point per Admin1 unit (`admin1_points_<ISO3>.csv`), using
the exact same daily fields, UTC timezone, and `aggregate_daily` function as
`app.services.climate.fetch_climate`.

Disk cache & resume:
- Raw Open-Meteo JSON responses are saved to
  `backend/.cache/open_meteo/<ISO3>/<pcode>_<start>_<end>.json`.
- Re-running the script skips already-cached provinces.
- On HTTP 429 (rate limit), stops cleanly, reports progress, and exits with
  non-zero status so the user can resume later without losing work.

Terms of use (checked 2026-11-26, https://open-meteo.com/en/terms):
- Free non-commercial API: < 10,000 calls/day, 5,000/hour, 600/minute; CC BY 4.0.

Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis — Task K2 / FR-28)
"""

from __future__ import annotations

import argparse
import calendar
import json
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

SCRIPT_VERSION = "1.0.0"
DATA_DIR = BACKEND_DIR / "app" / "data"
CACHE_ROOT = BACKEND_DIR / ".cache" / "open_meteo"
TERMS_URL = "https://open-meteo.com/en/terms"
TERMS_CHECKED_DATE = "2026-11-26"
ALL_VARIABLES = list(OPEN_METEO_FIELDS.keys())
ALL_DAILY_FIELDS = [OPEN_METEO_FIELDS[v] for v in ALL_VARIABLES]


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


def _fetch_or_load_cached(
    iso3: str,
    pcode: str,
    lat: float,
    lon: float,
    start: date,
    end: date,
    sleep_seconds: float = 0.15,
) -> tuple[dict[str, Any], float | None, bool]:
    """Return (raw_json, x_ratelimit_cost_or_None, from_cache)."""
    cache_dir = CACHE_ROOT / iso3
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / f"{pcode}_{start.isoformat()}_{end.isoformat()}.json"

    if cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8")), None, True

    resp = requests.get(
        OPEN_METEO_URL,
        params={
            "latitude": lat,
            "longitude": lon,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "daily": ",".join(ALL_DAILY_FIELDS),
            "timezone": "UTC",
        },
        timeout=60,
    )
    if resp.status_code == 429:
        raise RateLimitError(f"HTTP 429 Too Many Requests at {pcode} ({lat}, {lon})")
    resp.raise_for_status()

    cost_header = resp.headers.get("X-RateLimit-Cost") or resp.headers.get("x-ratelimit-cost")
    cost = float(cost_header) if cost_header is not None else None

    payload = resp.json()
    cache_file.write_text(json.dumps(payload), encoding="utf-8")
    if sleep_seconds > 0:
        time.sleep(sleep_seconds)
    return payload, cost, False


class RateLimitError(RuntimeError):
    """Raised on HTTP 429 from Open-Meteo so the script can stop cleanly."""


def build_climate_for_country(
    iso3: str,
    start: date | None = None,
    end: date | None = None,
    include_merged_sources: bool = False,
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
    frames: list[pd.DataFrame] = []
    total_cost = 0.0
    live_requests = 0
    cached_hits = 0

    for idx, row in points_df.iterrows():
        pcode = str(row["admin1_pcode"])
        name = str(row["admin1_name"])
        lat = float(row["lat"])
        lon = float(row["lon"])

        try:
            payload, cost, from_cache = _fetch_or_load_cached(iso3, pcode, lat, lon, start, end)
        except RateLimitError as exc:
            done_count = idx
            left_count = total_provinces - idx
            print(
                f"[{iso3}] RATE LIMITED: {exc}. "
                f"Done: {done_count}/{total_provinces}, Left: {left_count}. "
                "Re-run the same command later to resume from disk cache."
            )
            raise SystemExit(2) from exc

        if from_cache:
            cached_hits += 1
        else:
            live_requests += 1
            if cost is not None:
                total_cost += cost
            print(
                f"[{iso3}] ({idx + 1}/{total_provinces}) {pcode} {name}: "
                f"X-RateLimit-Cost={cost} (cumulative={total_cost:.2f})"
            )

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
    meta_payload = {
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
        "live_requests": live_requests,
        "cached_hits": cached_hits,
        "total_x_ratelimit_cost": round(total_cost, 2),
        "retrieved_date": retrieved_date,
        "script_version": SCRIPT_VERSION,
    }
    out_meta.write_text(json.dumps(meta_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"[{iso3}] Wrote {len(out_df)} rows ({total_provinces} provinces) -> {out_csv.name}; "
        f"live={live_requests}, cached={cached_hits}, total_cost={total_cost:.2f}"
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
    args = parser.parse_args(argv)
    build_climate_for_country(
        args.iso3,
        start=args.start,
        end=args.end,
        include_merged_sources=args.include_merged_sources,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
