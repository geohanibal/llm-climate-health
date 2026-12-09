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
    # Province population (Task L-THA): present, incidence uses the country formula
    assert th10_jan["population"] is not None and th10_jan["population"] > 0
    assert th10_jan["incidence_rate_per_100k"] == round(
        th10_jan["case_count"] / th10_jan["population"] * 100000.0, 3
    )
    assert any(s.startswith("Province population:") for s in body["sources"])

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


def test_admin1_units_thailand_and_unsupported_region(client):
    resp = client.get("/api/admin1-units", params={"region": "Thailand"})
    assert resp.status_code == 200
    units = resp.json()
    assert len(units) == 76
    pcodes = {u["admin1_pcode"] for u in units}
    assert "TH38" not in pcodes
    assert {"admin1_pcode": "TH10", "admin1_name": "Bangkok"} in units
    names = [u["admin1_name"] for u in units]
    assert names == sorted(names)

    bad = client.get("/api/admin1-units", params={"region": "Brazil"})
    assert bad.status_code == 400


def test_integrate_admin1_selected_provinces_matches_all_provinces(client):
    base_payload = {
        "disease": "dengue",
        "region": "Thailand",
        "variables": ["temperature"],
        "start_date": "2010-01-01",
        "end_date": "2010-12-31",
        "aggregation": "native",
        "climate_source": "open-meteo-era5",
        "case_data_source": "builtin",
        "spatial_level": "admin1",
        "lag_periods": [1],
    }
    all_resp = client.post("/api/integrate", json=base_payload)
    assert all_resp.status_code == 200
    all_rows = {
        (r["admin1_pcode"], r["period"]): r for r in all_resp.json()["data"]
    }

    sel_resp = client.post(
        "/api/integrate",
        json={**base_payload, "admin1_codes": ["TH50", "TH10", "TH50"]},
    )
    assert sel_resp.status_code == 200
    sel_body = sel_resp.json()
    assert sel_body["request_echo"]["admin1_codes"] == ["TH10", "TH50"]
    sel_rows = sel_body["data"]
    assert len(sel_rows) == 24
    assert {r["admin1_pcode"] for r in sel_rows} == {"TH10", "TH50"}
    for row in sel_rows:
        assert row == all_rows[(row["admin1_pcode"], row["period"])]
    assert any(
        s.startswith("Selected provinces: 2 of 76 (") for s in sel_body["steps"]
    )


def test_integrate_admin1_codes_validation(client):
    base = {
        "disease": "dengue",
        "region": "Thailand",
        "variables": ["temperature"],
        "start_date": "2010-01-01",
        "end_date": "2010-12-31",
        "aggregation": "native",
        "climate_source": "open-meteo-era5",
        "case_data_source": "builtin",
        "spatial_level": "admin1",
    }

    # Unknown code -> 400 listing the unknown code
    r_unknown = client.post("/api/integrate", json={**base, "admin1_codes": ["TH99"]})
    assert r_unknown.status_code == 400
    assert "TH99" in r_unknown.json()["detail"]

    # TH38 -> 400 with Bueng Kan merged message
    r_th38 = client.post("/api/integrate", json={**base, "admin1_codes": ["TH38"]})
    assert r_th38.status_code == 400
    detail = r_th38.json()["detail"]
    assert "Bueng Kan" in detail and "TH43" in detail

    # admin1_codes with spatial_level="country" -> 400
    r_country = client.post(
        "/api/integrate",
        json={**base, "spatial_level": "country", "admin1_codes": ["TH10"]},
    )
    assert r_country.status_code == 400

    # Empty list behaves identically to omitted (all 76 provinces)
    r_empty = client.post("/api/integrate", json={**base, "admin1_codes": []})
    assert r_empty.status_code == 200
    assert len(r_empty.json()["data"]) == 76 * 12


# --- Task L-THA: province population (Thailand only) -----------------------

ADMIN1_BASE = {
    "disease": "dengue",
    "variables": ["temperature"],
    "aggregation": "native",
    "climate_source": "open-meteo-era5",
    "case_data_source": "builtin",
    "spatial_level": "admin1",
}


def _annual_population(pcode: str, year: int) -> float:
    import pandas as pd

    from app.config import DATA_DIR

    df = pd.read_csv(DATA_DIR / "population_annual_admin1_THA.csv")
    row = df[(df["admin1_pcode"] == pcode) & (df["year"] == year)]
    assert len(row) == 1
    return float(row.iloc[0]["population"])


