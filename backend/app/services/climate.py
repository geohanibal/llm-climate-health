"""Climate (reanalysis) data access: Open-Meteo (ERA5) and NASA POWER.

Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis)
"""

import json
import logging
import time
from datetime import date
from functools import lru_cache

import pandas as pd
import requests

from app.config import DATA_DIR, REGIONS

logger = logging.getLogger(__name__)

OPEN_METEO_URL = "https://archive-api.open-meteo.com/v1/archive"
# Open-Meteo counts its free-tier limits (600/min, 5,000/h, 10,000/day) per IP,
# so offline build scripts on the same machine share the budget with the app.
# A short pause clears a per-minute limit; one retry is enough for that, and an
# hourly/daily limit would not clear by waiting seconds anyway.
OPEN_METEO_RATE_LIMIT_WAIT_SECONDS = 5


class OpenMeteoRateLimitError(RuntimeError):
    """Raised when Open-Meteo still answers HTTP 429 after one retry.

    Subclasses RuntimeError so the API layer turns it into a 502 that shows
    this message (not the raw URL) to the user.
    """
NASA_POWER_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"

OPEN_METEO_FIELDS = {
    "temperature": "temperature_2m_mean",
    "precipitation": "precipitation_sum",
    "temperature_min": "temperature_2m_min",
    "temperature_max": "temperature_2m_max",
}
NASA_POWER_FIELDS = {
    "temperature": "T2M",
    "precipitation": "PRECTOTCORR",
    "temperature_min": "T2M_MIN",
    "temperature_max": "T2M_MAX",
}


