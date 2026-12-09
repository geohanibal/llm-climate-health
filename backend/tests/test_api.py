"""Integration tests for the FastAPI endpoints in app.main.

Note: test_integrate_end_to_end_dengue_thailand hits the real Open-Meteo
climate API (no way to test the actual pipeline without it) and therefore
needs internet access. Everything else here is network-free.

Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis)
"""

import io
import json
from datetime import date, timedelta
from unittest.mock import patch

import pandas as pd
import pytest
import requests
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_options_shape():
    resp = client.get("/api/options")
    assert resp.status_code == 200
    body = resp.json()
    assert "dengue" in body["diseases"]
    assert "Thailand" in body["regions"]
    assert "temperature" in body["variables"]


def _valid_request(**overrides):
    req = {
        "disease": "dengue",
        "region": "Thailand",
        "variables": ["temperature", "precipitation"],
        "start_date": "2020-01-01",
        "end_date": "2020-03-01",
        "aggregation": "native",
        "climate_source": "open-meteo-era5",
        "case_data_source": "builtin",
    }
    req.update(overrides)
    return req


def test_integrate_rejects_unknown_region():
    resp = client.post("/api/integrate", json=_valid_request(region="Atlantis"))
    assert resp.status_code == 400


def test_integrate_rejects_unknown_disease():
    resp = client.post("/api/integrate", json=_valid_request(disease="not-a-disease"))
    assert resp.status_code == 400


def test_integrate_rejects_start_after_end():
    resp = client.post(
        "/api/integrate", json=_valid_request(start_date="2021-01-01", end_date="2020-01-01")
    )
    assert resp.status_code == 400


def test_integrate_rejects_custom_url_without_url():
    resp = client.post("/api/integrate", json=_valid_request(case_data_source="custom_url"))
    assert resp.status_code == 400


def test_integrate_rejects_tmd_source_for_non_thailand_region():
    resp = client.post(
        "/api/integrate",
        json=_valid_request(region="Kenya", disease="malaria", climate_source="tmd"),
    )
    assert resp.status_code == 400


def test_integrate_with_tmd_source_returns_clear_error_without_credentials(monkeypatch):
    """Without TMD_API_UID/TMD_API_UKEY configured, this must surface a
    clear 503 (local misconfiguration, not an upstream/TMD failure) with an
    actionable message — not a 502 or an opaque 500."""
    monkeypatch.setattr("app.services.tmd.TMD_API_UID", "")
    monkeypatch.setattr("app.services.tmd.TMD_API_UKEY", "")
    resp = client.post("/api/integrate", json=_valid_request(climate_source="tmd"))
    assert resp.status_code == 503
    assert "TMD_API_UID" in resp.json()["detail"]


def test_integrate_rejects_future_end_date():
    resp = client.post(
        "/api/integrate",
        json=_valid_request(end_date=(date.today() + timedelta(days=1)).isoformat()),
    )
    assert resp.status_code == 400
    assert "future" in resp.json()["detail"]


@patch("app.main.run_integration")
def test_integrate_wraps_upstream_network_failure_as_502(mock_run):
    mock_run.side_effect = requests.exceptions.ConnectionError("no route to host")
    resp = client.post("/api/integrate", json=_valid_request(region="Kenya", disease="malaria"))
    assert resp.status_code == 502
    assert "upstream" in resp.json()["detail"]


def test_options_exposes_region_coverage_for_dengue():
    resp = client.get("/api/options")
    body = resp.json()
    coverage = body["diseases"]["dengue"]["region_coverage"]
    assert coverage["Thailand"][0] <= coverage["Thailand"][1]


