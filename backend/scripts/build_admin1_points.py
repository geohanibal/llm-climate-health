"""Offline build script for Admin1 representative points (one point per province).

For each configured country (THA, LAO, LKA, SLV), queries the HDX CKAN API
(`package_show?id=cod-ab-<iso3>`) to locate the official Admin1 GeoJSON
resource (CC BY-IGO), computes `shapely` `representative_point()` (guaranteed
to lie inside the polygon, unlike centroid), and writes:
- `backend/app/data/admin1_points_<ISO3>.csv`
- `backend/app/data/admin1_points_<ISO3>.meta.json`

Changed administrative units in `app.services.case_data.CHANGED_UNITS` (e.g.
Thailand TH38 Bueng Kan -> TH43 Nong Khai, Suttirat et al. 2026, p. 5) have
the target unit's representative point computed from the geometric union of
both polygons (`representative_point_of_union`).

Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis — Task K1 / FR-28)
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from shapely.geometry import shape
from shapely.ops import unary_union

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.case_data import CHANGED_UNITS  # noqa: E402

SCRIPT_VERSION = "1.0.0"
HDX_PACKAGE_SHOW_URL = "https://data.humdata.org/api/3/action/package_show?id={package_id}"
DATA_DIR = BACKEND_DIR / "app" / "data"
CACHE_DIR = BACKEND_DIR / ".cache" / "hdx"
DEFAULT_COUNTRIES = ["THA", "LAO", "LKA", "SLV"]


def _find_geojson_resource(package_id: str) -> dict[str, Any]:
    """Query HDX CKAN package_show and return the GeoJSON resource metadata."""
    url = HDX_PACKAGE_SHOW_URL.format(package_id=package_id)
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    payload = resp.json()
    if not payload.get("success"):
        raise RuntimeError(f"HDX API returned success=false for {package_id}")
    result = payload["result"]
    license_title = result.get("license_title", "")
    dataset_source = result.get("dataset_source", "")

    for res in result.get("resources", []):
        fmt = str(res.get("format", "")).lower()
        name = str(res.get("name", "")).lower()
        if "geojson" in fmt or name.endswith(".geojson.zip") or name.endswith(".geojson"):
            return {
                "package_id": package_id,
                "resource_name": res.get("name", ""),
                "resource_url": res.get("url", ""),
                "format": res.get("format", ""),
                "license_title": license_title,
                "dataset_source": dataset_source,
            }
    raise RuntimeError(f"No GeoJSON resource found in HDX package {package_id}")


def _load_admin1_geojson_features(iso3: str, resource_url: str) -> tuple[str, list[dict[str, Any]]]:
    """Download (with local disk cache) and extract Admin1 GeoJSON features."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE_DIR / f"{iso3.lower()}_admin_boundaries.geojson.zip"
    if not cache_path.exists():
        resp = requests.get(resource_url, timeout=120)
        resp.raise_for_status()
        cache_path.write_bytes(resp.content)

    raw_bytes = cache_path.read_bytes()
    if zipfile.is_zipfile(io.BytesIO(raw_bytes)):
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            candidates = [
                n for n in zf.namelist()
                if n.lower().endswith(".geojson") and ("adm1" in n.lower() or "admin1" in n.lower())
            ]
            if not candidates:
                raise RuntimeError(
                    f"No Admin1 .geojson file found inside {resource_url}; entries={zf.namelist()}"
                )
            # Prefer shortest filename (e.g. *_admbnda_adm1_*.geojson)
            chosen = sorted(candidates, key=len)[0]
            geojson = json.loads(zf.read(chosen).decode("utf-8"))
            return chosen, geojson.get("features", [])
    geojson = json.loads(raw_bytes.decode("utf-8"))
    return Path(resource_url).name, geojson.get("features", [])


def _extract_prop(props: dict[str, Any], keys: list[str]) -> str:
    """Case-insensitive property lookup returning stripped string or empty."""
    lower_map = {str(k).lower(): v for k, v in props.items()}
    for k in keys:
        val = lower_map.get(k.lower())
        if val is not None and str(val).strip():
            return str(val).strip()
    return ""


