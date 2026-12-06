"""Offline API tests for regional (Admin1) integration (Task M / FR-28)."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.case_data import load_dengue_admin1
from app.services.climate import load_climate_admin1


@pytest.fixture
def client():
    return TestClient(app)


def test_integrate_admin1_thailand_2010(client):
    resp = client.post(
        "/api/integrate",
        json={
            "disease": "dengue",
            "region": "Thailand",
            "variables": ["temperature", "precipitation"],
            "start_date": "2010-01-01",
            "end_date": "2010-12-31",
            "aggregation": "native",
            "climate_source": "open-meteo-era5",
            "case_data_source": "builtin",
            "spatial_level": "admin1",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["request_echo"]["spatial_level"] == "admin1"
    assert body["resolution"] == "month"
    assert body["statistical_summary"] is None

    rows = body["data"]
    assert len(rows) == 76 * 12  # 912 province-months
    pcodes = {r["admin1_pcode"] for r in rows}
    assert len(pcodes) == 76
    assert "TH38" not in pcodes  # Bueng Kan merged into TH43

    # Check values for TH10 2010-01 match bundled CSVs
    dengue_ref = load_dengue_admin1("THA", date(2010, 1, 1), date(2010, 1, 31))
    clim_ref = load_climate_admin1("THA", date(2010, 1, 1), date(2010, 1, 31))
    th10_jan = next(r for r in rows if r["admin1_pcode"] == "TH10" and r["period"] == "2010-01")
    assert th10_jan["case_count"] == float(
        dengue_ref[dengue_ref["admin1_pcode"] == "TH10"].iloc[0]["cases"]
    )
    assert th10_jan["temperature_mean_c"] == float(
        clim_ref[clim_ref["admin1_pcode"] == "TH10"].iloc[0]["temperature_2m_mean"]
    )
    assert th10_jan["precipitation_sum_mm"] == float(
        clim_ref[clim_ref["admin1_pcode"] == "TH10"].iloc[0]["precipitation_sum"]
    )
    assert th10_jan["population"] is None
    assert th10_jan["incidence_rate_per_100k"] is None

    # Licences / sources present
    assert any("CC BY 4.0" in lic for lic in body["licenses"])
    assert any("CC BY-IGO" in lic for lic in body["licenses"])


def test_integrate_admin1_lags_computed_per_province_without_leakage(client):
    resp = client.post(
        "/api/integrate",
        json={
            "disease": "dengue",
            "region": "Thailand",
            "variables": ["temperature"],
            "start_date": "2010-01-01",
            "end_date": "2010-03-31",
            "aggregation": "native",
            "climate_source": "open-meteo-era5",
            "case_data_source": "builtin",
            "spatial_level": "admin1",
            "lag_periods": [1],
        },
    )
    assert resp.status_code == 200
    rows = resp.json()["data"]

    by_pcode: dict[str, list[dict]] = {}
    for r in rows:
        by_pcode.setdefault(r["admin1_pcode"], []).append(r)

    assert len(by_pcode) == 76
    for pcode, p_rows in by_pcode.items():
        assert p_rows[0]["period"] == "2010-01"
        assert p_rows[0]["temperature_lag1"] is None, f"{pcode} leaked lag into first month"
        assert p_rows[1]["period"] == "2010-02"
        assert p_rows[1]["temperature_lag1"] == p_rows[0]["temperature_mean_c"]

    # Only the requested variable gets lag columns (the bundled file holds all four).
    assert all(
        k not in r
        for r in rows
        for k in ("precipitation_lag1", "temperature_min_lag1", "temperature_max_lag1")
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"disease": "malaria", "region": "Thailand"},
        {"disease": "dengue", "region": "Brazil"},
        {"disease": "dengue", "region": "Thailand", "climate_source": "nasa-power"},
        {"disease": "dengue", "region": "Thailand", "aggregation": "yearly"},
    ],
)
def test_integrate_admin1_validation_rejects_unsupported_inputs(client, overrides):
    payload = {
        "disease": "dengue",
        "region": "Thailand",
        "variables": ["temperature"],
        "start_date": "2010-01-01",
        "end_date": "2010-12-31",
        "aggregation": "native",
        "climate_source": "open-meteo-era5",
        "case_data_source": "builtin",
        "spatial_level": "admin1",
        **overrides,
    }
    resp = client.post("/api/integrate", json=payload)
    assert resp.status_code == 400


def test_integrate_admin1_preserves_missing_case_months_for_lka_2000(client):
    """Sri Lanka Eastern (LK5) has no dengue case rows in 2000; A20 requires keeping case_count null."""
    resp = client.post(
        "/api/integrate",
        json={
            "disease": "dengue",
            "region": "Sri Lanka",
            "variables": ["temperature"],
            "start_date": "2000-01-01",
            "end_date": "2000-12-31",
            "aggregation": "native",
            "climate_source": "open-meteo-era5",
            "case_data_source": "builtin",
            "spatial_level": "admin1",
        },
    )
    assert resp.status_code == 200
    rows = resp.json()["data"]
    lk5_rows = [r for r in rows if r["admin1_pcode"] == "LK5"]
    assert len(lk5_rows) == 12
    assert all(r["case_count"] is None for r in lk5_rows)
    assert all(r["temperature_mean_c"] is not None for r in lk5_rows)