def _period_key(dt: pd.Series, resolution: str) -> pd.Series:
    if resolution == "decade":
        return (dt.dt.year // 10 * 10).astype(str) + "s"
    if resolution == "year":
        return dt.dt.strftime("%Y")
    if resolution == "day":
        return dt.dt.strftime("%Y-%m-%d")
    return dt.dt.strftime("%Y-%m")


TEMP_ALIASES = [
    "temperature_2m_mean",
    "temperature_mean_c",
    "temperature",
    "temp",
    "t2m",
    "tmean",
    "temp_mean",
    "air_temp",
    "air_temperature",
]
TEMP_MIN_ALIASES = [
    "temperature_2m_min",
    "temperature_min_c",
    "temperature_min",
    "temp_min",
    "tmin",
    "t_min",
    "min_temp",
    "min_temperature",
]
TEMP_MAX_ALIASES = [
    "temperature_2m_max",
    "temperature_max_c",
    "temperature_max",
    "temp_max",
    "tmax",
    "t_max",
    "max_temp",
    "max_temperature",
]
PRECIP_ALIASES = [
    "precipitation_sum",
    "precipitation_sum_mm",
    "precipitation",
    "precip",
    "rain",
    "rainfall",
    "prcp",
    "prectotcorr",
]
DATE_ALIASES = [
    "date",
    "time",
    "period",
    "datetime",
    "timestamp",
    "day",
    "month",
    "year",
]


def _find_matching_column(columns: list[str], aliases: list[str]) -> str | None:
    col_map = {str(c).lower().strip(): str(c) for c in columns}
    # Exact match first
    for alias in aliases:
        if alias in col_map:
            return col_map[alias]
    # Substring match second
    for col_clean, orig_col in col_map.items():
        for alias in aliases:
            if alias in col_clean:
                return orig_col
    return None


def fetch_custom_upload_climate(
    content: bytes,
    variables: list[str],
    start: date,
    end: date,
    resolution: str = "month",
) -> pd.DataFrame:
    """Parses a user-supplied meteorological station CSV dataset (with date,
    temperature, and/or precipitation columns) and aligns it to the target
    temporal resolution."""
    import io

    try:
        raw = pd.read_csv(io.BytesIO(content), on_bad_lines="skip")
    except Exception:
        raw = pd.read_csv(io.BytesIO(content), sep=None, engine="python", on_bad_lines="skip")

    cols = list(raw.columns)
    date_col = _find_matching_column(cols, DATE_ALIASES)
    if not date_col:
        raise ValueError(
            f"Could not find a date/time column in the uploaded weather CSV (columns: {cols}). "
            "Please include a column named 'date', 'time', or 'period'."
        )

    temp_col = _find_matching_column(cols, TEMP_ALIASES) if "temperature" in variables else None
    temp_min_col = _find_matching_column(cols, TEMP_MIN_ALIASES) if "temperature_min" in variables else None
    temp_max_col = _find_matching_column(cols, TEMP_MAX_ALIASES) if "temperature_max" in variables else None
    precip_col = _find_matching_column(cols, PRECIP_ALIASES) if "precipitation" in variables else None

    if not temp_col and not temp_min_col and not temp_max_col and not precip_col:
        raise ValueError(
            f"Could not find recognizable weather columns (temperature, min/max temperature, or precipitation) in uploaded CSV (columns: {cols}). "
            "Expected columns such as 'temperature', 'temp', 'tmin', 'tmax', 'precipitation', 'rain'."
        )

    raw["time"] = pd.to_datetime(raw[date_col], errors="coerce")
    valid = raw.dropna(subset=["time"]).copy()

    # Filter date range
    mask = (valid["time"].dt.date >= start) & (valid["time"].dt.date <= end)
    filtered = valid.loc[mask].copy()
    if filtered.empty:
        res_cols = ["period"]
        if temp_col:
            res_cols.append("temperature_2m_mean")
        if temp_min_col:
            res_cols.append("temperature_2m_min")
        if temp_max_col:
            res_cols.append("temperature_2m_max")
        if precip_col:
            res_cols.append("precipitation_sum")
        return pd.DataFrame(columns=res_cols)

    filtered["period"] = _period_key(filtered["time"], resolution)

    agg = {}
    if temp_col:
        filtered["temperature_2m_mean"] = pd.to_numeric(filtered[temp_col], errors="coerce")
        agg["temperature_2m_mean"] = "mean"
    if temp_min_col:
        filtered["temperature_2m_min"] = pd.to_numeric(filtered[temp_min_col], errors="coerce")
        # Aggregation is the mean of daily minima (e.g. monthly average of daily Tmin),
        # not the absolute monthly minimum; consistent with the monthly Tmin used by
        # Suttirat et al. (2026, TerraClimate).
        agg["temperature_2m_min"] = "mean"
    if temp_max_col:
        filtered["temperature_2m_max"] = pd.to_numeric(filtered[temp_max_col], errors="coerce")
        # Aggregation is the mean of daily maxima (e.g. monthly average of daily Tmax),
        # not the absolute monthly maximum; consistent with the monthly Tmax used by
        # Suttirat et al. (2026, TerraClimate).
        agg["temperature_2m_max"] = "mean"
    if precip_col:
        filtered["precipitation_sum"] = pd.to_numeric(filtered[precip_col], errors="coerce")
        agg["precipitation_sum"] = lambda s: s.sum(min_count=1)

    grouped = filtered.groupby("period", as_index=False).agg(agg)
    return grouped.round(2)


def _rate_limit_reason(resp: requests.Response) -> str:
    """Open-Meteo explains a 429 in a JSON body: {"error": true, "reason": "..."}.
    Falls back to the raw text when the body is not JSON."""
    try:
        return str(resp.json().get("reason") or "no reason given")
    except ValueError:
        return (resp.text or "no reason given")[:200]


def _fetch_open_meteo_daily(lat: float, lon: float, variables: list[str], start: date, end: date):
    daily_fields = [OPEN_METEO_FIELDS[v] for v in variables]
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "daily": ",".join(daily_fields),
        # Fixed, not "auto": "auto" resolves a per-point local timezone,
        # which shifts which calendar day/month a reading near a day
        # boundary falls into depending on the region — UTC keeps every
        # region's periods aligned to the same, deterministic boundary.
        "timezone": "UTC",
    }

    # Attempt 0 is the normal request; attempt 1 is the single retry after a 429.
    for attempt in range(2):
        resp = requests.get(OPEN_METEO_URL, params=params, timeout=30)
        if resp.status_code != 429:
            break
        reason = _rate_limit_reason(resp)
        logger.warning(
            "Open-Meteo HTTP 429 (attempt %d/2): %s; X-RateLimit-Remaining=%s",
            attempt + 1,
            reason,
            resp.headers.get("X-RateLimit-Remaining"),
        )
        if attempt == 0:
            time.sleep(OPEN_METEO_RATE_LIMIT_WAIT_SECONDS)
    else:
        # Both attempts were 429: the limit will not clear within seconds.
        raise OpenMeteoRateLimitError(
            f"Open-Meteo rate limit reached ({reason}). The free API limit is "
            "counted per IP address and is shared with offline download scripts "
            "on this machine. Please try again later (hourly limit: within "
            "an hour; daily limit: after midnight UTC)."
        )

    resp.raise_for_status()
    payload = resp.json()["daily"]
    df = pd.DataFrame(payload)
    df["time"] = pd.to_datetime(df["time"])
    return df


def _fetch_nasa_power_daily(lat: float, lon: float, variables: list[str], start: date, end: date):
    params_list = [NASA_POWER_FIELDS[v] for v in variables]
    resp = requests.get(
        NASA_POWER_URL,
        params={
            "parameters": ",".join(params_list),
            "community": "AG",
            "longitude": lon,
            "latitude": lat,
            "start": start.strftime("%Y%m%d"),
            "end": end.strftime("%Y%m%d"),
            "format": "JSON",
        },
        timeout=30,
    )
    resp.raise_for_status()
    series = resp.json()["properties"]["parameter"]

    df = pd.DataFrame({param: pd.Series(values) for param, values in series.items()})
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    df = df.replace(-999.0, pd.NA)
    df = df.rename(
        columns={
            "T2M": "temperature_2m_mean",
            "PRECTOTCORR": "precipitation_sum",
            "T2M_MIN": "temperature_2m_min",
            "T2M_MAX": "temperature_2m_max",
        }
    )
    df["time"] = df.index
    return df.reset_index(drop=True)


