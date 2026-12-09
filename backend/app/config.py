"""Application configuration: environment, regions, and data-source registry.

Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis)
"""

import json
from datetime import date
import os
import subprocess
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-lite-latest")

TMD_API_UID = os.environ.get("TMD_API_UID", "")
TMD_API_UKEY = os.environ.get("TMD_API_UKEY", "")


def _detect_system_version() -> str:
    """Version of this software that produced a dataset (FR-25, provenance).

    Order: APP_VERSION (set explicitly), RENDER_GIT_COMMIT (set by Render for
    every deploy; the Docker image has no git), then the short commit hash of
    a local git checkout. "unknown" is returned rather than a guess."""
    env_version = os.environ.get("APP_VERSION", "").strip()
    if env_version:
        return env_version
    render_commit = os.environ.get("RENDER_GIT_COMMIT", "").strip()
    if render_commit:
        return f"git-{render_commit[:7]}"
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            timeout=2,
            check=True,
        ).stdout.strip()
        return f"git-{commit}" if commit else "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


SYSTEM_VERSION = _detect_system_version()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

with open(DATA_DIR / "region_registry.json", encoding="utf-8") as f:
    _RAW_REGIONS = json.load(f)  # ISO3 -> {name, lat, lon}

# Every country the platform can fetch climate data for (climate reanalysis
# coverage is effectively global). Keyed by display name, since that is what
# the frontend shows/sends; each entry keeps its ISO3 code to join against
# disease-specific case-count files and the world-map GeoJSON.
REGIONS = {
    info["name"]: {
        "iso3": iso3,
        "lat": info["lat"],
        "lon": info["lon"],
        "label": info["name"],
    }
    for iso3, info in _RAW_REGIONS.items()
}
_ISO3_TO_NAME = {v["iso3"]: name for name, v in REGIONS.items()}


class DiseaseMeta:
    def __init__(
        self,
        key: str,
        label: str,
        native_resolution: str,
        data_file: str,
        value_col: str,
        citation: str,
        license: str,
    ):
        self.key = key
        self.label = label
        self.native_resolution = native_resolution  # "month" or "year"
        self.data_file = data_file
        self.value_col = value_col
        self.citation = citation
        # Licence/terms of use of the bundled data, shown in every export
        # (FR-25). Each value was checked on the provider's official page;
        # the check date is in the comment next to the entry.
        self.license = license


# WHO data terms (checked 2026-11-01, who.int/about/policies/publishing/
# data-policy/terms-and-conditions): no Creative Commons licence; use for
# public-health purposes, credit WHO, no commercial promotion, changes beyond
# minimal adaptation need WHO's written authorisation.
_WHO_DATA_TERMS = (
    "WHO data terms and conditions (public-health use, attribution to WHO; "
    "no commercial promotion; modifications need WHO authorisation)"
)


DISEASES: dict[str, DiseaseMeta] = {
    "dengue": DiseaseMeta(
        "dengue", "Dengue", "month", "dengue_monthly_by_iso3.csv", "dengue_total",
        "Clarke et al. (2024), Scientific Data — A global dataset of publicly "
        "available dengue case count data (OpenDengue, opendengue.org)",
        # Figshare record 10.6084/m9.figshare.24259573 (V1.3, 2025-05-27) and
        # opendengue.org: CC BY 4.0 (checked 2026-11-01). The 2024 paper
        # (Clarke et al., p. 12) named CC BY-SA for earlier releases; which
        # release the bundled file was built from is still open (A13).
        license=(
            "OpenDengue V1.3: CC BY 4.0 (figshare 10.6084/m9.figshare.24259573); "
            "earlier releases CC BY-SA; release of the bundled extract not yet confirmed"
        ),
    ),
    "malaria": DiseaseMeta(
        "malaria", "Malaria", "year", "malaria_annual_by_iso3.csv", "cases",
        "WHO Global Health Observatory, indicator MALARIA_EST_CASES — "
        "estimated number of malaria cases (modelled) (who.int/data/gho)",
        license=_WHO_DATA_TERMS,
    ),
    "cholera": DiseaseMeta(
        "cholera", "Cholera", "year", "cholera_annual_by_iso3.csv", "cases",
        "WHO Global Health Observatory, indicator CHOLERA_0000000001 — "
        "number of reported cases of cholera (who.int/data/gho)",
        license=_WHO_DATA_TERMS,
    ),
}


