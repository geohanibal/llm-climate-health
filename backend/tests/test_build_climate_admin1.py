"""Offline unit tests for scripts.build_climate_admin1 (Task K4 pacing & daily budget)."""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest
import requests

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scripts import build_climate_admin1 as bca  # noqa: E402


def _setup_temp_points(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pcodes: list[str]) -> tuple[Path, Path]:
    data_dir = tmp_path / "data"
    cache_dir = tmp_path / "cache"
    data_dir.mkdir()
    cache_dir.mkdir()

    rows = [
        {
            "admin1_pcode": p,
            "admin1_name": f"Prov {p}",
            "lat": 13.7 + i * 0.1,
            "lon": 100.5 + i * 0.1,
            "method": "representative_point",
        }
        for i, p in enumerate(pcodes)
    ]
    pd.DataFrame(rows).to_csv(data_dir / "admin1_points_XXX.csv", index=False)

    monkeypatch.setattr(bca, "DATA_DIR", data_dir)
    monkeypatch.setattr(bca, "CACHE_ROOT", cache_dir)
    return data_dir, cache_dir


def _mock_open_meteo_response(cost: float = 200.0) -> MagicMock:
    resp = MagicMock()
    resp.status_code = 200
    resp.raise_for_status = MagicMock()
    resp.headers = {"X-RateLimit-Cost": str(cost)}
    resp.json.return_value = {
        "daily": {
            "time": ["2020-01-01", "2020-01-02"],
            "temperature_2m_mean": [25.0, 27.0],
            "precipitation_sum": [1.0, 2.0],
            "temperature_2m_min": [20.0, 22.0],
            "temperature_2m_max": [30.0, 32.0],
        }
    }
    return resp


def test_pacing_sleeps_after_live_request_and_skips_cache_hit(tmp_path, monkeypatch):
    data_dir, cache_dir = _setup_temp_points(tmp_path, monkeypatch, ["XX01", "XX02"])

    # Pre-cache XX01 so only XX02 is a live request
    iso_cache = cache_dir / "XXX"
    iso_cache.mkdir(parents=True)
    cached_payload = {
        "daily": {
            "time": ["2020-01-01"],
            "temperature_2m_mean": [24.0],
            "precipitation_sum": [5.0],
            "temperature_2m_min": [19.0],
            "temperature_2m_max": [29.0],
        }
    }
    (iso_cache / "XX01_2020-01-01_2020-01-31.json").write_text(json.dumps(cached_payload), encoding="utf-8")

    mock_get = MagicMock(return_value=_mock_open_meteo_response(cost=200.0))
    mock_sleep = MagicMock()
    monkeypatch.setattr(bca.requests, "get", mock_get)
    monkeypatch.setattr(bca.time, "sleep", mock_sleep)

    meta = bca.build_climate_for_country(
        "XXX",
        start=date(2020, 1, 1),
        end=date(2020, 1, 31),
        hourly_budget=4500.0,
        daily_budget=9500.0,
    )

    assert mock_get.call_count == 1
    assert mock_sleep.call_count == 1
    expected_sleep = 200.0 * 3600.0 / 4500.0
    assert mock_sleep.call_args[0][0] == pytest.approx(expected_sleep)
    assert meta["this_run"]["cached_hits"] == 1
    assert meta["this_run"]["live_requests"] == 1
    assert meta["cumulative"]["live_requests_total"] == 2
    assert meta["cumulative"]["total_x_ratelimit_cost_known"] == 200.0
    assert meta["cumulative"]["responses_with_unknown_cost"] == 1
    assert (data_dir / "climate_monthly_admin1_XXX.csv").exists()


def test_daily_budget_stops_cleanly_with_exit_2_and_preserves_cache(tmp_path, monkeypatch):
    data_dir, cache_dir = _setup_temp_points(tmp_path, monkeypatch, ["XX01", "XX02", "XX03"])

    mock_get = MagicMock(return_value=_mock_open_meteo_response(cost=200.0))
    mock_sleep = MagicMock()
    monkeypatch.setattr(bca.requests, "get", mock_get)
    monkeypatch.setattr(bca.time, "sleep", mock_sleep)

    # Budget 350 allows XX01 (200), then before XX02: 200 + 200 = 400 > 350 -> stop cleanly
    with pytest.raises(SystemExit) as exc_info:
        bca.build_climate_for_country(
            "XXX",
            start=date(2020, 1, 1),
            end=date(2020, 1, 31),
            hourly_budget=4500.0,
            daily_budget=350.0,
            no_pace=True,
        )

    assert exc_info.value.code == 2
    assert mock_get.call_count == 1
    assert mock_sleep.call_count == 0
    assert not (data_dir / "climate_monthly_admin1_XXX.csv").exists()
    assert (cache_dir / "XXX" / "XX01_2020-01-01_2020-01-31.json").exists()


