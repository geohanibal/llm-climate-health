"""Offline build script for Thailand Admin1 annual registered population (Task L1 / FR-28).

Parses NSO Statistical Yearbook Thailand tables ("Population from Registration Record
by Region, Province and Sex", which credit DOPA, Ministry of Interior; figures refer
to 31 December of the year printed in the table title) from cached HTML pages under
`backend/.cache/nso_yearbook/`, maps province names explicitly via
`app/data/population_name_map_THA.csv` (never fuzzy-matching), merges Bueng Kan
(`TH38`) into Nong Khai (`TH43`) following Suttirat et al. (2026, p. 5), validates
that the pre-merge sum of provinces equals the national total row exactly for every
year, and writes:
  - `app/data/population_annual_admin1_THA.csv`
  - `app/data/population_annual_admin1_THA.meta.json`

Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis — Task L-THA)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.case_data import CHANGED_UNITS  # noqa: E402

SCRIPT_VERSION = "1.0.0"
DATA_DIR = BACKEND_DIR / "app" / "data"
CACHE_ROOT = BACKEND_DIR / ".cache" / "nso_yearbook"
POINTS_CSV = DATA_DIR / "admin1_points_THA.csv"
NAME_MAP_CSV = DATA_DIR / "population_name_map_THA.csv"
OUTPUT_CSV = DATA_DIR / "population_annual_admin1_THA.csv"
OUTPUT_META = DATA_DIR / "population_annual_admin1_THA.meta.json"

REGION_SENTINEL = "__REGION__"
CHECKED_DATE = "2026-12-07"

# Editions whose flipbook HTML pages are missing or have no extractable text layer online.
MISSING_EDITIONS: dict[int, dict[str, Any]] = {
    2004: {
        "edition": "SYB-2005 (BE 2548)",
        "reason": "edition not found online (checked 2026-12-07)",
    },
    2010: {
        "edition": "SYB-2011 (BE 2554)",
        "reason": "edition not found online (checked 2026-12-07)",
    },
    2016: {
        "edition": "SYB-2017",
        "reason": "edition not found online / no extractable text layer (checked 2026-12-07)",
    },
}

# Non-backtracking row pattern:
# Total, Male, Female, [optional Sex Ratio], Density, followed by English name.
_ROW_RE = re.compile(
    r"([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+(?:[\d.,]+\s+)?([\d.,]+)\s+"
    r"([A-Za-z][A-Za-z0-9 .\-()']{1,60}?)"
    r"(?=\s*(?:[\u0e00-\u0e7f]|Note\s*:|Source\s*:|ที่มา|Made with|Powered by"
    # The last row on a page is followed by the repeated column header
    # ("per sq.km.", "Region/province"), so those also end a province name.
    r"|per\s+sq\.?\s*km|Region\s*/\s*province|$))"
)
_TABLE_TITLE_RE = re.compile(
    r"TABLE\s+(\d+\.\d+)\s+(?:NUMBER\s+OF\s+)?POPULATION\s+FROM\s+REGISTRATION\s+RECORD\s+BY\s+REGION,\s*PROVINCE\s+AND\s+SEX\s*:\s*(\d{4})",
    re.IGNORECASE,
)
_NAT_TOTAL_RE = re.compile(
    r"Total\s+Male\s+Female\s+(?:Whole\s+Kingdom\s+)?([\d,]+)\s+([\d,]+)\s+([\d,]+)",
    re.IGNORECASE,
)


@dataclass
class ParsedEdition:
    edition_name: str
    data_year: int
    source_table: str
    national_total: int
    rows: list[tuple[str, int]]
    pages_used: list[str]
    source_url: str


def clean_yearbook_html(html: str, is_greg: bool) -> str:
    """Extract readable text from an NSO FlippingBook HTML page."""
    if is_greg:
        m = re.search(r'<div id="text-container"[^>]*>(.*?)<script', html, re.S)
        body = m.group(1) if m else html
    else:
        body = html.split("</style>", 1)[-1]
    t = re.sub(r"<[^>]+>", " ", body)
    t = re.sub(r"\s+", " ", t).strip()
    # Fix leader dots/ellipses bleeding into Total digits (e.g. "5...,.6...8...2...,…415")
    # A "leader" is a run of dots/ellipses containing at least ".." or "…"; a
    # single "." is a decimal point and must survive. The run is matched
    # possessively ([.…]++): the former nested quantifier (?:\.{2,}|…)+
    # backtracked exponentially on long dot runs and hung the script.
    leader = r"(?=[.…]*?(?:\.\.|…))[.…]++"
    t = re.sub(rf"(?<=[\d,]){leader}(?=[\d,])", "", t)
    t = re.sub(leader, " ", t)
    # Residue of a leader inside a number ("5,.666,264", "1,.344,.875"): a dot
    # directly next to a thousands comma is never a decimal point.
    t = re.sub(r"(?<=,)\.(?=\d)|(?<=\d)\.(?=,)", "", t)
    return re.sub(r"\s+", " ", t).strip()


def parse_yearbook_pages(
    page_texts: list[tuple[str, str]],
    edition_name: str,
    source_url: str,
) -> ParsedEdition:
    """Parse table metadata, national total, and raw (name, total) rows from page texts."""
    matched: list[tuple[str, str]] = []
    data_year: int | None = None
    source_table: str | None = None
    national_total: int | None = None

    for page_label, txt in page_texts:
        m_title = _TABLE_TITLE_RE.search(txt)
        if not m_title:
            continue
        matched.append((page_label, txt))
        if source_table is None:
            source_table = f"Table {m_title.group(1)}"
        if data_year is None:
            data_year = int(m_title.group(2))
        if national_total is None:
            m_nat = _NAT_TOTAL_RE.search(txt)
            if m_nat:
                tot = int(m_nat.group(1).replace(",", ""))
                male = int(m_nat.group(2).replace(",", ""))
                fem = int(m_nat.group(3).replace(",", ""))
                if tot == male + fem:
                    national_total = tot

    if not matched or data_year is None or source_table is None:
        raise ValueError(f"{edition_name}: could not locate Population from Registration Record table title.")
    if national_total is None:
        raise ValueError(f"{edition_name} ({data_year}): could not locate national total row.")

    rows: list[tuple[str, int]] = []
    for _, txt in matched:
        idx = txt.find("Total Male Female")
        body = txt[idx + len("Total Male Female") :] if idx != -1 else txt
        for m in _ROW_RE.finditer(body):
            tot = int(m.group(1).replace(",", ""))
            male = int(m.group(2).replace(",", ""))
            fem = int(m.group(3).replace(",", ""))
            name = " ".join(m.group(5).split()).strip(" .")
            if name and tot == male + fem:
                rows.append((name, tot))

    return ParsedEdition(
        edition_name=edition_name,
        data_year=data_year,
        source_table=source_table,
        national_total=national_total,
        rows=rows,
        pages_used=[p for p, _ in matched],
        source_url=source_url,
    )


def load_name_map(path: Path = NAME_MAP_CSV) -> dict[str, str]:
    """Load explicit yearbook_name -> admin1_pcode (or REGION_SENTINEL) mapping."""
    df = pd.read_csv(path)
    mapping: dict[str, str] = {}
    for row in df.itertuples(index=False):
        key = str(row.yearbook_name).strip()
        pcode = str(row.admin1_pcode).strip()
        if key in mapping and mapping[key] != pcode:
            raise ValueError(f"Conflicting mapping for {key!r} in {path}")
        mapping[key] = pcode
    return mapping


def validate_and_merge_edition(
    parsed: ParsedEdition,
    name_map: dict[str, str],
    valid_pcodes: set[str],
    pcode_to_name: dict[str, str],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Map names explicitly, check pre-merge sum == national_total, and merge TH38 -> TH43."""
    province_totals: dict[str, int] = {}
    unmapped: list[str] = []

    for raw_name, tot in parsed.rows:
        if raw_name not in name_map:
            unmapped.append(raw_name)
            continue
        pcode = name_map[raw_name]
        if pcode == REGION_SENTINEL:
            continue
        if pcode not in valid_pcodes:
            raise ValueError(f"{parsed.edition_name} ({parsed.data_year}): mapped pcode {pcode!r} not in admin1_points_THA.csv")
        if pcode in province_totals:
            raise ValueError(f"{parsed.edition_name} ({parsed.data_year}): duplicate province {pcode!r} ({raw_name})")
        province_totals[pcode] = tot

    if unmapped:
        raise ValueError(
            f"{parsed.edition_name} ({parsed.data_year}): unmapped name(s): {sorted(set(unmapped))}"
        )

    pre_merge_sum = sum(province_totals.values())
    if pre_merge_sum != parsed.national_total:
        diff = pre_merge_sum - parsed.national_total
        raise ValueError(
            f"{parsed.edition_name} ({parsed.data_year}): national total mismatch! "
            f"sum(provinces)={pre_merge_sum:,} != national_total={parsed.national_total:,} (diff={diff:+,})"
        )

    # Merge Bueng Kan (TH38) into Nong Khai (TH43)
    unit_map = CHANGED_UNITS.get("THA", {})
    merged_totals: dict[str, int] = {}
    for pcode, tot in province_totals.items():
        target = unit_map.get(pcode, pcode)
        merged_totals[target] = merged_totals.get(target, 0) + tot

    if len(merged_totals) != 76:
        raise ValueError(
            f"{parsed.edition_name} ({parsed.data_year}): expected 76 units after merge, got {len(merged_totals)}"
        )

    out_rows = [
        {
            "iso3": "THA",
            "admin1_pcode": pcode,
            "admin1_name": pcode_to_name[pcode],
            "year": parsed.data_year,
            "population": pop,
            "source_edition": parsed.edition_name,
            "source_table": parsed.source_table,
        }
        for pcode, pop in sorted(merged_totals.items())
    ]
    check_info = {
        "data_year": parsed.data_year,
        "edition": parsed.edition_name,
        "source_table": parsed.source_table,
        "source_url": parsed.source_url,
        "pages_used": parsed.pages_used,
        "provinces_before_merge": len(province_totals),
        "provinces_after_merge": len(merged_totals),
        "national_total": parsed.national_total,
        "province_sum_before_merge": pre_merge_sum,
        "national_total_match": True,
    }
    return out_rows, check_info