def build_points_for_country(iso3: str) -> dict[str, Any]:
    """Build admin1_points_<ISO3>.csv and .meta.json for one country."""
    iso3 = iso3.strip().upper()
    case_csv = DATA_DIR / f"dengue_monthly_admin1_{iso3}.csv"
    if not case_csv.exists():
        raise FileNotFoundError(f"Case file not found: {case_csv}")

    case_df = pd.read_csv(case_csv, dtype={"admin1_pcode": str})
    case_pcodes = set(case_df["admin1_pcode"].dropna().str.strip().unique())
    case_names = (
        case_df.drop_duplicates("admin1_pcode")
        .set_index("admin1_pcode")["admin1_name"]
        .to_dict()
    )

    package_id = f"cod-ab-{iso3.lower()}"
    meta_info = _find_geojson_resource(package_id)
    retrieved_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    print(f"[{iso3}] HDX resource: {meta_info['resource_url']} (retrieved {retrieved_date})")

    geojson_entry, features = _load_admin1_geojson_features(iso3, meta_info["resource_url"])

    geoms_by_pcode: dict[str, Any] = {}
    names_by_pcode: dict[str, str] = {}
    for feat in features:
        props = feat.get("properties") or {}
        pcode = _extract_prop(props, ["adm1_pcode", "admin1_pcode", "pcode"])
        if not pcode:
            continue
        name = _extract_prop(props, ["adm1_name", "adm1_en", "adm1_ref_name", "name_1", "name"])
        geom = shape(feat["geometry"])
        geoms_by_pcode[pcode] = geom
        names_by_pcode[pcode] = name or case_names.get(pcode, pcode)

    border_pcodes = set(geoms_by_pcode.keys())
    in_case_not_border = sorted(case_pcodes - border_pcodes)
    in_border_not_case = sorted(border_pcodes - case_pcodes)
    print(f"[{iso3}] GeoJSON entry: {geojson_entry} ({len(border_pcodes)} border P-codes, {len(case_pcodes)} case P-codes)")
    print(f"[{iso3}] In case file but not in borders: {in_case_not_border}")
    print(f"[{iso3}] In borders but not in case file: {in_border_not_case}")

    # Inverse map for changed units: target_pcode -> list of source_pcodes merged into it
    merged_sources_by_target: dict[str, list[str]] = {}
    for src_pcode, dst_pcode in CHANGED_UNITS.get(iso3, {}).items():
        merged_sources_by_target.setdefault(dst_pcode, []).append(src_pcode)

    rows = []
    for pcode in sorted(case_pcodes & border_pcodes):
        if pcode in merged_sources_by_target:
            union_parts = [geoms_by_pcode[pcode]]
            for src in merged_sources_by_target[pcode]:
                if src in geoms_by_pcode:
                    union_parts.append(geoms_by_pcode[src])
            geom = unary_union(union_parts)
            method = "representative_point_of_union"
        else:
            geom = geoms_by_pcode[pcode]
            method = "representative_point"

        pt = geom.representative_point()
        rows.append(
            {
                "admin1_pcode": pcode,
                "admin1_name": case_names.get(pcode) or names_by_pcode.get(pcode, pcode),
                "lat": round(float(pt.y), 4),
                "lon": round(float(pt.x), 4),
                "method": method,
            }
        )

    out_csv = DATA_DIR / f"admin1_points_{iso3}.csv"
    out_meta = DATA_DIR / f"admin1_points_{iso3}.meta.json"

    out_df = pd.DataFrame(rows, columns=["admin1_pcode", "admin1_name", "lat", "lon", "method"])
    out_df.to_csv(out_csv, index=False)

    meta_payload = {
        "iso3": iso3,
        "hdx_package_id": package_id,
        "resource_name": meta_info["resource_name"],
        "resource_url": meta_info["resource_url"],
        "geojson_entry": geojson_entry,
        "dataset_source": meta_info["dataset_source"],
        "license": meta_info["license_title"],
        "retrieved_date": retrieved_date,
        "script_version": SCRIPT_VERSION,
        "point_count": len(out_df),
        "in_case_not_border": in_case_not_border,
        "in_border_not_case": in_border_not_case,
    }
    out_meta.write_text(json.dumps(meta_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[{iso3}] Wrote {len(out_df)} points -> {out_csv.name} and {out_meta.name}")
    return meta_payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Admin1 representative points from HDX COD-AB.")
    parser.add_argument("iso3", nargs="*", default=DEFAULT_COUNTRIES, help="ISO3 country codes (default: THA LAO LKA SLV)")
    args = parser.parse_args(argv)
    for code in args.iso3:
        build_points_for_country(code)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
