"""FastAPI application entry point for the Climate-Health ETL demo backend.

Exposes:
  - GET  /api/health            liveness check
  - GET  /api/options           diseases/regions/sources the frontend can offer
  - POST /api/integrate         run the pipeline for a JSON request
  - POST /api/integrate/upload  run the pipeline using a user-uploaded case-data file

Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis)
"""

from datetime import date
from functools import lru_cache
from pathlib import Path

import requests
from fastapi.concurrency import run_in_threadpool
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import (
    AGGREGATIONS,
    CASE_DATA_SOURCES,
    CLIMATE_SOURCE_REGIONS,
    CLIMATE_SOURCES,
    DISEASE_REGION_COVERAGE,
    DISEASES,
    DISEASES_WITH_DATA,
    POPULATION_SOURCES,
    REGIONAL_CASE_DATA_SOURCES,
    REGIONAL_POPULATION_SOURCES,
    REGIONS,
    SYSTEM_VERSION,
    TMD_API_UID,
    TMD_API_UKEY,
)
from pydantic import BaseModel

from app.models import (
    Admin1Unit,
    ChatRequest,
    ChatResponse,
    DataCoverage,
    DataTransformationAudit,
    DiscoveredSource,
    IntegrationRequest,
    IntegrationResponse,
    ParsedRequest,
    StatisticalSummary,
    SourceComparisonRequest,
    SourceComparisonResponse,
)
from app.services import cache
from app.services.case_data import get_admin1_units
from app.services.chat import process_chat
from app.services.source_comparison import compare_sources
from app.services.climate import admin1_climate_meta
from app.services.etl import admin1_case_range, run_integration
from app.services.llm import (
    explain_data_transformation,
    explain_pipeline,
    is_llm_available,
    parse_request,
)
from app.services.literature_extractor import (
    LiteratureExtractionResult,
    extract_literature_data,
    extract_text_from_pdf_bytes,
    fetch_url_content,
)
from app.services.population import search_population_sources
from app.services.source_discovery import search_case_sources
from app.services.tmd import ConfigurationError

_MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB — a case-count CSV has no business being larger

