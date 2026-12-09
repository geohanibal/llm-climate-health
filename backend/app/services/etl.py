"""Core ETL orchestration: fetch, aggregate, and join case and climate data
across diseases with different native temporal resolutions, and across
optional coarser aggregation levels (yearly, decadal) for long-run analysis.

Author: Sergi Koniashvili (LLM-Climate-Health, bachelor thesis)
"""

from datetime import date

import pandas as pd

from app.config import (
    CLIMATE_SOURCES,
    DISEASES,
    POPULATION_SOURCES,
    REGIONAL_POPULATION_SOURCES,
    REGIONS,
    DiseaseMeta,
)
from app.models import PeriodRecord
from app.services.case_data import (
    CHANGED_UNITS,
    get_admin1_units,
    get_builtin_case_data,
    get_case_data_from_upload,
    get_case_data_from_url,
    load_dengue_admin1,
)
from app.services.climate import (
    OPEN_METEO_FIELDS,
    admin1_climate_range,
    fetch_climate,
    load_climate_admin1,
)
from app.services.coverage import analyze_data_coverage
from app.services.lags import (
    add_lagged_case_features,
    add_lagged_climate_features,
    add_moving_average_climate_features,
    calculate_buffer_start_date,
)
from app.services.population import get_population_admin1_monthly, get_population_data
from app.services.statistics import MIN_PAIRS_FOR_SIGNIFICANCE, compute_statistics, format_p_value
from app.services.tmd import fetch_tmd_climate
from app.services.who_gho import fetch_who_gho_case_data

# Internal, resolution-agnostic vocabulary used throughout this module.
_RESOLUTION_LABEL = {"day": "daily", "month": "monthly", "year": "yearly", "decade": "decadal"}


def _target_resolution(native_resolution: str, aggregation: str) -> str:
    """Resolve the user's requested aggregation against what the chosen
    case-data source actually supports."""
    if aggregation == "decadal":
        return "decade"
    if aggregation == "yearly":
        return "year"
    if aggregation == "daily":
        return "day"
    return "month" if native_resolution == "month" else "year"


def _dropped_rows_note(df: pd.DataFrame) -> str:
    """Surfaces `_normalize_custom_frame`'s row-drop count (carried on the
    DataFrame via `.attrs` rather than a second return value, since the
    frame is also used directly by tests as-is) in the user-facing steps —
    a few unparseable rows shouldn't fail the whole import, but dropping
    them must never happen silently."""
    dropped = df.attrs.get("dropped_rows", 0)
    if not dropped:
        return ""
    return f" ({dropped} row(s) skipped: unparseable date.)"


