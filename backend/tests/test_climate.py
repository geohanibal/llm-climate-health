"""Unit tests for app.services.climate. requests.get is mocked throughout so
these never touch the network.

Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis)
"""

from datetime import date
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from app.services import climate as climate_svc
from app.services.climate import (
    _period_key,
    aggregate_daily,
    fetch_climate,
    load_climate_admin1,
)


def test_period_key_month():
    series = pd.to_datetime(pd.Series(["2020-01-15", "2020-02-01"]))
    assert list(_period_key(series, "month")) == ["2020-01", "2020-02"]


def test_period_key_year():
    series = pd.to_datetime(pd.Series(["2020-01-15", "2021-06-01"]))
    assert list(_period_key(series, "year")) == ["2020", "2021"]


def test_period_key_day():
    series = pd.to_datetime(pd.Series(["2020-01-15", "2020-01-16"]))
    assert list(_period_key(series, "day")) == ["2020-01-15", "2020-01-16"]


def _mock_response(payload: dict) -> MagicMock:
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    resp.json.return_value = payload
    return resp


@patch("app.services.climate.requests.get")
def test_fetch_climate_open_meteo_aggregates_to_month(mock_get):
    mock_get.return_value = _mock_response(
        {
            "daily": {
                "time": ["2020-01-01", "2020-01-02", "2020-02-01"],
                "temperature_2m_mean": [20.0, 22.0, 25.0],
                "precipitation_sum": [1.0, 2.0, 3.0],
            }
        }
    )
    df = fetch_climate(
        "Thailand",
        ["temperature", "precipitation"],
        date(2020, 1, 1),
        date(2020, 2, 28),
        source="open-meteo-era5",
        resolution="month",
    )
    assert set(df["period"]) == {"2020-01", "2020-02"}
    jan = df[df["period"] == "2020-01"].iloc[0]
    assert jan["temperature_2m_mean"] == 21.0  # mean of 20 and 22
    assert jan["precipitation_sum"] == 3.0  # sum of 1 and 2
    # Fixed UTC, not "auto": a per-point local timezone would shift which
    # day/month a boundary reading falls into depending on the region.
    assert mock_get.call_args.kwargs["params"]["timezone"] == "UTC"


@patch("app.services.climate.requests.get")
def test_fetch_climate_all_missing_precipitation_stays_null_not_zero(mock_get):
    """Regression test: a period where every reading is missing (NASA
    POWER's -999.0 sentinel, already replaced with NA upstream) must sum to
    NaN, not 0.0 — a real zero-rainfall reading has to stay distinguishable
    from "no data for this period"."""
    mock_get.return_value = _mock_response(
        {
            "properties": {
                "parameter": {
                    "T2M": {"20200101": 20.0, "20200102": 22.0},
                    "PRECTOTCORR": {"20200101": -999.0, "20200102": -999.0},
                }
            }
        }
    )
    df = fetch_climate(
        "Thailand",
        ["temperature", "precipitation"],
        date(2020, 1, 1),
        date(2020, 1, 31),
        source="nasa-power",
        resolution="month",
    )
    jan = df[df["period"] == "2020-01"].iloc[0]
    assert pd.isna(jan["precipitation_sum"])


@patch("app.services.climate.requests.get")
def test_fetch_climate_nasa_power_aggregates_to_month(mock_get):
    mock_get.return_value = _mock_response(
        {
            "properties": {
                "parameter": {
                    "T2M": {"20200101": 20.0, "20200201": 24.0},
                    "PRECTOTCORR": {"20200101": 1.0, "20200201": 2.0},
                }
            }
        }
    )
    df = fetch_climate(
        "Thailand",
        ["temperature", "precipitation"],
        date(2020, 1, 1),
        date(2020, 2, 28),
        source="nasa-power",
        resolution="month",
    )
    assert set(df["period"]) == {"2020-01", "2020-02"}


@patch("app.services.climate.requests.get")
def test_fetch_climate_open_meteo_daily_resolution(mock_get):
    mock_get.return_value = _mock_response(
        {
            "daily": {
                "time": ["2020-01-01", "2020-01-02"],
                "temperature_2m_mean": [20.5, 21.3],
                "precipitation_sum": [4.2, 0.0],
            }
        }
    )
    df = fetch_climate(
        "Thailand",
        ["temperature", "precipitation"],
        date(2020, 1, 1),
        date(2020, 1, 2),
        source="open-meteo-era5",
        resolution="day",
    )
    assert list(df["period"]) == ["2020-01-01", "2020-01-02"]
    assert df.iloc[0]["temperature_2m_mean"] == 20.5
    assert df.iloc[0]["precipitation_sum"] == 4.2