app = FastAPI(title="LLM-Driven Climate-Health ETL Platform (demo)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_no_cache_headers(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path == "/" or path.endswith((".html", ".js", ".json")):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


@app.get("/api/health")
def health():
    return {"status": "ok"}


@lru_cache(maxsize=1)
def _admin1_coverage() -> dict[str, list[str]]:
    """Region name -> [first, last] month of its bundled province case file."""
    coverage: dict[str, list[str]] = {}
    for name, info in REGIONS.items():
        if info.get("iso3") in REGIONAL_CASE_DATA_SOURCES:
            span = admin1_case_range(info["iso3"])
            if span:
                coverage[name] = list(span)
    return coverage


@app.get("/api/options")
def options():
    """Describe what this validation-scope demo currently supports, so the
    frontend can populate its dropdowns without hardcoding anything."""
    return {
        "diseases": {
            key: {
                "label": meta.label,
                "native_resolution": meta.native_resolution,
                "regions": sorted(DISEASES_WITH_DATA.get(key, set())),
                # Per-region (earliest, latest) period actually present in
                # the builtin file — a region can have data at all while
                # only covering a narrow recent window (e.g. Italy/France
                # dengue is 2024-2025 only, a real 2024 local outbreak, not
                # decades of history), so the frontend can warn before a
                # query whose date range can't overlap any real case data.
                "region_coverage": {
                    region: list(span)
                    for region, span in DISEASE_REGION_COVERAGE.get(key, {}).items()
                },
                # Same, for the bundled province (Admin1) files, which cover a
                # different window than the national series; only dengue has
                # province data.
                "admin1_coverage": _admin1_coverage() if key == "dengue" else {},
            }
            for key, meta in DISEASES.items()
        },
        "regions": {
            name: {"label": info["label"], "lat": info["lat"], "lon": info["lon"]}
            for name, info in REGIONS.items()
        },
        "variables": ["temperature", "precipitation", "temperature_min", "temperature_max"],
        "scenarios": ["historical"],
        "aggregations": AGGREGATIONS,
        "climate_sources": CLIMATE_SOURCES,
        "climate_source_regions": {
            source: sorted(regions) for source, regions in CLIMATE_SOURCE_REGIONS.items()
        },
        "case_data_sources": CASE_DATA_SOURCES,
        "population_sources": POPULATION_SOURCES,
        "tmd_configured": bool(TMD_API_UID and TMD_API_UKEY),
    }


@app.get("/api/admin1-units", response_model=list[Admin1Unit])
def admin1_units_endpoint(region: str):
    """Returns the sorted list of Admin1 provinces available in the bundled
    regional integration output for `region` (offline, no network)."""
    if region not in REGIONS:
        raise HTTPException(400, f"Region '{region}' is not available in this demo yet.")
    iso3 = REGIONS[region]["iso3"]
    if iso3 not in REGIONAL_CASE_DATA_SOURCES:
        supported = ", ".join(sorted(REGIONAL_CASE_DATA_SOURCES.keys()))
        raise HTTPException(
            400,
            f"Admin1 regional data are only available for {supported}; got {region} ({iso3}).",
        )
    return get_admin1_units(iso3)


class ParseRequestBody(BaseModel):
    text: str


@app.post("/api/parse-request", response_model=ParsedRequest)
def parse_request_endpoint(body: ParseRequestBody):
    """Turns a free-text description into a best-effort request plan the
    frontend uses to prefill the form — it never runs the pipeline itself,
    so a bad guess only costs a review, not a bad run."""
    if not is_llm_available():
        raise HTTPException(
            503,
            "AI-assisted parsing needs an API key configured on the server "
            "— fill the form in below instead.",
        )
    try:
        return parse_request(
            body.text,
            diseases={key: meta.label for key, meta in DISEASES.items()},
            regions=list(REGIONS.keys()),
            variables=["temperature", "precipitation", "temperature_min", "temperature_max"],
            aggregations=AGGREGATIONS,
            climate_sources=list(CLIMATE_SOURCES.keys()),
        )
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc


@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(body: ChatRequest):
    """Conversational endpoint for the Climate-Health Copilot assistant.
    Features multilingual response (replies in the user's language),
    domain expertise, UI context awareness, and safe form actions."""
    return process_chat(body)


@app.post("/api/extract-literature", response_model=LiteratureExtractionResult)
async def extract_literature_endpoint(
    file: UploadFile | None = File(None),
    url: str | None = Form(None),
):
    """Analyzes an uploaded scientific PDF/document or literature URL and extracts structured
    study metadata (title, authors, year, journal, abstract, climate-health relevance)."""
    text_content = ""
    pdf_meta: dict[str, Any] = {}
    filename = file.filename if file else None

    if file:
        content = await file.read()
        if len(content) > 20 * 1024 * 1024:
            raise HTTPException(413, "Uploaded literature file exceeds 20 MB limit.")
        if file.filename and file.filename.lower().endswith(".pdf"):
            text_content, pdf_meta = extract_text_from_pdf_bytes(content)
        else:
            try:
                text_content = content.decode("utf-8")
            except UnicodeDecodeError:
                text_content = content.decode("latin-1", errors="ignore")
    elif url and url.strip():
        try:
            _, text_content, raw_bytes = fetch_url_content(url.strip())
            if raw_bytes:
                _, pdf_meta = extract_text_from_pdf_bytes(raw_bytes)
        except Exception as exc:
            raise HTTPException(400, f"Failed to retrieve literature from URL: {exc}")
    else:
        raise HTTPException(400, "Either a file or a URL must be provided for literature extraction.")

    if not text_content.strip():
        raise HTTPException(400, "Could not extract readable text from the provided document.")

    return extract_literature_data(
        text=text_content,
        pdf_meta=pdf_meta,
        url=url,
        filename=filename,
    )


@app.get("/api/search-case-sources", response_model=list[DiscoveredSource])
def search_case_sources_endpoint(disease: str, region: str):
    """Searches WHO GHO and HDX for real, citable case-data sources for the
    given disease/region, so the user can pick one instead of being stuck
    with the single hardcoded built-in source. Best-effort: if both
    upstream APIs fail, this returns an empty list rather than an error —
    the user can still fall back to a custom URL/upload."""
    if disease not in DISEASES:
        raise HTTPException(400, f"Disease '{disease}' is not supported.")
    if region not in REGIONS:
        raise HTTPException(400, f"Region '{region}' is not available in this demo yet.")
    return search_case_sources(DISEASES[disease].label, region)


@app.get("/api/search-population-sources", response_model=list[DiscoveredSource])
def search_population_sources_endpoint(region: str, query: str = ""):
    """Searches official World Bank demographic indicators and HDX demographic
    datasets for the given region and search query."""
    if region not in REGIONS:
        raise HTTPException(400, f"Region '{region}' is not available in this demo yet.")
    return search_population_sources(REGIONS[region]["label"], query)


def _validate_common(req: IntegrationRequest | SourceComparisonRequest) -> None:
    if req.region not in REGIONS:
        raise HTTPException(400, f"Region '{req.region}' is not available in this demo yet.")
    if req.disease not in DISEASES:
        raise HTTPException(400, f"Disease '{req.disease}' is not supported.")
    if req.start_date >= req.end_date:
        raise HTTPException(400, "start_date must be before end_date.")
    if req.end_date > date.today():
        raise HTTPException(
            400,
            "end_date can't be in the future — climate archives only cover "
            "dates up to today.",
        )
    allowed_regions = CLIMATE_SOURCE_REGIONS.get(req.climate_source)
    if allowed_regions is not None and req.region not in allowed_regions:
        raise HTTPException(
            400,
            f"Climate source '{req.climate_source}' only covers "
            f"{', '.join(sorted(allowed_regions))} — choose a different source or region.",
        )


def _validate_admin1_request(req: IntegrationRequest) -> None:
    if req.disease != "dengue":
        raise HTTPException(400, "Admin1 spatial_level currently supports disease='dengue' only.")
    iso3 = REGIONS[req.region]["iso3"]
    if iso3 not in REGIONAL_CASE_DATA_SOURCES:
        supported = ", ".join(sorted(REGIONAL_CASE_DATA_SOURCES.keys()))
        raise HTTPException(
            400,
            f"Admin1 regional data are only available for {supported}; got {req.region} ({iso3}).",
        )
    if req.case_data_source != "builtin":
        raise HTTPException(400, "Admin1 spatial_level requires case_data_source='builtin'.")
    if req.climate_source != "open-meteo-era5":
        raise HTTPException(400, "Admin1 spatial_level requires climate_source='open-meteo-era5'.")
    if req.aggregation != "native":
        raise HTTPException(400, "Admin1 spatial_level requires aggregation='native' (monthly).")
    if req.admin1_codes:
        if iso3 == "THA" and "TH38" in req.admin1_codes:
            raise HTTPException(
                400,
                "Bueng Kan (TH38) is merged into Nong Khai (TH43) following Suttirat et al. (2026, p. 5); select TH43 instead.",
            )
        valid_codes = {u["admin1_pcode"] for u in get_admin1_units(iso3)}
        unknown = [c for c in req.admin1_codes if c not in valid_codes]
        if unknown:
            raise HTTPException(
                400,
                f"Unknown admin1_codes for {req.region} ({iso3}): {', '.join(unknown)}.",
            )


def _validate_for_builtin_source(req: IntegrationRequest) -> None:
    _validate_common(req)
    if req.spatial_level == "admin1":
        _validate_admin1_request(req)
    elif req.admin1_codes:
        raise HTTPException(400, "admin1_codes can only be used when spatial_level='admin1'.")
    supported_regions = DISEASES_WITH_DATA.get(req.disease, set())
    # The national built-in series is irrelevant in admin1 mode, which has its
    # own bundled files (checked above); Laos and El Salvador have Admin1
    # data but no national dengue series and were wrongly rejected here.
    if (
        req.case_data_source == "builtin"
        and req.spatial_level != "admin1"
        and req.region not in supported_regions
    ):
        raise HTTPException(
            400,
            f"No built-in case-surveillance data source is wired up for "
            f"disease='{req.disease}' in region='{req.region}'. Choose a "
            f"custom source instead, or pick one of the supported regions.",
        )
    if req.case_data_source == "custom_url" and not req.custom_source_url:
        raise HTTPException(
            400, "custom_source_url is required when case_data_source='custom_url'."
        )
    if req.case_data_source == "who_gho" and not req.who_indicator_code:
        raise HTTPException(
            400,
            "who_indicator_code is required when case_data_source='who_gho' — "
            "call GET /api/search-case-sources first to pick one.",
        )
    if req.population_source == "custom_url" and not req.custom_population_url:
        raise HTTPException(
            400, "custom_population_url is required when population_source='custom_url'."
        )
    if req.population_source == "worldbank_indicator" and not req.population_indicator_code:
        raise HTTPException(
            400,
            "population_indicator_code is required when population_source='worldbank_indicator' — "
            "call GET /api/search-population-sources first to pick one.",
        )


def _run_integration_or_502(*args, **kwargs):
    """Thin wrapper around `run_integration` that turns a known, expected
    upstream failure (e.g. TMD credentials not configured, a custom source
    with unrecognized columns, a dead/unreachable custom URL, a climate API
    rejecting the request) into a clear error response instead of an opaque
    500 — the same honest-failure principle already used for
    /api/parse-request."""
    try:
        return run_integration(*args, **kwargs)
    except ConfigurationError as exc:
        raise HTTPException(503, str(exc)) from exc
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(502, str(exc)) from exc
    except requests.exceptions.RequestException as exc:
        raise HTTPException(502, f"Could not reach an upstream data source: {exc}") from exc


def _build_licenses(req: IntegrationRequest) -> list[str]:
    """Licence / terms of use of every source in this dataset, in the same
    order as `sources` (climate, case counts, population). Exported with the
    data so a reuser knows under which conditions it may be shared (FR-25;
    Clarke et al. 2024, p. 12)."""
    if req.spatial_level == "admin1":
        iso3 = REGIONS[req.region]["iso3"]
        reg_meta = REGIONAL_CASE_DATA_SOURCES[iso3]
        licenses = [
            f"Climate data: {CLIMATE_SOURCES['open-meteo-era5']['license']}",
            f"Case counts: {reg_meta['case_license']}",
            f"Administrative boundaries: {reg_meta['boundary_license']}",
        ]
        if iso3 in REGIONAL_POPULATION_SOURCES:
            licenses.append(f"Province population: {REGIONAL_POPULATION_SOURCES[iso3]['license']}")
        return licenses
    if req.case_data_source == "builtin":
        case_license = DISEASES[req.disease].license
    else:
        case_license = CASE_DATA_SOURCES[req.case_data_source]["license"]
    return [
        f"Climate data: {CLIMATE_SOURCES[req.climate_source]['license']}",
        f"Case counts: {case_license}",
        f"Demographics & Population: {POPULATION_SOURCES[req.population_source]['license']}",
    ]


def _build_response(
    req: IntegrationRequest,
    steps: list[str],
    records,
    resolution: str,
    cached: bool,
    last_verified: str,
    uploaded_file_name: str | None = None,
    climate_uploaded_file_name: str | None = None,
    population_uploaded_file_name: str | None = None,
    transformation_audit: DataTransformationAudit | None = None,
    statistical_summary: StatisticalSummary | None = None,
    data_coverage: list[DataCoverage] | None = None,
) -> IntegrationResponse:
    explanation, explanation_source = explain_pipeline(
        req.disease, req.region, steps, records, statistical_summary=statistical_summary
    )

    if req.case_data_source == "builtin":
        case_source_citation = f"Case counts: {DISEASES[req.disease].citation}"
    elif req.case_data_source == "who_gho":
        indicator_desc = req.who_indicator_name or req.who_indicator_code
        case_source_citation = (
            f"Case counts: WHO Global Health Observatory, indicator "
            f"{req.who_indicator_code} — {indicator_desc} (ghoapi.azureedge.net)"
        )
    elif req.case_data_source == "custom_url":
        case_source_citation = f"Case counts: user-provided CSV at {req.custom_source_url}"
    else:
        case_source_citation = f"Case counts: user-uploaded file '{uploaded_file_name}'"

    if req.climate_source == "custom_upload":
        climate_name = climate_uploaded_file_name or uploaded_file_name or "uploaded_weather.csv"
        climate_citation = f"Climate data: user-uploaded meteorological CSV file '{climate_name}'"
    else:
        climate_citation = f"Climate data: {CLIMATE_SOURCES[req.climate_source]['citation']}"

    if req.population_source == "custom_upload":
        pop_file_display = population_uploaded_file_name or uploaded_file_name or "population.csv"
        pop_citation = f"User-uploaded demographic file '{pop_file_display}'"
    elif req.population_source == "custom_url":
        pop_citation = f"User-provided demographic URL: {req.custom_population_url}"
    elif req.population_source == "worldbank_indicator":
        ind_desc = req.population_indicator_name or req.population_indicator_code
        pop_citation = (
            f"World Bank Open Data, indicator {req.population_indicator_code} — {ind_desc} (api.worldbank.org)"
        )
    else:
        pop_source = POPULATION_SOURCES.get(req.population_source, {})
        pop_citation = pop_source.get(
            "citation",
            "World Bank Group (2024), World Development Indicators: Population, total (SP.POP.TOTL)",
        )
    if req.spatial_level == "admin1":
        iso3 = REGIONS[req.region]["iso3"]
        reg_meta = REGIONAL_CASE_DATA_SOURCES[iso3]
        climate_retrieved = admin1_climate_meta(iso3).get("retrieved_date")
        climate_note = f" (bundled file, retrieved {climate_retrieved})" if climate_retrieved else " (bundled file)"
        sources = [
            f"Climate data (one representative point per province){climate_note}: {CLIMATE_SOURCES['open-meteo-era5']['citation']}",
            f"Case counts: {reg_meta['case_source_label']} — {reg_meta['case_citation']}",
            f"Administrative boundaries: {reg_meta['boundary_source_label']} — {reg_meta['boundary_citation']}",
        ]
        if iso3 in REGIONAL_POPULATION_SOURCES:
            pop_retrieved = REGIONAL_POPULATION_SOURCES[iso3].get("retrieved_date")
            pop_note = f"; retrieved {pop_retrieved}" if pop_retrieved else ""
            sources.append(f"Province population: {REGIONAL_POPULATION_SOURCES[iso3]['citation']}{pop_note}")
    else:
        sources = [
            climate_citation,
            case_source_citation,
            f"Demographics & Population: {pop_citation}",
        ]
    return IntegrationResponse(
        request_echo=req,
        resolution=resolution,
        steps=steps,
        explanation=explanation,
        explanation_source=explanation_source,
        data=records,
        sources=sources,
        licenses=_build_licenses(req),
        system_version=SYSTEM_VERSION,
        cached=cached,
        last_verified=last_verified,
        transformation_audit=transformation_audit,
        statistical_summary=statistical_summary,
        data_coverage=data_coverage or [],
    )


@app.post("/api/integrate", response_model=IntegrationResponse)
def integrate(req: IntegrationRequest):
    if req.case_data_source == "custom_upload" or req.population_source == "custom_upload":
        raise HTTPException(
            400, "Use POST /api/integrate/upload (multipart) for the custom_upload source."
        )
    _validate_for_builtin_source(req)

    cache_key = cache.make_key(
        disease=req.disease,
        region=req.region,
        variables=tuple(sorted(req.variables)),
        start_date=str(req.start_date),
        end_date=str(req.end_date),
        aggregation=req.aggregation,
        climate_source=req.climate_source,
        case_data_source=req.case_data_source,
        population_source=req.population_source,
        custom_source_url=req.custom_source_url,
        who_indicator_code=req.who_indicator_code,
        custom_population_url=req.custom_population_url,
        population_indicator_code=req.population_indicator_code,
        lag_periods=tuple(sorted(req.lag_periods)),
        case_lag_periods=tuple(sorted(req.case_lag_periods)),
        climate_moving_average=tuple(sorted(req.climate_moving_average)),
        spatial_level=req.spatial_level,
        admin1_codes=tuple(req.admin1_codes or []),
    )
    hit = cache.get(cache_key)
    if hit is not None:
        cached_audit = (
            DataTransformationAudit(**hit["transformation_audit"])
            if hit.get("transformation_audit")
            else None
        )
        cached_stats = (
            StatisticalSummary(**hit["statistical_summary"])
            if hit.get("statistical_summary")
            else None
        )
        cached_coverage = (
            [DataCoverage(**c) for c in hit["data_coverage"]]
            if hit.get("data_coverage")
            else []
        )
        return _build_response(
            req,
            hit["steps"],
            hit["records"],
            hit["resolution"],
            True,
            hit["last_verified"],
            transformation_audit=cached_audit,
            statistical_summary=cached_stats,
            data_coverage=cached_coverage,
        )

    steps, records, resolution, audit_data, stat_summary, coverage_data = _run_integration_or_502(
        req.disease,
        req.region,
        req.variables,
        req.start_date,
        req.end_date,
        aggregation=req.aggregation,
        climate_source=req.climate_source,
        case_data_source=req.case_data_source,
        population_source=req.population_source,
        custom_source_url=req.custom_source_url,
        who_indicator_code=req.who_indicator_code,
        who_indicator_name=req.who_indicator_name,
        custom_population_url=req.custom_population_url,
        population_indicator_code=req.population_indicator_code,
        population_indicator_name=req.population_indicator_name,
        lag_periods=req.lag_periods,
        case_lag_periods=req.case_lag_periods,
        climate_moving_average=req.climate_moving_average,
        spatial_level=req.spatial_level,
        admin1_codes=req.admin1_codes,
    )
    transformation_audit = None
    if audit_data:
        human_explanation = explain_data_transformation(audit_data, req.disease, req.region)
        transformation_audit = DataTransformationAudit(
            original_columns=audit_data.get("original_columns", []),
            selected_date_column=audit_data.get("selected_date_column"),
            selected_value_column=audit_data.get("selected_value_column"),
            total_rows_received=audit_data.get("total_rows_received", 0),
            valid_rows_retained=audit_data.get("valid_rows_retained", 0),
            dropped_rows_count=audit_data.get("dropped_rows_count", 0),
            transformations_applied=audit_data.get("transformations_applied", []),
            human_explanation=human_explanation,
        )

    last_verified = cache.now_iso()
    cache.set(
        cache_key,
        {
            "steps": steps,
            "records": records,
            "resolution": resolution,
            "last_verified": last_verified,
            "transformation_audit": (
                transformation_audit.model_dump() if transformation_audit else None
            ),
            "statistical_summary": (
                stat_summary.model_dump() if stat_summary else None
            ),
            "data_coverage": [c.model_dump() for c in coverage_data],
        },
    )
    return _build_response(
        req,
        steps,
        records,
        resolution,
        False,
        last_verified,
        transformation_audit=transformation_audit,
        statistical_summary=stat_summary,
        data_coverage=coverage_data,
    )


@app.post("/api/integrate/upload", response_model=IntegrationResponse)
async def integrate_with_upload(
    disease: str = Form(...),
    region: str = Form(...),
    variables: str = Form(...),
    start_date: str = Form(...),
    end_date: str = Form(...),
    aggregation: str = Form("native"),
    climate_source: str = Form("open-meteo-era5"),
    case_data_source: str = Form("custom_upload"),
    population_source: str = Form("worldbank"),
    custom_population_url: str | None = Form(None),
    population_indicator_code: str | None = Form(None),
    population_indicator_name: str | None = Form(None),
    file: UploadFile | None = File(None),
    climate_file: UploadFile | None = File(None),
    population_file: UploadFile | None = File(None),
    lag_periods: str = Form(""),
    case_lag_periods: str = Form(""),
    climate_moving_average: str = Form(""),
):
    """Same pipeline as /api/integrate, but data series (case counts, climate observations,
    and/or population demographics) can come from user-uploaded CSV files or custom URLs."""
    if not file and not climate_file and not population_file and case_data_source != "builtin":
        raise HTTPException(
            400, "At least one CSV file or valid source configuration must be provided."
        )

    actual_case_source = case_data_source
    if file and actual_case_source == "builtin":
        actual_case_source = "custom_upload"

    actual_pop_source = population_source
    if population_file and actual_pop_source in ("worldbank", "un_wpp"):
        actual_pop_source = "custom_upload"

    parsed_lags: list[int] = []
    if lag_periods.strip():
        try:
            parsed_lags = [int(p.strip()) for p in lag_periods.split(",") if p.strip()]
        except ValueError:
            raise HTTPException(400, "lag_periods must be a comma-separated list of integers.")

    parsed_case_lags: list[int] = []
    if case_lag_periods.strip():
        try:
            parsed_case_lags = [int(p.strip()) for p in case_lag_periods.split(",") if p.strip()]
        except ValueError:
            raise HTTPException(400, "case_lag_periods must be a comma-separated list of integers.")

    parsed_climate_ma: list[int] = []
    if climate_moving_average.strip():
        try:
            parsed_climate_ma = [
                int(p.strip()) for p in climate_moving_average.split(",") if p.strip()
            ]
        except ValueError:
            raise HTTPException(
                400, "climate_moving_average must be a comma-separated list of integers."
            )

    req = IntegrationRequest(
        disease=disease,
        region=region,
        variables=variables.split(","),
        start_date=start_date,
        end_date=end_date,
        aggregation=aggregation,
        climate_source=climate_source,
        case_data_source=actual_case_source,
        population_source=actual_pop_source,
        custom_population_url=custom_population_url,
        population_indicator_code=population_indicator_code,
        population_indicator_name=population_indicator_name,
        lag_periods=parsed_lags,
        case_lag_periods=parsed_case_lags,
        climate_moving_average=parsed_climate_ma,
    )
    _validate_common(req)

    content: bytes | None = None
    uploaded_file_name: str | None = None
    if file:
        content = await file.read()
        uploaded_file_name = file.filename
        if len(content) > _MAX_UPLOAD_BYTES:
            raise HTTPException(
                413, f"Uploaded file exceeds the {_MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit."
            )

    climate_content: bytes | None = None
    climate_file_name: str | None = None
    if climate_file:
        climate_content = await climate_file.read()
        climate_file_name = climate_file.filename
        if len(climate_content) > _MAX_UPLOAD_BYTES:
            raise HTTPException(
                413, f"Uploaded climate file exceeds the {_MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit."
            )
    elif climate_source == "custom_upload" and content:
        climate_content = content
        climate_file_name = uploaded_file_name

    pop_content: bytes | None = None
    pop_file_name: str | None = None
    if population_file:
        pop_content = await population_file.read()
        pop_file_name = population_file.filename
        if len(pop_content) > _MAX_UPLOAD_BYTES:
            raise HTTPException(
                413, f"Uploaded population file exceeds the {_MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit."
            )

    steps, records, resolution, audit_data, stat_summary, coverage_data = _run_integration_or_502(
        req.disease,
        req.region,
        req.variables,
        req.start_date,
        req.end_date,
        aggregation=req.aggregation,
        climate_source=req.climate_source,
        case_data_source=req.case_data_source,
        population_source=req.population_source,
        upload_content=content,
        climate_upload_content=climate_content,
        custom_population_url=req.custom_population_url,
        population_upload_content=pop_content,
        population_indicator_code=req.population_indicator_code,
        population_indicator_name=req.population_indicator_name,
        lag_periods=req.lag_periods,
        case_lag_periods=req.case_lag_periods,
        climate_moving_average=req.climate_moving_average,
        spatial_level=req.spatial_level,
        admin1_codes=req.admin1_codes,
    )
    transformation_audit = None
    if audit_data:
        human_explanation = explain_data_transformation(audit_data, req.disease, req.region)
        transformation_audit = DataTransformationAudit(
            original_columns=audit_data.get("original_columns", []),
            selected_date_column=audit_data.get("selected_date_column"),
            selected_value_column=audit_data.get("selected_value_column"),
            total_rows_received=audit_data.get("total_rows_received", 0),
            valid_rows_retained=audit_data.get("valid_rows_retained", 0),
            dropped_rows_count=audit_data.get("dropped_rows_count", 0),
            transformations_applied=audit_data.get("transformations_applied", []),
            human_explanation=human_explanation,
        )

    return _build_response(
        req,
        steps,
        records,
        resolution,
        False,
        cache.now_iso(),
        uploaded_file_name=uploaded_file_name,
        climate_uploaded_file_name=climate_file_name,
        population_uploaded_file_name=pop_file_name,
        transformation_audit=transformation_audit,
        statistical_summary=stat_summary,
        data_coverage=coverage_data,
    )


@app.post("/api/compare-sources", response_model=SourceComparisonResponse)
def compare_data_sources(req: SourceComparisonRequest):
    """Compares two data sources over their temporal overlap (FR-27, A19).
    Never mutates the main dataset or cache."""
    _validate_common(req)
    # Uploaded files are not stored on the server, so a comparison cannot
    # re-run an integration that used one; say so instead of failing with 502.
    uploaded = [
        name for name, value in (
            ("climate", req.climate_source),
            ("case", req.case_data_source),
            ("population", req.population_source),
        )
        if value == "custom_upload"
    ]
    if uploaded:
        raise HTTPException(
            400,
            "Source comparison is not available for uploaded files "
            f"({', '.join(uploaded)} data): uploads are not stored on the server.",
        )
    try:
        return compare_sources(req)
    except ConfigurationError as exc:
        raise HTTPException(503, str(exc)) from exc
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(502, str(exc)) from exc
    except requests.exceptions.RequestException as exc:
        raise HTTPException(502, f"Could not reach an upstream data source: {exc}") from exc


@app.post("/api/compare-sources/upload", response_model=SourceComparisonResponse)
async def compare_data_sources_upload(
    request: str = Form(...),
    file: UploadFile = File(...),
):
    """Compares Source A against an uploaded Source B CSV (cases or climate) (FR-27 / Task F2).
    File is used only for this comparison in memory and not stored on disk.
    If Source A was an upload, returns 400."""
    try:
        req = SourceComparisonRequest.model_validate_json(request)
    except Exception as exc:
        raise HTTPException(400, f"Invalid comparison request JSON: {exc}")

    _validate_common(req)

    # If source A was an upload, keep the clear 400
    uploaded_a = [
        name for name, value in (
            ("climate", req.climate_source),
            ("case", req.case_data_source),
            ("population", req.population_source),
        )
        if value == "custom_upload"
    ]
    if uploaded_a:
        raise HTTPException(
            400,
            "Source comparison is not available when baseline source A is an uploaded file "
            f"({', '.join(uploaded_a)} data): uploads are not stored on the server.",
        )

    content = await file.read()
    if len(content) > _MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Uploaded CSV file exceeds the 10 MB limit.")

    try:
        # compare_sources is blocking (HTTP calls, pandas); run it in the
        # thread pool so this async endpoint does not stall the event loop.
        return await run_in_threadpool(compare_sources, req, upload_file_b_bytes=content)
    except ConfigurationError as exc:
        raise HTTPException(503, str(exc)) from exc
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(502, str(exc)) from exc
    except requests.exceptions.RequestException as exc:
        raise HTTPException(502, f"Could not reach an upstream data source: {exc}") from exc


# Serve the built Flutter web app (if present) so a single deployed
# container or local server can host both the API and the frontend on one URL.
_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
if _STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=_STATIC_DIR, html=True), name="static")