def compute_soft_warnings(df: pd.DataFrame, threshold: float = 0.05) -> list[dict[str, Any]]:
    """Flag any province whose annual population changes by > 5% from the previous covered year."""
    warnings: list[dict[str, Any]] = []
    for pcode, grp in df.groupby("admin1_pcode", sort=True):
        g = grp.sort_values("year").reset_index(drop=True)
        for i in range(1, len(g)):
            prev_pop = int(g.loc[i - 1, "population"])
            curr_pop = int(g.loc[i, "population"])
            pct = (curr_pop - prev_pop) / prev_pop if prev_pop else 0.0
            if abs(pct) > threshold:
                warnings.append(
                    {
                        "admin1_pcode": str(pcode),
                        "admin1_name": str(g.loc[i, "admin1_name"]),
                        "from_year": int(g.loc[i - 1, "year"]),
                        "to_year": int(g.loc[i, "year"]),
                        "prev_population": prev_pop,
                        "curr_population": curr_pop,
                        "pct_change": round(pct * 100.0, 2),
                    }
                )
    return warnings


def build_from_cache(cache_root: Path = CACHE_ROOT) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Parse all cached NSO editions, validate, and return (DataFrame, metadata dict)."""
    points_df = pd.read_csv(POINTS_CSV)
    valid_pcodes = set(points_df["admin1_pcode"].astype(str))
    pcode_to_name = dict(zip(points_df["admin1_pcode"].astype(str), points_df["admin1_name"].astype(str)))
    name_map = load_name_map(NAME_MAP_CSV)

    all_rows: list[dict[str, Any]] = []
    year_checks: list[dict[str, Any]] = []
    errors: list[str] = []

    for ed_yr in range(2004, 2024):
        if ed_yr in (2005, 2011, 2017):
            continue
        ed_dir = cache_root / f"SYB-{ed_yr}"
        if not ed_dir.exists():
            errors.append(f"SYB-{ed_yr}: cache directory missing")
            continue
        is_greg = ed_yr >= 2012
        be_yr = ed_yr + 543
        if is_greg:
            edition_label = f"SYB-{ed_yr}"
            base_url = f"https://www.nso.go.th/public/e-book/Statistical-Yearbook/SYB-{ed_yr}/"
        else:
            edition_label = f"SYB-{be_yr} ({ed_yr})"
            base_url = f"https://www.nso.go.th/public/e-book/Statistical-Yearbook/SYB-{be_yr}/files/assets/basic-html/"

        pages = sorted(ed_dir.glob("page_*.html"), key=lambda p: int(p.stem.split("_")[1]))
        page_texts = [
            (p.name, clean_yearbook_html(p.read_text(encoding="utf-8", errors="replace"), is_greg))
            for p in pages
        ]
        try:
            parsed = parse_yearbook_pages(page_texts, edition_label, base_url)
            ed_rows, check_info = validate_and_merge_edition(parsed, name_map, valid_pcodes, pcode_to_name)
            all_rows.extend(ed_rows)
            year_checks.append(check_info)
            print(
                f"[OK] {edition_label} -> data {parsed.data_year} ({parsed.source_table}): "
                f"sum={check_info['province_sum_before_merge']:,} == nat={parsed.national_total:,} "
                f"({check_info['provinces_after_merge']} units)",
                flush=True,
            )
        except Exception as exc:
            print(f"[ERR] {edition_label}: {exc}", flush=True)
            errors.append(f"{edition_label}: {exc}")

    if errors:
        raise RuntimeError("Validation failed:\n" + "\n".join(errors))

    df = pd.DataFrame(all_rows).sort_values(["year", "admin1_pcode"]).reset_index(drop=True)
    soft_warnings = compute_soft_warnings(df)
    years_covered = sorted(df["year"].unique().tolist())

    meta: dict[str, Any] = {
        "iso3": "THA",
        "source": "Statistical Yearbook Thailand, National Statistical Office (NSO); original data by Department of Provincial Administration (DOPA), Ministry of Interior",
        "license": f"licence not stated on the source page (checked {CHECKED_DATE})",
        "reference_date": "31 December",
        "years_covered": years_covered,
        "missing_years": MISSING_EDITIONS,
        "provinces": 76,
        "rows": int(len(df)),
        "changed_units_merged": CHANGED_UNITS.get("THA", {}),
        "retrieved_date": date.today().isoformat(),
        "script_version": SCRIPT_VERSION,
        "validation_per_year": year_checks,
        "soft_warnings_gt_5pct": soft_warnings,
    }
    return df, meta


def main() -> int:
    parser = argparse.ArgumentParser(description="Build THA Admin1 annual population CSV from cached NSO yearbooks.")
    parser.add_argument("--cache-dir", type=Path, default=CACHE_ROOT)
    parser.add_argument("--out-csv", type=Path, default=OUTPUT_CSV)
    parser.add_argument("--out-meta", type=Path, default=OUTPUT_META)
    args = parser.parse_args()

    df, meta = build_from_cache(args.cache_dir)
    args.out_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out_csv, index=False)
    args.out_meta.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {args.out_csv} ({len(df)} rows) and {args.out_meta} ({len(meta['soft_warnings_gt_5pct'])} soft warnings).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