def test_admin1_thailand_population_anchored_at_31_december(client):
    resp = client.post(
        "/api/integrate",
        json={
            **ADMIN1_BASE,
            "region": "Thailand",
            "start_date": "2012-01-01",
            "end_date": "2013-01-31",
            "admin1_codes": ["TH10", "TH43"],
        },
    )
    assert resp.status_code == 200
    rows = {(r["admin1_pcode"], r["period"]): r for r in resp.json()["data"]}
    assert len(rows) == 26
    months = [f"2012-{m:02d}" for m in range(1, 13)] + ["2013-01"]
    for pcode in ("TH10", "TH43"):
        # Registration counts refer to 31 December 2012; a month is represented
        # by its first day, so 2013-01 (one day later) carries that value.
        assert rows[(pcode, "2013-01")]["population"] == pytest.approx(
            _annual_population(pcode, 2012), rel=1e-3
        )
        for period in months:
            r = rows[(pcode, period)]
            assert r["population"] is not None
            if r["case_count"] is not None:
                assert r["incidence_rate_per_100k"] == round(
                    r["case_count"] / r["population"] * 100000.0, 3
                )


def test_admin1_thailand_missing_source_year_is_bridged_by_interpolation(client):
    """2010 is missing in the source (edition SYB-2011 not online): December 2010
    lies strictly between the 2009 and 2011 values, never a hand-filled number."""
    resp = client.post(
        "/api/integrate",
        json={
            **ADMIN1_BASE,
            "region": "Thailand",
            "start_date": "2010-12-01",
            "end_date": "2010-12-31",
            "admin1_codes": ["TH10"],
        },
    )
    assert resp.status_code == 200
    (row,) = resp.json()["data"]
    lo, hi = sorted([_annual_population("TH10", 2009), _annual_population("TH10", 2011)])
    assert lo < row["population"] < hi