def test_fetch_custom_upload_climate_daily_and_monthly():
    csv_bytes = b"date,temp,rain\n2023-05-01,25.0,10.0\n2023-05-02,27.0,0.0\n2023-06-01,30.0,5.0\n"
    # Test day resolution
    df_day = fetch_climate(
        "Thailand",
        ["temperature", "precipitation"],
        date(2023, 5, 1),
        date(2023, 5, 2),
        source="custom_upload",
        resolution="day",
        upload_content=csv_bytes,
    )
    assert list(df_day["period"]) == ["2023-05-01", "2023-05-02"]
    assert df_day.iloc[0]["temperature_2m_mean"] == 25.0
    assert df_day.iloc[0]["precipitation_sum"] == 10.0

    # Test month resolution
    df_month = fetch_climate(
        "Thailand",
        ["temperature", "precipitation"],
        date(2023, 5, 1),
        date(2023, 6, 30),
        source="custom_upload",
        resolution="month",
        upload_content=csv_bytes,
    )
    assert list(df_month["period"]) == ["2023-05", "2023-06"]
    may = df_month[df_month["period"] == "2023-05"].iloc[0]
    assert may["temperature_2m_mean"] == 26.0  # mean of 25 and 27
    assert may["precipitation_sum"] == 10.0  # sum of 10 and 0



@patch("app.services.climate.requests.get")
def test_fetch_climate_open_meteo_tmin_tmax_aggregates_mean_of_daily(mock_get):
    """Suttirat et al. (2026): monthly aggregation of daily minimum and maximum
    temperatures is the MEAN of daily extrema, not the monthly absolute extrema."""
    mock_get.return_value = _mock_response(
        {
            "daily": {
                "time": ["2020-01-01", "2020-01-02", "2020-01-03"],
                "temperature_2m_min": [18.0, 20.0, 22.0],
                "temperature_2m_max": [28.0, 30.0, 32.0],
            }
        }
    )
    df = fetch_climate(
        "Thailand",
        ["temperature_min", "temperature_max"],
        date(2020, 1, 1),
        date(2020, 1, 31),
        source="open-meteo-era5",
        resolution="month",
    )
    assert len(df) == 1
    row = df.iloc[0]
    assert row["period"] == "2020-01"
    # Mean of daily minima: (18 + 20 + 22) / 3 = 20.0
    assert row["temperature_2m_min"] == 20.0
    # Mean of daily maxima: (28 + 30 + 32) / 3 = 30.0
    assert row["temperature_2m_max"] == 30.0


@patch("app.services.climate.requests.get")
def test_fetch_climate_nasa_power_tmin_tmax(mock_get):
    """NASA POWER daily returns T2M_MIN and T2M_MAX, renamed to temperature_2m_min/max."""
    mock_get.return_value = _mock_response(
        {
            "properties": {
                "parameter": {
                    "T2M_MIN": {"20200101": 15.0, "20200102": 17.0},
                    "T2M_MAX": {"20200101": 25.0, "20200102": 29.0},
                }
            }
        }
    )
    df = fetch_climate(
        "Thailand",
        ["temperature_min", "temperature_max"],
        date(2020, 1, 1),
        date(2020, 1, 31),
        source="nasa-power",
        resolution="month",
    )
    assert len(df) == 1
    row = df.iloc[0]
    assert row["period"] == "2020-01"
    assert row["temperature_2m_min"] == 16.0  # mean of 15 and 17
    assert row["temperature_2m_max"] == 27.0  # mean of 25 and 29


def test_fetch_custom_upload_climate_tmin_tmax_aliases():
    """Custom upload supports aliases: tmin/tmax, temp_min/temp_max."""
    csv_bytes = b"date,tmin,tmax\n2023-05-01,19.0,29.0\n2023-05-02,21.0,31.0\n"
    df = fetch_climate(
        "Thailand",
        ["temperature_min", "temperature_max"],
        date(2023, 5, 1),
        date(2023, 5, 2),
        source="custom_upload",
        resolution="month",
        upload_content=csv_bytes,
    )
    assert len(df) == 1
    row = df.iloc[0]
    assert row["period"] == "2023-05"
    assert row["temperature_2m_min"] == 20.0  # mean of 19 and 21
    assert row["temperature_2m_max"] == 30.0  # mean of 29 and 31


@patch("app.services.climate.requests.get")
def test_aggregate_daily_matches_fetch_climate_output(mock_get):
    """Task K2 refactor: fetch_climate delegates to aggregate_daily without changing output."""
    payload = {
        "daily": {
            "time": ["2020-01-01", "2020-01-02", "2020-02-01"],
            "temperature_2m_mean": [20.0, 22.0, 25.0],
            "precipitation_sum": [1.0, 2.0, 3.0],
            "temperature_2m_min": [15.0, 17.0, 20.0],
            "temperature_2m_max": [26.0, 28.0, 31.0],
        }
    }
    mock_get.return_value = _mock_response(payload)

    df_fetch = fetch_climate(
        "Thailand",
        ["temperature", "precipitation", "temperature_min", "temperature_max"],
        date(2020, 1, 1),
        date(2020, 2, 28),
        source="open-meteo-era5",
        resolution="month",
    )

    daily = pd.DataFrame(payload["daily"])
    daily["time"] = pd.to_datetime(daily["time"])
    df_agg = aggregate_daily(daily, "month")

    pd.testing.assert_frame_equal(df_fetch, df_agg)