@patch("app.services.etl.fetch_climate")
def test_integrate_out_of_coverage_window_is_accepted_but_returns_no_cases(mock_climate):
    """Pins current (intentional) behavior: DISEASE_REGION_COVERAGE is
    advisory only — the frontend warns, but the backend still runs the
    query rather than hard-rejecting it. Italy's real dengue rows only
    start in 2024, so a pre-2024 window must come back 200 with every
    case_count null instead of a validation error."""
    mock_climate.return_value = pd.DataFrame(
        {"period": ["2000-01", "2000-02"], "temperature_2m_mean": [10.0, 11.0], "precipitation_sum": [5.0, 6.0]}
    )
    resp = client.post(
        "/api/integrate",
        json=_valid_request(
            region="Italy", start_date="2000-01-01", end_date="2000-06-01"
        ),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert all(row["case_count"] is None for row in body["data"])


@patch("app.services.source_discovery.hdx.search_case_datasets")
@patch("app.services.source_discovery.who_gho.search_indicators")
def test_search_case_sources_endpoint_returns_combined_results(mock_who, mock_hdx):
    mock_who.return_value = [{"code": "MALARIA_EST_CASES", "name": "Estimated malaria cases"}]
    mock_hdx.return_value = []
    resp = client.get("/api/search-case-sources", params={"disease": "malaria", "region": "Kenya"})
    assert resp.status_code == 200
    body = resp.json()
    assert body[0]["source_type"] == "who_gho"


def test_search_case_sources_rejects_unknown_disease():
    resp = client.get("/api/search-case-sources", params={"disease": "not-a-disease", "region": "Kenya"})
    assert resp.status_code == 400


def test_search_case_sources_rejects_unknown_region():
    resp = client.get("/api/search-case-sources", params={"disease": "malaria", "region": "Atlantis"})
    assert resp.status_code == 400


@patch("app.services.etl.fetch_climate")
def test_integrate_upload_runs_pipeline_with_uploaded_csv(mock_climate):
    mock_climate.return_value = pd.DataFrame(
        {"period": ["2020-01", "2020-02"], "temperature_2m_mean": [25.0, 26.0], "precipitation_sum": [1.0, 2.0]}
    )
    file_content = b"month,cases\n2020-01,5\n2020-02,7\n"
    resp = client.post(
        "/api/integrate/upload",
        data={
            "disease": "dengue",
            "region": "Thailand",
            "variables": "temperature,precipitation",
            "start_date": "2020-01-01",
            "end_date": "2020-03-01",
        },
        files={"file": ("cases.csv", io.BytesIO(file_content), "text/csv")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "cases.csv" in body["sources"][1]
    assert any(row["case_count"] is not None for row in body["data"])


def test_integrate_upload_rejects_unknown_region():
    resp = client.post(
        "/api/integrate/upload",
        data={
            "disease": "dengue",
            "region": "Atlantis",
            "variables": "temperature",
            "start_date": "2020-01-01",
            "end_date": "2020-03-01",
        },
        files={"file": ("cases.csv", io.BytesIO(b"month,cases\n2020-01,5\n"), "text/csv")},
    )
    assert resp.status_code == 400


def test_integrate_rejects_custom_upload_source_on_json_endpoint():
    resp = client.post("/api/integrate", json=_valid_request(case_data_source="custom_upload"))
    assert resp.status_code == 400


@pytest.mark.network
def test_integrate_end_to_end_dengue_thailand():
    resp = client.post("/api/integrate", json=_valid_request())
    assert resp.status_code == 200
    body = resp.json()
    assert body["resolution"] == "month"
    assert body["explanation_source"] in ("llm", "fallback")


def test_integrate_upload_custom_weather_file():
    weather_csv = b"date,temperature,precipitation\n2020-01-01,25.0,5.0\n2020-01-02,26.0,0.0\n"
    resp = client.post(
        "/api/integrate/upload",
        data={
            "disease": "dengue",
            "region": "Thailand",
            "variables": "temperature,precipitation",
            "start_date": "2020-01-01",
            "end_date": "2020-01-02",
            "aggregation": "daily",
            "climate_source": "custom_upload",
            "case_data_source": "builtin",
        },
        files={"climate_file": ("meteo_station.csv", io.BytesIO(weather_csv), "text/csv")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["resolution"] == "day"
    assert "meteo_station.csv" in body["sources"][0]
    assert len(body["data"]) == 2
    assert body["data"][0]["temperature_mean_c"] == 25.0

    assert len(body["data"]) > 0


def test_search_population_sources_api():
    resp = client.get("/api/search-population-sources?region=Thailand&query=urban")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert any("Urban" in s["title"] for s in data)


def test_integrate_upload_custom_population_file():
    pop_csv = b"year,population\n2020,70000000\n2021,71000000\n"
    weather_csv = b"date,temperature,precipitation\n2020-01-01,25.0,5.0\n2020-01-02,26.0,0.0\n"
    cases_csv = b"date,cases\n2020-01-01,100\n2020-01-02,120\n"
    resp = client.post(
        "/api/integrate/upload",
        data={
            "disease": "dengue",
            "region": "Thailand",
            "variables": "temperature,precipitation",
            "start_date": "2020-01-01",
            "end_date": "2020-01-02",
            "aggregation": "daily",
            "climate_source": "custom_upload",
            "case_data_source": "custom_upload",
            "population_source": "custom_upload",
        },
        files={
            "file": ("cases.csv", io.BytesIO(cases_csv), "text/csv"),
            "climate_file": ("weather.csv", io.BytesIO(weather_csv), "text/csv"),
            "population_file": ("my_pop.csv", io.BytesIO(pop_csv), "text/csv"),
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "my_pop.csv" in body["sources"][2]
    assert len(body["data"]) == 2
    assert body["data"][0]["population"] == 70000000.0
    # Incidence = (100 / 70000000) * 100000 = 0.143
    assert body["data"][0]["incidence_rate_per_100k"] == 0.143



@patch("app.services.etl.fetch_climate")
def test_integrate_response_carries_licences_and_system_version(mock_climate):
    """FR-25: every response names the licence of each source (same order as
    `sources`) and the software version, so an export can be traced back."""
    mock_climate.return_value = pd.DataFrame(
        {"period": ["2020-01", "2020-02"], "temperature_2m_mean": [25.0, 26.0], "precipitation_sum": [1.0, 2.0]}
    )
    resp = client.post(
        "/api/integrate",
        json=_valid_request(region="Thailand", start_date="2020-01-01", end_date="2020-02-28"),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["licenses"]) == len(body["sources"]) == 3
    assert body["licenses"][0].startswith("Climate data: Weather data by Open-Meteo.com, API data under CC BY 4.0")
    # Copernicus licence v1.2, clauses 5.1.2 and 5.1.3: attribution + disclaimer.
    assert "Contains modified Copernicus Climate Change Service information" in body["licenses"][0]
    assert "Neither the European Commission nor ECMWF is responsible" in body["licenses"][0]
    assert "OpenDengue" in body["licenses"][1] and "CC BY 4.0" in body["licenses"][1]
    assert "CC BY 4.0" in body["licenses"][2]
    assert body["system_version"]


@patch("app.services.etl.fetch_climate")
def test_integrate_upload_marks_user_data_licence_as_uploader_responsibility(mock_climate):
    mock_climate.return_value = pd.DataFrame(
        {"period": ["2020-01", "2020-02"], "temperature_2m_mean": [25.0, 26.0], "precipitation_sum": [1.0, 2.0]}
    )
    resp = client.post(
        "/api/integrate/upload",
        data={
            "disease": "dengue",
            "region": "Thailand",
            "variables": "temperature,precipitation",
            "start_date": "2020-01-01",
            "end_date": "2020-03-01",
        },
        files={"file": ("cases.csv", io.BytesIO(b"month,cases\n2020-01,5\n2020-02,7\n"), "text/csv")},
    )
    assert resp.status_code == 200
    assert "uploader's responsibility" in resp.json()["licenses"][1]


@patch("app.services.etl.fetch_climate")
def test_integrate_cache_hit_preserves_data_coverage(mock_climate):
    mock_climate.return_value = pd.DataFrame(
        {"period": ["2020-01", "2020-02"], "temperature_2m_mean": [25.0, 26.0], "precipitation_sum": [1.0, 2.0]}
    )
    req_data = _valid_request(region="Thailand", start_date="2020-01-01", end_date="2020-02-28")
    resp1 = client.post("/api/integrate", json=req_data)
    assert resp1.status_code == 200
    body1 = resp1.json()
    assert body1["cached"] is False
    assert "data_coverage" in body1
    assert len(body1["data_coverage"]) > 0

    resp2 = client.post("/api/integrate", json=req_data)
    assert resp2.status_code == 200
    body2 = resp2.json()
    assert body2["cached"] is True
    assert body2["data_coverage"] == body1["data_coverage"]


@patch("app.services.etl.fetch_climate")
def test_compare_sources_climate_endpoint(mock_climate):
    def fake_fetch_climate(*args, **kwargs):
        return pd.DataFrame({
            "period": ["2020-01", "2020-02", "2020-03", "2020-04", "2020-05", "2020-06"],
            "temperature_2m_mean": [25.0, 26.0, 27.0, 28.0, 29.0, 30.0],
            "precipitation_sum": [10.0, 15.0, 20.0, 25.0, 30.0, 35.0],
        })
    mock_climate.side_effect = fake_fetch_climate

    payload = {
        "region": "Thailand",
        "disease": "dengue",
        "start_date": "2020-01-01",
        "end_date": "2020-06-30",
        "aggregation": "native",
        "compare_kind": "climate",
        "climate_source": "open-meteo-era5",
        "alternative_climate_source": "nasa-power",
    }
    resp = client.post("/api/compare-sources", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["compare_kind"] == "climate"
    assert "Open-Meteo" in data["source_a_label"]
    assert "NASA POWER" in data["source_b_label"]
    assert len(data["variables"]) >= 1
    temp_comp = next((c for c in data["variables"] if "temperature" in c["variable"].lower()), None)
    assert temp_comp is not None
    assert temp_comp["verdict"] == "very_similar"
    assert temp_comp["pearson_r"] == 1.0


def test_compare_sources_rejects_unknown_region():
    payload = {
        "region": "Atlantis",
        "disease": "dengue",
        "start_date": "2020-01-01",
        "end_date": "2020-06-30",
        "aggregation": "native",
        "compare_kind": "climate",
        "climate_source": "open-meteo-era5",
        "alternative_climate_source": "nasa-power",
    }
    resp = client.post("/api/compare-sources", json=payload)
    assert resp.status_code == 400



def test_compare_sources_rejects_uploaded_sources():
    """Uploads are not stored server-side, so comparison must answer 400 clearly."""
    payload = {
        "region": "Thailand",
        "disease": "dengue",
        "start_date": "2020-01-01",
        "end_date": "2020-06-30",
        "case_data_source": "custom_upload",
        "compare_kind": "climate",
    }
    resp = client.post("/api/compare-sources", json=payload)
    assert resp.status_code == 400
    assert "uploaded files" in resp.json()["detail"]



@patch("app.services.etl.fetch_climate")
def test_compare_sources_upload_endpoint_success(mock_climate):
    def fake_climate(*args, **kwargs):
        return pd.DataFrame({
            "period": ["2020-01", "2020-02", "2020-03", "2020-04", "2020-05", "2020-06"],
            "temperature_2m_mean": [25.0, 26.0, 27.0, 28.0, 29.0, 30.0],
            "precipitation_sum": [10.0, 15.0, 20.0, 25.0, 30.0, 35.0],
        })
    mock_climate.side_effect = fake_climate

    req_json = json.dumps({
        "region": "Thailand",
        "disease": "dengue",
        "start_date": "2020-01-01",
        "end_date": "2020-06-30",
        "aggregation": "native",
        "compare_kind": "cases",
        "case_data_source": "builtin",
        "alternative_case_data_source": "custom_upload",
    })

    csv_data = b"date,cases\n2020-01-01,500\n2020-02-01,600\n2020-03-01,700\n2020-04-01,800\n2020-05-01,900\n2020-06-01,1000\n"

    resp = client.post(
        "/api/compare-sources/upload",
        data={"request": req_json},
        files={"file": ("my_cases.csv", csv_data, "text/csv")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["compare_kind"] == "cases"
    assert "Uploaded CSV" in data["source_b_label"]
    assert len(data["variables"]) == 1
    assert data["variables"][0]["overlap_periods"] == 6


def test_compare_sources_upload_rejects_upload_as_source_a():
    req_json = json.dumps({
        "region": "Thailand",
        "disease": "dengue",
        "start_date": "2020-01-01",
        "end_date": "2020-06-30",
        "aggregation": "native",
        "compare_kind": "cases",
        "case_data_source": "custom_upload",
        "alternative_case_data_source": "custom_upload",
    })
    csv_data = b"date,cases\n2020-01-01,500\n"
    resp = client.post(
        "/api/compare-sources/upload",
        data={"request": req_json},
        files={"file": ("my_cases.csv", csv_data, "text/csv")},
    )
    assert resp.status_code == 400
    assert "baseline source A is an uploaded file" in resp.json()["detail"]


def test_compare_sources_upload_rejects_oversized_file():
    req_json = json.dumps({
        "region": "Thailand",
        "disease": "dengue",
        "start_date": "2020-01-01",
        "end_date": "2020-06-30",
        "aggregation": "native",
        "compare_kind": "cases",
        "case_data_source": "builtin",
        "alternative_case_data_source": "custom_upload",
    })
    # Over 10 MB
    huge_data = b"x" * (10 * 1024 * 1024 + 10)
    resp = client.post(
        "/api/compare-sources/upload",
        data={"request": req_json},
        files={"file": ("large.csv", huge_data, "text/csv")},
    )
    assert resp.status_code == 413