def _regions_with_data(data_file: str) -> set[str]:
    path = DATA_DIR / data_file
    if not path.exists():
        return set()
    df = pd.read_csv(path)
    if "iso3" not in df.columns or df.empty:
        return set()
    return {_ISO3_TO_NAME[i] for i in df["iso3"].unique() if i in _ISO3_TO_NAME}


DISEASES_WITH_DATA: dict[str, set[str]] = {
    key: _regions_with_data(meta.data_file) for key, meta in DISEASES.items()
}


def _region_coverage(
    data_file: str, native_resolution: str
) -> dict[str, tuple[str, str]]:
    """Per-region (earliest, latest) period actually present in a builtin
    case-data file. A region can appear in `DISEASES_WITH_DATA` (has at
    least one row) while its real coverage is a narrow, recent window —
    e.g. Italy/France's dengue rows are all 2024-2025 (a real 2024 local
    outbreak), not the decades of history a user might assume. Surfacing
    this lets the frontend warn before running a query whose date range
    can't possibly overlap any real case data."""
    path = DATA_DIR / data_file
    if not path.exists():
        return {}
    df = pd.read_csv(path)
    if "iso3" not in df.columns or df.empty:
        return {}
    period_col = "month" if native_resolution == "month" else "year"
    coverage: dict[str, tuple[str, str]] = {}
    for iso3, group in df.groupby("iso3"):
        name = _ISO3_TO_NAME.get(iso3)
        if name is None:
            continue
        periods = group[period_col].astype(str)
        coverage[name] = (periods.min(), periods.max())
    return coverage


DISEASE_REGION_COVERAGE: dict[str, dict[str, tuple[str, str]]] = {
    key: _region_coverage(meta.data_file, meta.native_resolution)
    for key, meta in DISEASES.items()
}

CLIMATE_SOURCES = {
    "open-meteo-era5": {
        "label": "Open-Meteo Historical Archive (ECMWF ERA5 reanalysis)",
        "citation": "Hersbach et al. (2020), ERA5 reanalysis, via Open-Meteo (open-meteo.com)",
        # open-meteo.com/en/licence (checked 2026-11-01): "API data are offered
        # under Attribution 4.0 International (CC BY 4.0)"; reanalysis data
        # come from the Copernicus Climate Change Service (C3S).
        # Copernicus wording: "Licence to Use Copernicus Products" v1.2,
        # clauses 5.1.2/5.1.3 (apps.ecmwf.int/datasets/licences/copernicus,
        # checked 2026-12-09); Open-Meteo asks for a link to the licence.
        "license": (
            "Weather data by Open-Meteo.com, API data under CC BY 4.0 "
            "(https://creativecommons.org/licenses/by/4.0/); ERA5 under the Licence to Use "
            f"Copernicus Products: Contains modified Copernicus Climate Change Service information {date.today().year}. "
            "Neither the European Commission nor ECMWF is responsible for any use that may be made "
            "of the Copernicus information or data it contains."
        ),
    },
    "nasa-power": {
        "label": "NASA POWER (Prediction of Worldwide Energy Resources)",
        "citation": "NASA Langley Research Center POWER Project (power.larc.nasa.gov)",
        # power.larc.nasa.gov/docs/referencing (checked 2026-11-01): no licence
        # named; POWER asks to cite its reference + data reference (with
        # version and access date) and to be notified of redistribution.
        "license": "No licence named by NASA POWER; cite POWER reference and data reference, notify on redistribution",
    },
    "tmd": {
        "label": "Thai Meteorological Department (TMD)",
        "citation": "Thai Meteorological Department, data.tmd.go.th — official "
        "national meteorological data for Thailand",
        "license": "Terms of use not yet verified (data.tmd.go.th)",
    },
    "custom_upload": {
        "label": "Custom Weather CSV (User-uploaded meteorological data)",
        "citation": "User-supplied meteorological station or sensor observation dataset (CSV)",
        "license": "User-provided data: licence is the uploader's responsibility",
    },
}

# Climate sources with national/regional (rather than global) coverage.
# Sources not listed here are assumed available for every region.
CLIMATE_SOURCE_REGIONS: dict[str, set[str]] = {
    "tmd": {"Thailand"},
}