def _period_label(series: pd.Series, resolution: str) -> pd.Series:
    if resolution == "decade":
        return (series.dt.year // 10 * 10).astype(str) + "s"
    if resolution == "year":
        return series.dt.strftime("%Y")
    if resolution == "day":
        return series.dt.strftime("%Y-%m-%d")
    return series.dt.strftime("%Y-%m")


def resolve_case_data(
    disease: DiseaseMeta,
    region: str,
    start: date,
    end: date,
    case_data_source: str,
    custom_source_url: str | None,
    upload_content: bytes | None,
    steps: list[str],
    who_indicator_code: str | None = None,
    who_indicator_name: str | None = None,
) -> pd.DataFrame:
    if case_data_source == "custom_upload":
        df = get_case_data_from_upload(upload_content, start, end)
        steps.append(
            f"Parsed {len(df)} case-count records from the file you uploaded "
            f"(date/case columns auto-detected)."
            + _dropped_rows_note(df)
        )
        return df

    if case_data_source == "custom_url":
        df = get_case_data_from_url(custom_source_url, start, end)
        steps.append(
            f"Fetched and parsed {len(df)} case-count records from the URL "
            f"you provided: {custom_source_url}"
            + _dropped_rows_note(df)
        )
        return df

    if case_data_source == "who_gho":
        iso3 = REGIONS[region]["iso3"]
        df = fetch_who_gho_case_data(who_indicator_code, iso3, start, end)
        steps.append(
            f"Fetched {len(df)} yearly records for {region} from WHO Global "
            f"Health Observatory indicator '{who_indicator_name or who_indicator_code}' "
            f"({who_indicator_code}), the source you selected from the search results."
        )
        return df

    df = get_builtin_case_data(disease, region, start, end)
    steps.append(
        f"Retrieved {len(df)} {disease.native_resolution}ly {disease.label} "
        f"case-count records for {region} from the built-in source "
        f"({disease.citation})."
    )
    return df


def admin1_case_range(iso3: str) -> tuple[str, str] | None:
    """(first, last) month of the bundled Admin1 case file for `iso3`."""
    full = load_dengue_admin1(iso3, date(1900, 1, 1), date(2100, 12, 31))
    if full.empty:
        return None
    months = pd.to_datetime(full["month"])
    return months.min().strftime("%Y-%m"), months.max().strftime("%Y-%m")


def _run_admin1_integration(
    disease_key: str,
    region: str,
    variables: list[str],
    start: date,
    end: date,
    lags: list[int],
    case_lags: list[int],
    climate_ma_windows: list[int],
    admin1_codes: list[str] | None = None,
):
    """Run province-level (Admin1) monthly integration from bundled CSVs without
    network calls. Lags and moving averages are computed strictly per province
    (no leakage across province boundaries). Province population (and thus
    incidence) is bundled for Thailand only; elsewhere it stays null.
    Correlations are omitted (country-level only)."""
    disease = DISEASES[disease_key]
    iso3 = REGIONS[region]["iso3"]
    resolution = "month"
    steps: list[str] = []

    lag_req_str = f", lag_periods={lags}" if lags else ""
    case_lag_req_str = f", case_lag_periods={case_lags}" if case_lags else ""
    ma_req_str = f", climate_moving_average={climate_ma_windows}" if climate_ma_windows else ""
    steps.append(
        f"Received request: disease='{disease.label}', region='{region}', "
        f"spatial_level='admin1', variables={variables}, period={start} to {end}, "
        f"aggregation='native', scenario='historical'{lag_req_str}{case_lag_req_str}{ma_req_str}."
    )

    case_df = load_dengue_admin1(iso3, start, end, merge_changed_units=True)
    climate_df = load_climate_admin1(iso3, start, end)

    all_units = get_admin1_units(iso3)
    total_units = len(all_units)
    if admin1_codes:
        # Filter before computing lags/moving averages; each province's series
        # remains independent so values are identical to the all-provinces run.
        case_df = case_df[case_df["admin1_pcode"].isin(admin1_codes)]
        climate_df = climate_df[climate_df["admin1_pcode"].isin(admin1_codes)]

    case_df = case_df.copy()
    # The bundled file holds all four variables; keep only the requested ones so
    # that no lag/moving-average columns appear for variables nobody asked for.
    selected_fields = [OPEN_METEO_FIELDS[v] for v in variables if v in OPEN_METEO_FIELDS]
    climate_df = climate_df[["admin1_pcode", "admin1_name", "month", *selected_fields]].copy()
    # pd.to_datetime: an empty selection (e.g. no case rows in the requested
    # years) has an object-dtype column, on which .dt would raise.
    case_df["period"] = pd.to_datetime(case_df["month"]).dt.strftime("%Y-%m")
    climate_df["period"] = pd.to_datetime(climate_df["month"]).dt.strftime("%Y-%m")

    # Rename climate columns to match country-level schema before outer join
    merged = pd.merge(
        case_df[["admin1_pcode", "admin1_name", "period", "cases"]].rename(
            columns={"cases": "value", "admin1_name": "case_admin1_name"}
        ),
        climate_df.rename(columns={"admin1_name": "climate_admin1_name"}),
        on=["admin1_pcode", "period"],
        how="outer",
    )
    merged["admin1_name"] = merged["case_admin1_name"].combine_first(merged["climate_admin1_name"])
    merged = merged.drop(columns=["case_admin1_name", "climate_admin1_name", "month"], errors="ignore")
    merged = merged.sort_values(["admin1_pcode", "period"]).reset_index(drop=True)

    # Full grid (every selected province x every requested month), as at
    # country level: months without any bundled data appear as empty rows,
    # so the completeness check reports them as gaps instead of silently
    # omitting them (FR-26). Values are never filled (A20).
    unit_name_by_code = {u["admin1_pcode"]: u["admin1_name"] for u in all_units}
    grid_codes = list(admin1_codes) if admin1_codes else list(unit_name_by_code)
    grid_periods = pd.period_range(
        start=start.strftime("%Y-%m"), end=end.strftime("%Y-%m"), freq="M"
    ).strftime("%Y-%m")
    grid = pd.MultiIndex.from_product(
        [grid_codes, grid_periods], names=["admin1_pcode", "period"]
    ).to_frame(index=False)
    merged = grid.merge(merged, on=["admin1_pcode", "period"], how="left")
    merged["admin1_name"] = merged["admin1_name"].fillna(merged["admin1_pcode"].map(unit_name_by_code))
    merged = merged.sort_values(["admin1_pcode", "period"]).reset_index(drop=True)

    # Province population (Thailand only): annual DOPA registration counts,
    # interpolated per province to months; joined on province and month.
    pop_df = None
    if not merged.empty:
        pop_df = get_population_admin1_monthly(
            iso3, sorted(merged["admin1_pcode"].unique()), start, end
        )
    if pop_df is not None:
        merged = merged.merge(pop_df, on=["admin1_pcode", "period"], how="left")
    else:
        merged["population"] = None
    population_provided = pop_df is not None

    n_provinces = int(merged["admin1_pcode"].nunique()) if not merged.empty else 0
    merge_note = ""
    if iso3 in CHANGED_UNITS:
        merge_note = (
            " For Thailand, Bueng Kan (TH38, split in 2011) is merged into "
            "Nong Khai (TH43) for temporal consistency (Suttirat et al. 2026, p. 5)."
        )
    steps.append(
        f"Loaded bundled monthly Admin1 dengue cases and Open-Meteo ERA5 climate "
        f"for {n_provinces} provinces in {region} ({iso3}).{merge_note} "
        f"Climate values come from one interior representative point per province "
        f"(not an area-weighted raster average)."
    )
    if population_provided:
        pop_meta = REGIONAL_POPULATION_SOURCES[iso3]
        steps.append(
            f"Linked province population: {pop_meta['label']}. Annual values were "
            f"linearly interpolated per province to months, each year anchored at "
            f"31 December (the registration reference date); years missing in the "
            f"source (2004, 2010, 2016) are bridged by this interpolation, and months "
            f"outside the covered years keep the nearest year's value. Bueng Kan (TH38) "
            f"is merged into Nong Khai (TH43) as for the case counts. Calculated "
            f"incidence per 100,000 population per province and month."
        )
    else:
        steps.append(
            f"No province-level population data are bundled for {region} in this "
            f"version (only Thailand), so population and incidence_rate_per_100k "
            f"remain null."
        )
    if admin1_codes:
        selected_names = [unit_name_by_code.get(c, c) for c in admin1_codes]
        if len(admin1_codes) <= 10:
            steps.append(
                f"Selected provinces: {len(admin1_codes)} of {total_units} ({', '.join(selected_names)})."
            )
        else:
            steps.append(
                f"Selected provinces: {len(admin1_codes)} of {total_units}."
            )

    if lags or case_lags or climate_ma_windows:
        if not merged.empty:
            prov_frames = []
            for _, grp in merged.groupby("admin1_pcode", sort=False):
                g = grp.sort_values("period").copy()
                if case_lags:
                    g = add_lagged_case_features(g, case_lags, resolution=resolution)
                if lags:
                    g = add_lagged_climate_features(g, lags, resolution=resolution)
                if climate_ma_windows:
                    g = add_moving_average_climate_features(g, climate_ma_windows, resolution=resolution)
                prov_frames.append(g)
            merged = pd.concat(prov_frames, ignore_index=True).sort_values(
                ["admin1_pcode", "period"]
            ).reset_index(drop=True)
        steps.append(
            "Computed lagged and/or moving-average features strictly per province "
            "(grouped by admin1_pcode, never across province boundaries). Because the "
            "bundled regional climate series start at the first case month without a "
            "prior buffer, the initial months of each province have empty lag columns."
        )

    def clean(value):
        return None if value is None or pd.isna(value) else float(value)

    records: list[PeriodRecord] = []
    for _, row in merged.iterrows():
        case_val = clean(row.get("value"))
        pop_val = clean(row.get("population"))
        incidence_val = None
        if case_val is not None and pop_val is not None and pop_val > 0:
            # Same formula and rounding as the country-level path.
            incidence_val = round((case_val / pop_val) * 100000.0, 3)

        extra_lag_values = {}
        for lag in lags:
            for v_name in ("temperature", "precipitation", "temperature_min", "temperature_max"):
                col = f"{v_name}_lag{lag}"
                if col in row:
                    extra_lag_values[col] = clean(row.get(col))
        for lag in case_lags:
            col = f"cases_lag{lag}"
            if col in row:
                extra_lag_values[col] = clean(row.get(col))
        for w in climate_ma_windows:
            for v_name in ("temperature", "precipitation", "temperature_min", "temperature_max"):
                col = f"{v_name}_ma{w}"
                if col in row:
                    extra_lag_values[col] = clean(row.get(col))

        records.append(
            PeriodRecord(
                period=str(row["period"]),
                admin1_pcode=str(row["admin1_pcode"]),
                admin1_name=str(row["admin1_name"]),
                case_count=case_val,
                population=pop_val,
                incidence_rate_per_100k=incidence_val,
                temperature_mean_c=clean(row.get("temperature_2m_mean")) if "temperature" in variables else None,
                temperature_min_c=clean(row.get("temperature_2m_min")) if "temperature_min" in variables else None,
                temperature_max_c=clean(row.get("temperature_2m_max")) if "temperature_max" in variables else None,
                precipitation_sum_mm=clean(row.get("precipitation_sum")) if "precipitation" in variables else None,
                **extra_lag_values,
            )
        )

    steps.append(
        "Correlations are only computed at country level (pooling provinces would "
        "mix spatial and temporal variation)."
    )

    coverage_data, coverage_step = analyze_data_coverage(
        records=records,
        disease_key=disease_key,
        region=region,
        variables=variables,
        case_data_source="builtin",
        climate_source="open-meteo-era5",
        population_source="dopa-registration" if population_provided else "none",
        start_date=start,
        end_date=end,
        resolution=resolution,
        population_provided=population_provided,
        case_available_range=admin1_case_range(iso3),
        climate_available_range=admin1_climate_range(iso3),
    )
    steps.append(coverage_step)

    # Report provinces with fewer months than requested
    expected_months = len(pd.period_range(start=start.strftime("%Y-%m"), end=end.strftime("%Y-%m"), freq="M"))
    if not merged.empty and expected_months > 0:
        incomplete_notes = []
        for pcode, grp in merged.groupby("admin1_pcode", sort=True):
            with_cases = grp.dropna(subset=["value"])
            if len(with_cases) < expected_months:
                pname = str(grp["admin1_name"].iloc[0])
                if with_cases.empty:
                    incomplete_notes.append(f"{pcode} {pname} (no case data)")
                else:
                    incomplete_notes.append(
                        f"{pcode} {pname} ({len(with_cases)}/{expected_months} months, "
                        f"{with_cases['period'].min()}..{with_cases['period'].max()})"
                    )
        if incomplete_notes:
            steps.append(
                f"Provinces with fewer case-count months than requested ({expected_months}): "
                + "; ".join(incomplete_notes)
                + "."
            )

    return steps, records, resolution, None, None, coverage_data


def run_integration(
    disease_key: str,
    region: str,
    variables: list[str],
    start: date,
    end: date,
    aggregation: str = "native",
    climate_source: str = "open-meteo-era5",
    case_data_source: str = "builtin",
    population_source: str = "worldbank",
    custom_source_url: str | None = None,
    upload_content: bytes | None = None,
    who_indicator_code: str | None = None,
    who_indicator_name: str | None = None,
    climate_upload_content: bytes | None = None,
    custom_population_url: str | None = None,
    population_upload_content: bytes | None = None,
    population_indicator_code: str | None = None,
    population_indicator_name: str | None = None,
    lag_periods: list[int] | None = None,
    case_lag_periods: list[int] | None = None,
    climate_moving_average: list[int] | None = None,
    spatial_level: str = "country",
    admin1_codes: list[str] | None = None,
):
    disease = DISEASES[disease_key]
    steps: list[str] = []
    lags = sorted(list(set(lag_periods or [])))
    case_lags = sorted(list(set(case_lag_periods or [])))
    climate_ma_windows = sorted(list(set(climate_moving_average or [])))

    if spatial_level == "admin1":
        return _run_admin1_integration(
            disease_key=disease_key,
            region=region,
            variables=variables,
            start=start,
            end=end,
            lags=lags,
            case_lags=case_lags,
            climate_ma_windows=climate_ma_windows,
            admin1_codes=admin1_codes,
        )

    coords = REGIONS[region]
    lag_req_str = f", lag_periods={lags}" if lags else ""
    case_lag_req_str = f", case_lag_periods={case_lags}" if case_lags else ""
    ma_req_str = f", climate_moving_average={climate_ma_windows}" if climate_ma_windows else ""
    steps.append(
        f"Received request: disease='{disease.label}', region='{region}', "
        f"variables={variables}, period={start} to {end}, "
        f"aggregation='{aggregation}', scenario='historical'{lag_req_str}{case_lag_req_str}{ma_req_str}."
    )
    steps.append(
        f"Validated region '{region}' and mapped it to a reference "
        f"coordinate (lat={coords['lat']}, lon={coords['lon']}). This demo "
        f"uses one representative point per country as a simplification of "
        f"the gridded, admin-area-resolved approach the full platform targets."
    )

    # WHO GHO indicators are always yearly, regardless of the disease's
    # normal native resolution (e.g. dengue is monthly via OpenDengue but
    # yearly via WHO GHO) — using the source actually queried, not the
    # disease's default, keeps the case/climate join periods aligned.
    native_resolution = "year" if case_data_source == "who_gho" else disease.native_resolution
    resolution = _target_resolution(native_resolution, aggregation)
    start_period = _period_label(pd.Series([pd.Timestamp(start)]), resolution).iloc[0]

    case_start = calculate_buffer_start_date(start, case_lags, resolution)
    if case_lags and case_start < start:
        steps.append(
            f"Applied a {max(case_lags)}-period lag buffer for case data "
            f"(fetching from {case_start} instead of {start}) to compute "
            f"lagged case counts without losing initial observations "
            f"(Suttirat et al. 2026; Colon-Gonzalez et al. 2021)."
        )

    case_df = resolve_case_data(
        disease,
        region,
        case_start,
        end,
        case_data_source,
        custom_source_url,
        upload_content,
        steps,
        who_indicator_code,
        who_indicator_name,
    )

    case_df = case_df.copy()
    has_daily_input = (
        case_data_source in ("custom_upload", "custom_url")
        and len(case_df) > 0
        and (case_df["period_start"].dt.day > 1).any()
    )
    if case_df.empty:
        case_agg = case_df.assign(period=pd.Series(dtype="object"))[["period", "value"]]
    elif resolution == "day" and not has_daily_input and len(case_df) > 0:
        all_days = pd.date_range(start=case_start, end=end, freq="D")
        daily_df = pd.DataFrame({"day": all_days})

        if len(case_df) == 1:
            row = case_df.iloc[0]
            days_in_p = max(len(daily_df), 1)
            daily_val = round(float(row["value"]) / days_in_p, 3) if pd.notna(row["value"]) else None
            daily_df["value"] = daily_val
        else:
            midpoints = []
            rates = []
            for _, row in case_df.iterrows():
                p_start = pd.Timestamp(row["period_start"])
                if native_resolution == "month":
                    days_in_p = int(p_start.days_in_month)
                else:
                    days_in_p = 366 if p_start.is_leap_year else 365
                p_end = p_start + pd.DateOffset(days=days_in_p - 1)
                midpoint = p_start + (p_end - p_start) / 2
                rate = (float(row["value"]) / days_in_p) if (pd.notna(row["value"]) and days_in_p > 0) else 0.0
                midpoints.append(midpoint)
                rates.append(rate)

            rate_series = pd.Series(rates, index=pd.DatetimeIndex(midpoints))
            combined_index = rate_series.index.union(daily_df["day"]).sort_values()
            interpolated = rate_series.reindex(combined_index).interpolate(method="time").bfill().ffill()
            daily_df["rate"] = interpolated.reindex(daily_df["day"]).values
            daily_df["value"] = 0.0

            for _, row in case_df.iterrows():
                p_start = pd.Timestamp(row["period_start"])
                if native_resolution == "month":
                    days_in_p = int(p_start.days_in_month)
                else:
                    days_in_p = 366 if p_start.is_leap_year else 365
                p_end = p_start + pd.DateOffset(days=days_in_p - 1)
                mask = (daily_df["day"] >= p_start) & (daily_df["day"] <= p_end)
                period_slice = daily_df.loc[mask]
                if not period_slice.empty and pd.notna(row["value"]):
                    rate_sum = period_slice["rate"].sum()
                    if rate_sum > 0:
                        scale = float(row["value"]) / rate_sum
                        daily_df.loc[mask, "value"] = (daily_df.loc[mask, "rate"] * scale).round(3)
                    else:
                        daily_df.loc[mask, "value"] = round(float(row["value"]) / len(period_slice), 3)

        daily_df["period"] = daily_df["day"].dt.strftime("%Y-%m-%d")
        case_agg = daily_df[["period", "value"]].copy()
        steps.append(
            f"Applied mass-preserving smooth temporal downscaling to {disease.label} {native_resolution}ly "
            f"surveillance counts to generate continuous daily trajectories while preserving reported {native_resolution}ly totals."
        )
    else:
        case_df["period"] = _period_label(case_df["period_start"], resolution)
        case_agg = case_df.groupby("period", as_index=False)["value"].sum()

    if case_lags:
        case_agg = add_lagged_case_features(case_agg, case_lags, resolution=resolution)
        steps.append(
            f"Added lagged case-count features: lags {', '.join(str(k) for k in case_lags)}."
        )
    if not case_agg.empty:
        case_agg = case_agg[case_agg["period"] >= start_period].copy()

    climate_fetch_resolution = "day" if resolution == "day" else ("month" if resolution == "month" else "year")
    climate_buffer_lags = list(lags) + [w - 1 for w in climate_ma_windows]
    climate_start = calculate_buffer_start_date(start, climate_buffer_lags, resolution)
    if climate_buffer_lags and climate_start < start:
        steps.append(
            f"Applied a {max(climate_buffer_lags)}-period lag buffer for climate data "
            f"(fetching from {climate_start} instead of {start}) to compute "
            f"lagged and/or moving-average variables without losing initial observations (Lowe et al. 2021)."
        )

    if climate_source == "tmd":
        climate_df = fetch_tmd_climate(
            region, variables, climate_start, end, resolution=climate_fetch_resolution
        )
        if any(v in variables for v in ("temperature", "temperature_min", "temperature_max")):
            steps.append(
                "Note: Thai Meteorological Department (TMD) provides precipitation data only; "
                "temperature indicators (mean, min, max) remain null for this source."
            )
    elif climate_source == "custom_upload":
        content_to_use = climate_upload_content or upload_content
        if not content_to_use:
            raise ValueError("No CSV file uploaded for climate data source 'custom_upload'.")
        climate_df = fetch_climate(
            region,
            variables,
            climate_start,
            end,
            source="custom_upload",
            resolution=climate_fetch_resolution,
            upload_content=content_to_use,
        )
        steps.append(
            f"Parsed user-uploaded meteorological CSV dataset for {', '.join(variables)} "
            f"and aligned to {_RESOLUTION_LABEL[climate_fetch_resolution]} resolution."
        )
    else:
        climate_df = fetch_climate(
            region, variables, climate_start, end, source=climate_source, resolution=climate_fetch_resolution
        )
    steps.append(
        f"Retrieved daily {', '.join(variables)} data for {region} from "
        f"{CLIMATE_SOURCES[climate_source]['label']} "
        f"({CLIMATE_SOURCES[climate_source]['citation']}) and aggregated it "
        f"to {_RESOLUTION_LABEL[climate_fetch_resolution]} resolution "
        f"(mean for temperatures; daily minimum/maximum averaged over the period; sum for precipitation)."
    )

    if resolution == "decade":
        climate_df = climate_df.copy()
        climate_df["decade"] = (climate_df["period"].astype(int) // 10 * 10).astype(str) + "s"
        agg = {}
        if "temperature_2m_mean" in climate_df.columns:
            agg["temperature_2m_mean"] = "mean"
        if "temperature_2m_min" in climate_df.columns:
            agg["temperature_2m_min"] = "mean"
        if "temperature_2m_max" in climate_df.columns:
            agg["temperature_2m_max"] = "mean"
        if "precipitation_sum" in climate_df.columns:
            agg["precipitation_sum"] = "mean"
        climate_df = climate_df.groupby("decade", as_index=False).agg(agg).rename(
            columns={"decade": "period"}
        )
        steps.append(
            "Further aggregated the yearly climate and case series into "
            "decades: temperature as the mean of yearly means, precipitation "
            "as the mean annual total, and cases as the decade's total count."
        )

    if lags:
        climate_df = add_lagged_climate_features(climate_df, lags, resolution=resolution)
        steps.append(
            f"Added lagged climate features: lags {', '.join(str(k) for k in lags)}."
        )
    if climate_ma_windows:
        climate_df = add_moving_average_climate_features(
            climate_df, climate_ma_windows, resolution=resolution
        )
        steps.append(
            f"Added moving-average climate features: windows {', '.join(str(w) for w in climate_ma_windows)}."
        )
    if lags or climate_ma_windows:
        # Cut climate series back to requested period start so buffer periods do not appear in output
        climate_df = climate_df[climate_df["period"] >= start_period].copy()

    pop_df = get_population_data(
        region,
        start,
        end,
        resolution=resolution,
        source=population_source,
        custom_source_url=custom_population_url,
        upload_content=population_upload_content,
        indicator_code=population_indicator_code,
    )

    merged = pd.merge(case_agg, climate_df, on="period", how="outer")
    if not pop_df.empty:
        merged = pd.merge(merged, pop_df, on="period", how="left")
    merged = merged.sort_values("period")

    steps.append(
        f"Temporally joined the {disease.label} and climate series on a "
        f"shared {_RESOLUTION_LABEL[resolution]} period key, producing "
        f"{len(merged)} aligned rows."
    )
    if not pop_df.empty:
        if population_source == "custom_upload":
            pop_source_label = "User-uploaded demographic dataset"
        elif population_source == "custom_url":
            pop_source_label = f"User-provided demographic URL: {custom_population_url}"
        elif population_source == "worldbank_indicator":
            pop_source_label = f"World Bank Indicator '{population_indicator_name or population_indicator_code}' ({population_indicator_code})"
        else:
            pop_source_label = POPULATION_SOURCES.get(population_source, {}).get("label", population_source)
        steps.append(
            f"Linked demographic population series for {region} ({pop_source_label}) "
            f"and calculated disease incidence rate per 100,000 population."
        )
        if resolution in ("month", "day"):
            steps.append(
                f"Linearly interpolated the annual population estimates to "
                f"{_RESOLUTION_LABEL[resolution]} values (each year anchored at 1 July), "
                f"so incidence has no artificial step at year boundaries; periods "
                f"outside the available years keep the nearest year's value."
            )

    def clean(value):
        return None if value is None or pd.isna(value) else float(value)

    records = []
    for _, row in merged.iterrows():
        case_val = clean(row.get("value"))
        pop_val = clean(row.get("population"))
        incidence_val = None
        if case_val is not None and pop_val is not None and pop_val > 0:
            incidence_val = round((case_val / pop_val) * 100000.0, 3)

        extra_lag_values = {}
        for lag in lags:
            for v_name in ("temperature", "precipitation", "temperature_min", "temperature_max"):
                col = f"{v_name}_lag{lag}"
                if col in row:
                    extra_lag_values[col] = clean(row.get(col))
        for lag in case_lags:
            col = f"cases_lag{lag}"
            if col in row:
                extra_lag_values[col] = clean(row.get(col))
        for w in climate_ma_windows:
            for v_name in ("temperature", "precipitation", "temperature_min", "temperature_max"):
                col = f"{v_name}_ma{w}"
                if col in row:
                    extra_lag_values[col] = clean(row.get(col))

        records.append(
            PeriodRecord(
                period=row["period"],
                case_count=case_val,
                population=pop_val,
                incidence_rate_per_100k=incidence_val,
                temperature_mean_c=clean(row.get("temperature_2m_mean")),
                temperature_min_c=clean(row.get("temperature_2m_min")),
                temperature_max_c=clean(row.get("temperature_2m_max")),
                precipitation_sum_mm=clean(row.get("precipitation_sum")),
                **extra_lag_values,
            )
        )

    transformation_audit_data = case_df.attrs.get("transformation_audit")
    stat_summary = compute_statistics(records, resolution)
    if stat_summary.correlations:
        sig_corrs = [c for c in stat_summary.correlations if c.significant]
        if sig_corrs:
            sig_desc = ", ".join(
                f"{c.variable} at Lag {c.lag_periods} "
                f"(r={c.pearson_r}, {format_p_value(c.pearson_p)}, n={c.sample_size})"
                for c in sig_corrs[:3]
            )
            steps.append(
                f"Conducted cross-correlation analysis across time lags (Lags 0-3). "
                f"Identified statistically significant associations (Pearson and "
                f"Spearman p < 0.05, at least {MIN_PAIRS_FOR_SIGNIFICANCE} pairs): {sig_desc}."
            )
        else:
            steps.append(
                "Conducted cross-correlation analysis across time lags (Lags 0-3). "
                "No statistically significant bivariate association was detected "
                f"(rule: Pearson and Spearman p < 0.05, at least {MIN_PAIRS_FOR_SIGNIFICANCE} pairs)."
            )

    coverage_data, coverage_step = analyze_data_coverage(
        records=records,
        disease_key=disease_key,
        region=region,
        variables=variables,
        case_data_source=case_data_source,
        climate_source=climate_source,
        population_source=population_source,
        start_date=start,
        end_date=end,
        resolution=resolution,
    )
    steps.append(coverage_step)

    return steps, records, resolution, transformation_audit_data, stat_summary, coverage_data