def test_admin1_without_population_reports_not_provided_instead_of_gap(client):
    resp = client.post(
        "/api/integrate",
        json={
            **ADMIN1_BASE,
            "region": "Sri Lanka",
            "start_date": "2003-01-01",
            "end_date": "2003-12-31",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert all(r["population"] is None and r["incidence_rate_per_100k"] is None for r in body["data"])
    reasons = {c["column"]: c["reason"] for c in body["data_coverage"]}
    assert reasons["population"] == "not_provided_by_source"
    assert reasons["incidence_rate_per_100k"] == "not_provided_by_source"
    completeness = next(s for s in body["steps"] if s.startswith("Checked data completeness"))
    assert "population" not in completeness and "incidence" not in completeness
    assert not any(s.startswith("Province population:") for s in body["sources"])


def test_admin1_period_outside_bundled_data_shows_gaps_instead_of_error(client):
    """Regression: Sri Lanka's Admin1 files end in 2004. A request for 2010 made
    the loaders return empty tables whose month column is not datetime, and
    `.dt` raised (HTTP 500). Now every province-month is an empty row and the
    completeness check names the bundled range (1996-01..2004-12)."""
    resp = client.post(
        "/api/integrate",
        json={**ADMIN1_BASE, "region": "Sri Lanka", "start_date": "2010-01-01", "end_date": "2010-03-31"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["data"] and all(r["case_count"] is None for r in body["data"])
    case_cov = next(c for c in body["data_coverage"] if c["column"] == "case_count")
    assert case_cov["missing_percent"] == 100.0
    assert case_cov["reason"] == "outside_source_coverage"
    assert case_cov["available_range"] == {"start": "1996-01", "end": "2004-12"}


def test_admin1_months_after_bundled_data_are_reported_as_gaps(client):
    """Sergi's export (2026-12-08): request up to 2023-12, data end 2022-12.
    The 2023 months must appear as empty rows and as a gap, not be omitted
    while the completeness card says 'all requested periods have data'."""
    resp = client.post(
        "/api/integrate",
        json={
            **ADMIN1_BASE,
            "region": "Thailand",
            "start_date": "2022-07-01",
            "end_date": "2023-06-30",
            "admin1_codes": ["TH15"],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    rows = {r["period"]: r for r in body["data"]}
    assert len(rows) == 12
    assert rows["2022-12"]["case_count"] is not None
    assert rows["2023-01"]["case_count"] is None and rows["2023-01"]["admin1_name"] == "Ang Thong"
    case_cov = next(c for c in body["data_coverage"] if c["column"] == "case_count")
    assert case_cov["missing_count"] == 6
    assert case_cov["missing_ranges"] == [{"start": "2023-01", "end": "2023-06"}]
    assert case_cov["reason"] == "outside_source_coverage"
    assert not any(s == "Checked data completeness: all requested periods have data." for s in body["steps"])


def test_admin1_request_echo_does_not_claim_a_national_population_source(client):
    resp = client.post(
        "/api/integrate",
        json={**ADMIN1_BASE, "region": "Thailand", "start_date": "2015-01-01", "end_date": "2015-01-31",
              "admin1_codes": ["TH10"], "population_source": "worldbank"},
    )
    assert resp.status_code == 200
    assert resp.json()["request_echo"]["population_source"] == "admin1_bundled"

    country = client.post(
        "/api/integrate",
        json={**ADMIN1_BASE, "spatial_level": "country", "region": "Thailand",
              "start_date": "2015-01-01", "end_date": "2015-01-31", "population_source": "admin1_bundled"},
    )
    assert country.status_code == 422


@pytest.mark.parametrize("region,year", [("Laos", "2004"), ("El Salvador", "2005")])
def test_admin1_accepts_countries_without_national_dengue_series(client, region, year):
    """Regression: Laos and El Salvador have bundled Admin1 data but no national
    built-in dengue series; the country-level check used to reject them (400)."""
    resp = client.post(
        "/api/integrate",
        json={**ADMIN1_BASE, "region": region, "start_date": f"{year}-01-01", "end_date": f"{year}-03-31"},
    )
    assert resp.status_code == 200
    rows = resp.json()["data"]
    assert rows and any(r["case_count"] is not None for r in rows)


def test_admin1_gap_ranges_are_per_province_and_listed_once(client):
    """Two provinces missing the same months: one range, counted in
    province-months; a gap never spans from one province into the next."""
    resp = client.post(
        "/api/integrate",
        json={
            **ADMIN1_BASE,
            "region": "Thailand",
            "start_date": "2022-07-01",
            "end_date": "2023-06-30",
            "admin1_codes": ["TH15", "TH37"],
        },
    )
    body = resp.json()
    case_cov = next(c for c in body["data_coverage"] if c["column"] == "case_count")
    assert case_cov["missing_count"] == 12
    assert case_cov["missing_ranges"] == [{"start": "2023-01", "end": "2023-06"}]
    assert case_cov["first_available"] == "2022-07" and case_cov["last_available"] == "2022-12"
    step = next(s for s in body["steps"] if s.startswith("Checked data completeness"))
    assert "case_count missing for 12 of 24 province-months (2023-01 – 2023-06)" in step


def test_admin1_climate_gap_after_bundled_file_is_explained(client):
    """The bundled province climate file ends 2022-12; 2023 is a gap outside the
    source's range, not an 'unknown' gap (regression found in a manual run)."""
    resp = client.post(
        "/api/integrate",
        json={**ADMIN1_BASE, "region": "Thailand", "start_date": "2022-11-01",
              "end_date": "2023-02-28", "admin1_codes": ["TH10"]},
    )
    assert resp.status_code == 200
    body = resp.json()
    temp_cov = next(c for c in body["data_coverage"] if c["column"] == "temperature_mean_c")
    assert temp_cov["missing_ranges"] == [{"start": "2023-01", "end": "2023-02"}]
    assert temp_cov["reason"] == "outside_source_coverage"
    assert temp_cov["available_range"] == {"start": "2003-01", "end": "2022-12"}


def test_admin1_sources_carry_retrieval_dates(client):
    resp = client.post(
        "/api/integrate",
        json={**ADMIN1_BASE, "region": "Thailand", "start_date": "2015-01-01",
              "end_date": "2015-01-31", "admin1_codes": ["TH10"]},
    )
    sources = resp.json()["sources"]
    assert any(s.startswith("Climate data") and "retrieved 2026-12-06" in s for s in sources)
    assert any(s.startswith("Province population:") and "retrieved 2026-12-07" in s for s in sources)


def test_options_expose_province_case_coverage(client):
    """The form must show the province file's range in Admin1 mode, not the
    national series' range (Thailand: national 2009-2025, provinces to 2022)."""
    cov = client.get("/api/options").json()["diseases"]["dengue"]["admin1_coverage"]
    assert set(cov) == {"Thailand", "Laos", "Sri Lanka", "El Salvador"}
    assert cov["Thailand"][1] == "2022-12"