CASE_DATA_SOURCES = {
    "builtin": {
        "label": "Built-in scientific source for the selected disease",
        "citation": "See disease metadata",
    },
    "who_gho": {
        "label": "WHO Global Health Observatory (search result)",
        "citation": "See selected indicator",
        "license": _WHO_DATA_TERMS,
    },
    "custom_url": {
        "label": "Custom URL (user-provided CSV of scientific/official case data)",
        "citation": "User-provided source",
        "license": "User-provided data: licence is the uploader's responsibility",
    },
    "custom_upload": {
        "label": "Uploaded file (user-provided CSV of scientific/official case data)",
        "citation": "User-provided source",
        "license": "User-provided data: licence is the uploader's responsibility",
    },
}

# Regional (Admin1 / subnational) bundled dengue datasets and boundary registries
# (FR-28, Tasks H & I). Each entry documents the primary epidemiological and
# administrative-boundary sources, official URLs, and verified licences
# (`license_title` and `dataset_source` exactly as returned by HDX package_show API).
_OPENDENGUE_V13_SPATIAL_CITATION = (
    "Clarke et al. (2024), Scientific Data 11, 296 — A global dataset of publicly "
    "available dengue case count data (OpenDengue V1.3 Spatial extract, opendengue.org)"
)
_OPENDENGUE_V13_LICENSE = (
    "OpenDengue V1.3 (released 2025-05-27): CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/; "
    "figshare 10.6084/m9.figshare.24259573); changes: provinces merged where boundaries changed"
)

# Province population (Admin1), bundled for Thailand only (Task L-THA).
# Built by scripts/build_population_admin1_THA.py; see the .meta.json file for
# the URL, page and national-total check of every year.
REGIONAL_POPULATION_SOURCES: dict[str, dict[str, str]] = {
    "THA": {
        "data_file": "population_annual_admin1_THA.csv",
        "label": "Registered population by province on 31 December (DOPA), NSO Statistical Yearbook Thailand",
        "citation": (
            "National Statistical Office of Thailand (NSO), Statistical Yearbook Thailand, editions "
            "2004-2023, table \"Population from Registration Record by Region, Province and Sex\" "
            "(data: Department of Provincial Administration (DOPA), Ministry of Interior); "
            "data years 2003-2022 without 2004, 2010, 2016 (editions not found online)"
        ),
        "license": "Licence not stated on the NSO yearbook pages (checked 2026-12-07); official statistics, cited with source",
        "retrieved_date": "2026-12-07",
    },
}