def aggregate_daily(daily: pd.DataFrame, resolution: str) -> pd.DataFrame:
    """Aggregate a daily climate DataFrame (with a datetime `time` column)
    to the requested resolution ("day", "month", "year", or "decade"):
    temperature variables as period mean, precipitation as period sum
    (min_count=1 so all-missing periods stay NaN).
    """
    df = daily.copy()
    df["period"] = _period_key(df["time"], resolution)

    agg = {}
    if "temperature_2m_mean" in df.columns:
        agg["temperature_2m_mean"] = "mean"
    if "temperature_2m_min" in df.columns:
        # Aggregation is the mean of daily minima (e.g. monthly average of daily Tmin),
        # not the absolute minimum; consistent with the monthly Tmin used by
        # Suttirat et al. (2026, TerraClimate).
        agg["temperature_2m_min"] = "mean"
    if "temperature_2m_max" in df.columns:
        # Aggregation is the mean of daily maxima (e.g. monthly average of daily Tmax),
        # not the absolute maximum; consistent with the monthly Tmax used by
        # Suttirat et al. (2026, TerraClimate).
        agg["temperature_2m_max"] = "mean"
    if "precipitation_sum" in df.columns:
        # min_count=1 makes an all-missing period sum to NaN instead of 0 —
        # a real zero-rainfall reading must stay distinguishable from "no
        # data for this period" (e.g. NASA POWER's -999.0 sentinel, already
        # replaced with NA above).
        agg["precipitation_sum"] = lambda s: s.sum(min_count=1)

    grouped = df.groupby("period", as_index=False).agg(agg)
    return grouped.round(2)


def fetch_climate(
    region: str,
    variables: list[str],
    start: date,
    end: date,
    source: str = "open-meteo-era5",
    resolution: str = "month",
    upload_content: bytes | None = None,
) -> pd.DataFrame:
    """Fetch daily reanalysis-based or user-uploaded climate data for a region's reference
    point and aggregate to the requested resolution ("day", "month", or "year"):
    temperature as the period mean, precipitation as the period sum."""
    if source == "custom_upload":
        if not upload_content:
            raise ValueError("No uploaded file provided for climate data source 'custom_upload'.")
        return fetch_custom_upload_climate(upload_content, variables, start, end, resolution)

    coords = REGIONS[region]
    if source == "nasa-power":
        daily = _fetch_nasa_power_daily(coords["lat"], coords["lon"], variables, start, end)
    else:
        daily = _fetch_open_meteo_daily(coords["lat"], coords["lon"], variables, start, end)

    return aggregate_daily(daily, resolution)


@lru_cache(maxsize=16)
def _read_climate_admin1_csv(path_str: str, mtime_ns: int) -> pd.DataFrame:
    df = pd.read_csv(path_str, dtype={"admin1_pcode": str, "admin1_name": str})
    df["month"] = pd.to_datetime(df["month"], format="%Y-%m-%d")
    return df


@lru_cache(maxsize=16)
def admin1_climate_meta(iso3: str) -> dict:
    """Metadata of the bundled Admin1 climate file for `iso3` (period,
    retrieval date, licence), as written by the build script; {} if absent."""
    iso3_code = str(iso3 or "").strip().upper()
    if len(iso3_code) != 3 or not iso3_code.isalpha():
        return {}
    path = DATA_DIR / f"climate_monthly_admin1_{iso3_code}.meta.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def admin1_climate_range(iso3: str) -> tuple[str, str] | None:
    """(first, last) month "YYYY-MM" covered by the bundled Admin1 climate file."""
    period = admin1_climate_meta(iso3).get("period") or {}
    if not period.get("start") or not period.get("end"):
        return None
    return period["start"][:7], period["end"][:7]


def load_climate_admin1(
    iso3: str,
    start: date,
    end: date,
) -> pd.DataFrame:
    """Loads monthly subnational (Admin1) climate data for `iso3` within `[start, end]`.

    Returns a DataFrame with columns:
        `admin1_pcode`, `admin1_name`, `month` (period start timestamp),
        followed by the available climate variable columns.
    Missing months remain absent (gaps are never filled, rule A20).
    """
    iso3_code = str(iso3 or "").strip().upper()
    # Only plain ISO 3166-1 alpha-3 codes may reach the file system path below.
    if len(iso3_code) != 3 or not iso3_code.isalpha():
        raise ValueError(f"no regional climate data for {iso3!r}")

    path = DATA_DIR / f"climate_monthly_admin1_{iso3_code}.csv"
    if not path.exists():
        raise ValueError(f"no regional climate data for {iso3}")

    raw = _read_climate_admin1_csv(str(path), path.stat().st_mtime_ns)
    mask = (raw["month"] >= pd.Timestamp(start)) & (raw["month"] <= pd.Timestamp(end))
    df = raw.loc[mask].copy()

    var_cols = [c for c in raw.columns if c not in ("admin1_pcode", "admin1_name", "month")]
    ordered_cols = ["admin1_pcode", "admin1_name", "month", *var_cols]

    if df.empty:
        return pd.DataFrame(columns=ordered_cols)

    return (
        df[ordered_cols]
        .sort_values(["admin1_pcode", "month"])
        .reset_index(drop=True)
    )