def test_rerun_with_all_cached_writes_csv_without_requests(tmp_path, monkeypatch):
    data_dir, cache_dir = _setup_temp_points(tmp_path, monkeypatch, ["XX01", "XX02"])
    iso_cache = cache_dir / "XXX"
    iso_cache.mkdir(parents=True)
    cached_payload = {
        "daily": {
            "time": ["2020-01-01"],
            "temperature_2m_mean": [24.0],
            "precipitation_sum": [5.0],
            "temperature_2m_min": [19.0],
            "temperature_2m_max": [29.0],
        }
    }
    for p in ["XX01", "XX02"]:
        (iso_cache / f"{p}_2020-01-01_2020-01-31.json").write_text(json.dumps(cached_payload), encoding="utf-8")

    mock_get = MagicMock()
    mock_sleep = MagicMock()
    monkeypatch.setattr(bca.requests, "get", mock_get)
    monkeypatch.setattr(bca.time, "sleep", mock_sleep)

    meta = bca.build_climate_for_country(
        "XXX",
        start=date(2020, 1, 1),
        end=date(2020, 1, 31),
    )

    assert mock_get.call_count == 0
    assert mock_sleep.call_count == 0
    assert meta["this_run"]["cached_hits"] == 2
    assert meta["this_run"]["live_requests"] == 0
    assert meta["cumulative"]["live_requests_total"] == 2
    assert meta["cumulative"]["total_x_ratelimit_cost_known"] == 0.0
    assert meta["cumulative"]["responses_with_unknown_cost"] == 2
    out_csv = data_dir / "climate_monthly_admin1_XXX.csv"
    assert out_csv.exists()
    df = pd.read_csv(out_csv)
    assert len(df) == 2


def test_timeout_once_then_success_retries_and_writes_cache_and_csv(tmp_path, monkeypatch):
    data_dir, cache_dir = _setup_temp_points(tmp_path, monkeypatch, ["XX01"])

    mock_get = MagicMock(
        side_effect=[
            requests.exceptions.ReadTimeout("timed out"),
            _mock_open_meteo_response(cost=150.0),
        ]
    )
    mock_sleep = MagicMock()
    monkeypatch.setattr(bca.requests, "get", mock_get)
    monkeypatch.setattr(bca.time, "sleep", mock_sleep)

    meta = bca.build_climate_for_country(
        "XXX",
        start=date(2020, 1, 1),
        end=date(2020, 1, 31),
        no_pace=True,
    )

    assert mock_get.call_count == 2
    assert [c[0][0] for c in mock_sleep.call_args_list] == [30]
    assert (cache_dir / "XXX" / "XX01_2020-01-01_2020-01-31.json").exists()
    assert (data_dir / "climate_monthly_admin1_XXX.csv").exists()
    assert meta["cumulative"]["total_x_ratelimit_cost_known"] == 150.0


def test_timeout_four_times_exits_2_with_no_csv_cache_or_tmp(tmp_path, monkeypatch):
    data_dir, cache_dir = _setup_temp_points(tmp_path, monkeypatch, ["XX01"])

    mock_get = MagicMock(side_effect=requests.exceptions.ReadTimeout("still timed out"))
    mock_sleep = MagicMock()
    monkeypatch.setattr(bca.requests, "get", mock_get)
    monkeypatch.setattr(bca.time, "sleep", mock_sleep)

    with pytest.raises(SystemExit) as exc_info:
        bca.build_climate_for_country(
            "XXX",
            start=date(2020, 1, 1),
            end=date(2020, 1, 31),
            no_pace=True,
        )

    assert exc_info.value.code == 2
    assert mock_get.call_count == 4
    assert [c[0][0] for c in mock_sleep.call_args_list] == [30, 60, 120]
    assert not (data_dir / "climate_monthly_admin1_XXX.csv").exists()
    assert not (cache_dir / "XXX" / "XX01_2020-01-01_2020-01-31.json").exists()
    assert list(tmp_path.rglob("*.tmp")) == []


def test_ledger_records_live_cost_and_counts_preexisting_unknown(tmp_path, monkeypatch):
    data_dir, cache_dir = _setup_temp_points(tmp_path, monkeypatch, ["XX01", "XX02"])
    iso_cache = cache_dir / "XXX"
    iso_cache.mkdir(parents=True)
    cached_payload = {
        "daily": {
            "time": ["2020-01-01"],
            "temperature_2m_mean": [24.0],
            "precipitation_sum": [5.0],
            "temperature_2m_min": [19.0],
            "temperature_2m_max": [29.0],
        }
    }
    (iso_cache / "XX01_2020-01-01_2020-01-31.json").write_text(json.dumps(cached_payload), encoding="utf-8")

    mock_get = MagicMock(return_value=_mock_open_meteo_response(cost=123.45))
    monkeypatch.setattr(bca.requests, "get", mock_get)
    monkeypatch.setattr(bca.time, "sleep", MagicMock())

    meta = bca.build_climate_for_country(
        "XXX",
        start=date(2020, 1, 1),
        end=date(2020, 1, 31),
        no_pace=True,
    )

    ledger = json.loads((iso_cache / "_ledger.json").read_text(encoding="utf-8"))
    assert "XX02_2020-01-01_2020-01-31.json" in ledger
    assert ledger["XX02_2020-01-01_2020-01-31.json"]["x_ratelimit_cost"] == 123.45
    assert "XX01_2020-01-01_2020-01-31.json" not in ledger
    assert meta["cumulative"] == {
        "live_requests_total": 2,
        "total_x_ratelimit_cost_known": 123.45,
        "responses_with_unknown_cost": 1,
    }