REGIONAL_CASE_DATA_SOURCES: dict[str, dict[str, str]] = {
    "THA": {
        "data_file": "dengue_monthly_admin1_THA.csv",
        "name_map_file": "admin1_name_map_THA.csv",
        "case_source_label": "OpenDengue V1.3 Spatial extract (Admin1 monthly, Thailand)",
        "case_citation": _OPENDENGUE_V13_SPATIAL_CITATION,
        "case_license": _OPENDENGUE_V13_LICENSE,
        "hdx_package_id": "cod-ab-tha",
        "hdx_dataset_source": "Royal Thai Survey Department",
        "hdx_license_title": "Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO)",
        "boundary_source_label": "HDX COD-AB Thailand (Admin1 provinces and P-codes)",
        "boundary_citation": (
            "Royal Thai Survey Department (RTSD), published by UN OCHA Regional Office for "
            "Asia and the Pacific (ROAP) on Humanitarian Data Exchange — Thailand Subnational "
            "Administrative Boundaries (data.humdata.org/dataset/cod-ab-tha)"
        ),
        # Verified 2026-11-19 via HDX API https://data.humdata.org/api/3/action/package_show?id=cod-ab-tha
        "boundary_license": (
            "Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO, "
            "https://creativecommons.org/licenses/by/3.0/igo/) (dataset_source: Royal Thai Survey Department)"
        ),
    },
    "LAO": {
        "data_file": "dengue_monthly_admin1_LAO.csv",
        "name_map_file": "admin1_name_map_LAO.csv",
        "case_source_label": "OpenDengue V1.3 Spatial extract (Admin1 monthly, Lao PDR)",
        "case_citation": _OPENDENGUE_V13_SPATIAL_CITATION,
        "case_license": _OPENDENGUE_V13_LICENSE,
        "hdx_package_id": "cod-ab-lao",
        "hdx_dataset_source": "National Geographic Department (NGD)",
        "hdx_license_title": "Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO)",
        "boundary_source_label": "HDX COD-AB Lao PDR (Admin1 provinces and P-codes)",
        "boundary_citation": (
            "National Geographic Department (NGD), published by OCHA Field Information Services "
            "Section (FISS) on Humanitarian Data Exchange — Lao PDR Subnational Administrative "
            "Boundaries (data.humdata.org/dataset/cod-ab-lao)"
        ),
        # Verified 2026-11-19 via HDX API https://data.humdata.org/api/3/action/package_show?id=cod-ab-lao
        "boundary_license": (
            "Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO, "
            "https://creativecommons.org/licenses/by/3.0/igo/) (dataset_source: National Geographic Department (NGD))"
        ),
    },
    "LKA": {
        "data_file": "dengue_monthly_admin1_LKA.csv",
        "name_map_file": "admin1_name_map_LKA.csv",
        "case_source_label": "OpenDengue V1.3 Spatial extract (Admin1 monthly, Sri Lanka)",
        "case_citation": _OPENDENGUE_V13_SPATIAL_CITATION,
        "case_license": _OPENDENGUE_V13_LICENSE,
        "hdx_package_id": "cod-ab-lka",
        "hdx_dataset_source": "Survey Department of Sri Lanka (http://www.survey.gov.lk)",
        "hdx_license_title": "Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO)",
        "boundary_source_label": "HDX COD-AB Sri Lanka (Admin1 provinces and P-codes)",
        "boundary_citation": (
            "Survey Department of Sri Lanka (http://www.survey.gov.lk), published by OCHA Field "
            "Information Services Section (FISS) on Humanitarian Data Exchange — Sri Lanka "
            "Subnational Administrative Boundaries (data.humdata.org/dataset/cod-ab-lka)"
        ),
        # Verified 2026-11-19 via HDX API https://data.humdata.org/api/3/action/package_show?id=cod-ab-lka
        "boundary_license": (
            "Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO, "
            "https://creativecommons.org/licenses/by/3.0/igo/) (dataset_source: Survey Department of Sri Lanka (http://www.survey.gov.lk))"
        ),
    },
    "SLV": {
        "data_file": "dengue_monthly_admin1_SLV.csv",
        "name_map_file": "admin1_name_map_SLV.csv",
        "case_source_label": "OpenDengue V1.3 Spatial extract (Admin1 monthly, El Salvador)",
        "case_citation": _OPENDENGUE_V13_SPATIAL_CITATION,
        "case_license": _OPENDENGUE_V13_LICENSE,
        "hdx_package_id": "cod-ab-slv",
        "hdx_dataset_source": "www.gadm.org",
        "hdx_license_title": "Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO)",
        "boundary_source_label": "HDX COD-AB El Salvador (Admin1 departments and P-codes)",
        "boundary_citation": (
            "www.gadm.org, published by OCHA Field Information Services Section (FISS) on "
            "Humanitarian Data Exchange — El Salvador Subnational Administrative Boundaries "
            "(data.humdata.org/dataset/cod-ab-slv)"
        ),
        # Verified 2026-11-19 via HDX API https://data.humdata.org/api/3/action/package_show?id=cod-ab-slv
        "boundary_license": (
            "Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO, "
            "https://creativecommons.org/licenses/by/3.0/igo/) (dataset_source: www.gadm.org)"
        ),
    },
}

POPULATION_SOURCES = {
    "worldbank": {
        "label": "World Bank Open Data (SP.POP.TOTL - Total Population)",
        "citation": "World Bank Group (2024), World Development Indicators: Population, total (SP.POP.TOTL), data.worldbank.org",
        # datacatalog.worldbank.org/public-licenses (checked 2026-11-01):
        # CC BY 4.0 "is the default license for all Datasets produced by the World Bank".
        "license": "CC BY 4.0 (World Bank default dataset licence)",
    },
    "un_wpp": {
        "label": "United Nations Population Division (UN WPP 2024)",
        "citation": "United Nations, Department of Economic and Social Affairs, Population Division (2024). World Population Prospects 2024 (population.un.org)",
        # WPP 2024 Summary of Results / download pages (checked 2026-11-01).
        "license": "CC BY 3.0 IGO",
    },
    "worldbank_indicator": {
        "label": "World Bank Demographic Indicator (search result)",
        "citation": "World Bank Open Data Indicator API",
        "license": "CC BY 4.0 (World Bank default dataset licence)",
    },
    "custom_url": {
        "label": "Custom URL (user-provided demographic CSV)",
        "citation": "User-provided demographic source",
        "license": "User-provided data: licence is the uploader's responsibility",
    },
    "custom_upload": {
        "label": "Uploaded file (user-provided demographic CSV)",
        "citation": "User-provided demographic dataset",
        "license": "User-provided data: licence is the uploader's responsibility",
    },
}

AGGREGATIONS = ["native", "daily", "yearly", "decadal"]
