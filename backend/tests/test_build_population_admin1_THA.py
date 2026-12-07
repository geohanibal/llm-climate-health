"""Offline tests for the Thai province population build (Task L-THA).

The raw NSO yearbook pages are a gitignored cache, so these tests use small
synthetic page texts plus the committed output files.
"""

import json
import sys
import time
from pathlib import Path

import pandas as pd
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from scripts import build_population_admin1_THA as b  # noqa: E402

DATA_DIR = BACKEND_DIR / "app" / "data"


def _page(rows: list[str], total: int) -> str:
    return (
        "TABLE 1.5 POPULATION FROM REGISTRATION RECORD BY REGION, PROVINCE AND SEX: 2012 "
        f"Total Male Female Whole Kingdom {total:,} {total // 2:,} {total - total // 2:,} "
        + " ".join(rows)
    )


def test_clean_removes_leaders_fast_and_keeps_decimals():
    # The former pattern (?:\.{2,}|…)+ backtracked exponentially on long dot
    # runs and hung the script; this must finish instantly.
    text = "Bangkok " + "." * 5000 + " x"
    t0 = time.perf_counter()
    b.clean_yearbook_html("</style>" + text, is_greg=False)
    assert time.perf_counter() - t0 < 1.0

    # Leaders inside numbers vanish; the digits stay in order.
    cleaned = b.clean_yearbook_html("</style>5...,.6...8...2...,…415 1,.344,.875 sex 89.1 density 3,612.0", is_greg=False)
    assert "5,682,415" in cleaned
    assert "1,344,875" in cleaned
    assert "89.1" in cleaned and "3,612.0" in cleaned


def test_parse_rows_including_last_row_before_repeated_header():
    text = _page(
        [
            "กรุงเทพ 5,000 2,400 2,600 92.3 3,000.1 Bangkok",
            "ภูเก็ต 300 140 160 87.5 538.0 Phuket per sq.km. Region/province",
        ],
        5300,
    )
    parsed = b.parse_yearbook_pages([("page_1.html", text)], "SYB-TEST", "url")
    assert parsed.data_year == 2012
    assert parsed.source_table == "Table 1.5"
    assert parsed.national_total == 5300
    assert parsed.rows == [("Bangkok", 5000), ("Phuket", 300)]


def _full_parsed(th38_value: int, nat_offset: int = 0) -> b.ParsedEdition:
    """One row per HDX unit (77 incl. Bueng Kan), 1000 people each."""
    name_map = b.load_name_map()
    first_name = {}
    for name, pcode in name_map.items():
        if pcode != b.REGION_SENTINEL:
            first_name.setdefault(pcode, name)
    points = pd.read_csv(b.POINTS_CSV)
    rows = [
        (first_name[p], th38_value if p == "TH38" else 1000)
        for p in points["admin1_pcode"]
    ]
    total = sum(v for _, v in rows) + nat_offset
    return b.ParsedEdition("SYB-TEST", 2012, "Table 1.5", total, rows, ["p"], "url")


def _validate(parsed):
    points = pd.read_csv(b.POINTS_CSV)
    return b.validate_and_merge_edition(
        parsed,
        b.load_name_map(),
        set(points["admin1_pcode"]),
        dict(zip(points["admin1_pcode"], points["admin1_name"])),
    )


def test_bueng_kan_is_added_to_nong_khai():
    rows, info = _validate(_full_parsed(th38_value=7))
    by_pcode = {r["admin1_pcode"]: r["population"] for r in rows}
    assert len(by_pcode) == 76 and "TH38" not in by_pcode
    assert by_pcode["TH43"] == 1007
    assert info["national_total_match"] is True


def test_national_total_mismatch_fails():
    with pytest.raises(ValueError, match="national total mismatch"):
        _validate(_full_parsed(th38_value=7, nat_offset=1))


def test_unmapped_name_fails():
    parsed = _full_parsed(th38_value=7)
    parsed.rows[0] = ("Atlantis", 1000)
    with pytest.raises(ValueError, match="unmapped name"):
        _validate(parsed)


def test_committed_population_file_is_complete_and_validated():
    df = pd.read_csv(DATA_DIR / "population_annual_admin1_THA.csv")
    meta = json.loads((DATA_DIR / "population_annual_admin1_THA.meta.json").read_text(encoding="utf-8"))

    years = sorted(df["year"].unique())
    assert years == [y for y in range(2003, 2023) if y not in (2004, 2010, 2016)]
    assert df.groupby("year")["admin1_pcode"].nunique().eq(76).all()
    assert not df.duplicated(["admin1_pcode", "year"]).any()
    assert "TH38" not in set(df["admin1_pcode"])
    assert (df["population"] > 0).all()

    checks = {c["data_year"]: c for c in meta["validation_per_year"]}
    assert sorted(checks) == years
    for year, c in checks.items():
        assert c["national_total_match"] is True
        assert df.loc[df["year"] == year, "population"].sum() == c["national_total"]