def test_load_climate_admin1_filters_range_and_preserves_gaps(tmp_path, monkeypatch):
    """Task K3: load_climate_admin1 filters [start, end] and keeps missing months absent (A20)."""
    csv_path = tmp_path / "climate_monthly_admin1_XXX.csv"
    csv_path.write_text(
        "admin1_pcode,admin1_name,month,temperature_2m_mean,precipitation_sum,temperature_2m_min,temperature_2m_max\n"
        "XX01,Alpha,2020-01-01,25.0,10.0,20.0,30.0\n"
        "XX01,Alpha,2020-03-01,27.0,20.0,22.0,32.0\n"
        "XX02,Beta,2020-02-01,24.0,5.0,19.0,29.0\n"
        "XX02,Beta,2020-04-01,28.0,40.0,23.0,33.0\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(climate_svc, "DATA_DIR", tmp_path)
    climate_svc._read_climate_admin1_csv.cache_clear()

    df = load_climate_admin1("XXX", date(2020, 1, 1), date(2020, 3, 31))
    assert list(df.columns) == [
        "admin1_pcode",
        "admin1_name",
        "month",
        "temperature_2m_mean",
        "precipitation_sum",
        "temperature_2m_min",
        "temperature_2m_max",
    ]
    # 2020-04-01 is outside [start, end]; 2020-02-01 for XX01 and 2020-01/03 for XX02 stay missing
    assert len(df) == 3
    xx01 = df[df["admin1_pcode"] == "XX01"]
    assert list(xx01["month"]) == [pd.Timestamp(2020, 1, 1), pd.Timestamp(2020, 3, 1)]


def test_load_climate_admin1_unknown_iso3_raises_value_error():
    with pytest.raises(ValueError, match="no regional climate data for ZZZ"):
        load_climate_admin1("ZZZ", date(2015, 1, 1), date(2015, 12, 31))


@pytest.mark.parametrize("bad_iso3", ["", "TH", "THAI", "../x", "T1A"])
def test_load_climate_admin1_rejects_non_iso3_input(bad_iso3):
    with pytest.raises(ValueError, match="no regional climate data"):
        load_climate_admin1(bad_iso3, date(2015, 1, 1), date(2015, 12, 31))


def _mock_429(reason: str = "Minutely API request limit exceeded. Please try again in one minute.") -> MagicMock:
    resp = MagicMock()
    resp.status_code = 429
    resp.json.return_value = {"error": True, "reason": reason}
    resp.headers = {"X-RateLimit-Remaining": "0"}
    return resp


@patch("app.services.climate.time.sleep")
@patch("app.services.climate.requests.get")
def test_open_meteo_429_once_then_success_retries(mock_get, mock_sleep):
    """A single 429 (e.g. the per-minute limit) is retried once after a short pause."""
    ok = _mock_response(
        {"daily": {"time": ["2020-01-01"], "temperature_2m_mean": [20.0]}}
    )
    ok.status_code = 200
    mock_get.side_effect = [_mock_429(), ok]

    df = fetch_climate("Thailand", ["temperature"], date(2020, 1, 1), date(2020, 1, 31))

    assert mock_get.call_count == 2
    mock_sleep.assert_called_once_with(climate_svc.OPEN_METEO_RATE_LIMIT_WAIT_SECONDS)
    assert df.iloc[0]["temperature_2m_mean"] == 20.0


@patch("app.services.climate.time.sleep")
@patch("app.services.climate.requests.get")
def test_open_meteo_429_twice_raises_clear_error_with_reason(mock_get, mock_sleep):
    """Two 429s in a row raise OpenMeteoRateLimitError carrying Open-Meteo's reason."""
    mock_get.side_effect = [_mock_429("Hourly API request limit exceeded."),
                            _mock_429("Hourly API request limit exceeded.")]

    with pytest.raises(climate_svc.OpenMeteoRateLimitError, match="Hourly API request limit exceeded"):
        fetch_climate("Thailand", ["temperature"], date(2020, 1, 1), date(2020, 1, 31))

    assert mock_get.call_count == 2  # exactly one retry, never more
    # RuntimeError subclass -> main.py maps it to a 502 with this readable message.
    assert issubclass(climate_svc.OpenMeteoRateLimitError, RuntimeError)
