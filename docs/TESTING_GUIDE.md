# Testing Guide — LLM-Climate-Health

This document is for anyone evaluating the platform (e.g. for the thesis
defense) who wants to verify it actually works, both by running its
automated test suites and by exercising every feature by hand. It assumes
no prior familiarity with the codebase.

## 1. What you're testing

LLM-Climate-Health is an ETL platform: a user describes a disease, a
region, a time span, and which climate variables matter (either through a
form or in plain language, parsed by an LLM), and the platform retrieves,
harmonizes, and joins disease case-count data with climate (reanalysis)
data into one dataset, with a plain-language explanation of what was done.
It is not a prediction tool. The validated case is **dengue in Thailand**
(OpenDengue case counts + ERA5 reanalysis climate data); malaria and
cholera are also wired up via WHO GHO data.

Two ways to test it, both covered below:

- **The deployed URL** Sergi shares with you — nothing to install, but the
  free-tier host sleeps after ~15 minutes idle and takes ~30-50s to wake up
  on the first request.
- **Running it locally** — Section 2 below. Needed anyway to run the
  automated test suites.

## 2. Running it locally

Requirements: Python 3.12+, Flutter (stable channel), and optionally a
[free Gemini API key](https://aistudio.google.com/apikey) — the platform
runs without one, just with the AI-assisted parsing/explanation features
degraded (see §5).

```bash
# Terminal 1 — backend
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -r requirements.txt
copy .env.example .env        # Windows; `cp` on macOS/Linux — then optionally fill in GEMINI_API_KEY
uvicorn app.main:app --port 8000 --reload

# Terminal 2 — frontend
cd frontend
flutter pub get
flutter run -d chrome --web-port=5173
```

The frontend opens in Chrome at `http://localhost:5173` and talks to the
backend at `http://127.0.0.1:8000` by default.

## 3. Running the automated test suites

Both suites are self-contained: they mock every external API (Open-Meteo,
NASA POWER, WHO GHO, HDX, Gemini, TMD) except for one deliberately
network-dependent backend test, so a normal run needs no API keys and, for
the fast/offline command below, no internet access either.

### Backend (pytest)

```bash
cd backend
python -m venv .venv          # skip if you already created one in §2
.venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt

pytest -m "not network"       # fast, fully offline — what CI would run
pytest                        # everything, including one live Open-Meteo call
```

Expected result: `pytest -m "not network"` reports **271 passed, 1 deselected**; the full
`pytest` run reports **272 passed** (the extra one is
`test_integrate_end_to_end_dengue_thailand`, which needs internet access to
reach the real Open-Meteo API — it's the only test in the suite that does).

### Frontend (flutter test)

```bash
cd frontend
flutter pub get               # skip if you already ran this in §2
flutter test
flutter analyze
```

Expected result: `flutter test` reports **101 passed**, `flutter
analyze` reports no errors in application code.

### What's covered

- **Backend**: every endpoint (`/api/health`, `/api/options`,
  `/api/parse-request`, `/api/integrate`, `/api/integrate/upload`,
  `/api/search-case-sources`, `/api/compare-sources`, `/api/compare-sources/upload`), every validation branch (unknown
  disease/region, invalid date range, future end date, climate-source/region
  mismatch, missing custom-source fields), the full case-data pipeline (all
  four sources: builtin CSV, custom URL, custom upload, WHO GHO, plus the
  subnational Admin1 monthly dengue loader `load_dengue_admin1` for `THA`,
  `LAO`, `LKA`, and `SLV` with HDX COD-AB P-codes and optional Bueng Kan
  `TH38` → Nong Khai `TH43` boundary harmonisation per Suttirat et al. 2026,
  p. 5, FR-28 Part 1), climate
  data aggregation (`aggregate_daily`, Open-Meteo, NASA POWER, TMD, including missing-data
  edge cases, plus the subnational Admin1 monthly climate loader `load_climate_admin1`
  with alpha-3 path-injection checks and A20 gap preservation, and offline pacing /
  daily-budget / retry / atomic-cache / cost-ledger tests for `build_climate_admin1.py` in
  `test_build_climate_admin1.py`, parser / Bueng Kan merge / national-total / data-file tests for
  `build_population_admin1_THA.py` in `test_build_population_admin1_THA.py` (Task L-THA), and end-to-end `/api/integrate` `spatial_level="admin1"` tests
  in `test_api_admin1.py` (912 rows for THA 2010, no TH38, per-province lags with no cross-province
  leakage, 400 validation, A20 missing-month preservation, `GET /api/admin1-units`, and `admin1_codes`
  province filtering + `TH38` / unknown-code / country-mode validation), FR-28 / Tasks H–M2), population alignment (linear interpolation of annual values
  to monthly/daily: no January jump, July = annual value, constant outside
  the available years, missing middle year interpolated), climate feature
  lag generation (`lag_periods`, lags 1..6, column naming `<variable>_lag<k>`),
  case-count lag generation (`case_lag_periods`, lags 1..6, column naming
  `cases_lag<k>`, candidate FR-29 / A1b per Suttirat et al. 2026, pp. 9–10 and
  Colón-González et al. 2021, p. 9), moving-average climate lag generation
  (`climate_moving_average`, windows 2..6, column naming `<variable>_ma<w>`,
  candidate FR-30 per Colón-González et al. 2021, p. 9), lag buffers prior to
  `start_date` for both climate and case data ensuring no initial-row data loss
  (Lowe et al. 2021) and strict `NaN/null` propagation across missing periods
  (rule A20), reproducible national dengue verification (`build_dengue_national.py`,
  A13 / J3), deterministic data coverage & gap detection (FR-26), alternative source comparison (FR-27: Pearson r, mean difference, MAD, rel MAD%, seasonal cycle note, resolution mismatch check), the lagged-correlation
  significance rule (at least 10 pairs and Pearson AND Spearman p < 0.05;
  regression test for 3-pair samples where Spearman p = 0.0), the in-memory cache, and the Gemini-backed parsing/
  explanation logic (both success and graceful-fallback paths).
- **Frontend**: every model's JSON decoding (including malformed/partial
  backend responses), the request form's region/source-compatibility logic
  and validation, the world-map region picker, the API client (including
  its multipart file-upload path and error handling), and the CSV/JSON/PDF
  export logic, including the provenance metadata (FR-25: JSON
  `{metadata, data}`, CSV plus separate `_metadata.json`, licences, system
  version, covered case period), lag columns in the CSV, the data completeness card (FR-26), and the alternative source comparison dialog with sparklines (FR-27).

## 4. Manual walkthrough

With the app open (locally or via the deployed URL), work through this in
order — it touches every major feature.

1. **Health check.** `GET /api/health` (e.g. open
   `http://127.0.0.1:8000/api/health` in a new tab) should return
   `{"status": "ok"}`.

2. **AI-assisted request parsing.** In the "Describe what you need" free-text
   box at the top, type something like _"dengue in Thailand from 2015 to
   2023, yearly"_ and submit. If a `GEMINI_API_KEY` is configured, the form
   below prefills with disease=Dengue, region=Thailand, and the given dates,
   with a short note on any assumptions made. Without a key configured, this
   instead shows a clear message that AI-assisted parsing isn't available —
   the form itself remains fully usable manually either way.

3. **Region picker.** Click the globe icon next to the region field to open
   the map dialog. Countries with real built-in data for the selected
   disease are shaded; clicking one — or a marker dot, for small countries
   without a visible polygon — selects it and enables "Use this region".

4. **Source compatibility filtering.** Switch the disease dropdown between
   Dengue/Malaria/Cholera and watch the region field, the climate-source
   dropdown, and the case-data-source dropdown all adjust to what's actually
   available — e.g. the "TMD" climate source only appears when the region is
   Thailand, and "Built-in scientific source" disappears for a disease/region
   combination with no real data.

5. **Coverage-window warning.** Pick Disease=Dengue, Region=Italy, and a date
   range before 2024 (e.g. 2015-01 to 2020-01). You should see an amber
   warning that Italy's built-in dengue data only covers 2024-2025 and this
   date range won't overlap it — the query still runs (climate data comes
   back, case counts come back empty), it's advisory rather than blocking.

6. **Run the validation case.** Set Disease=Dengue, Region=Thailand, dates
   2015-01 to 2023-12, both climate variables checked, source=Open-Meteo
   ERA5 + Built-in, and click "Run integration". You should get: a
   step-by-step pipeline trace, a plain-language explanation, a chart and
   data table of monthly case counts + temperature + precipitation, and two
   source citations.

7. **TMD (Thailand-only) climate source.** Switch the climate source to
   "Thai Meteorological Department (TMD)" with region=Thailand and run
   again. Without `TMD_API_UID`/`TMD_API_UKEY` configured, this correctly
   fails with a clear "TMD_API_UID/TMD_API_UKEY are not configured" error
   (502) rather than a generic failure — this is expected unless those
   credentials have been set up (see §5). To see it actually return data,
   set `TMD_API_UID=demo` / `TMD_API_UKEY=demokey` (TMD's own published
   demo pair, no registration needed) and pick a date range inside the
   current year — that tier only ever returns the current year's
   already-elapsed months, not historical data.

8. **Custom case-data sources.** Switch the case-data source to "Custom URL"
   and paste a link to any CSV with a recognizable date and case-count
   column (e.g. from the WHO GHO/HDX search results — see next point), or to
   "Uploaded file" and pick a local CSV. Both should run the same pipeline
   using your data instead of the built-in source.

9. **Live source search.** Switch the case-data source to "WHO GHO" — a
   search dialog opens automatically. Search for a term like "malaria" and
   pick a result; the indicator gets wired in as the case-data source for
   the next run.

10. **Export.** After a successful run, use the download buttons to export
    the dataset as CSV, as JSON, and as a PDF report; check that each file
    opens and contains the expected columns/sections. The CSV download
    must produce **two** files (`…csv` and `…_metadata.json`); the JSON file
    must start with a `metadata` block that names region, sources,
    licences, processing steps, `retrieved_at`, `exported_at` and
    `system_version`. The PDF ends with "Licences / terms of use" and
    "System version".

11. **Error handling.** Try: an end date in the future (rejected with a
    clear message), a disease/region combination with no data (the
    "no built-in data" message, prompting a custom source instead).

12. **Lagged climate predictors, lagged case counts, and moving-average climate predictors (API).** Send a POST request to `/api/integrate`
    with `"lag_periods": [1, 3]`, `"case_lag_periods": [1, 2]`, and `"climate_moving_average": [3]` (e.g. for Thailand Dengue 2019-01 to 2019-06).
    Verify in the response JSON that records contain `temperature_lag1`, `temperature_lag3`, `cases_lag1`, `cases_lag2`, `temperature_ma3`, and `precipitation_ma3`, that the initial row `2019-01` has non-null lag and moving-average values thanks to the automatic climate and case lag buffers (Lowe et al. 2021; Suttirat et al. 2026; Colón-González et al. 2021), and that the pipeline steps visibly report the lag buffers and feature additions.

13. **Data completeness and gap detection (FR-26).** Request dengue for Thailand
    from 2005-01 to 2010-12 (monthly). OpenDengue for Thailand only starts in 2009-01,
    so the first 48 of 72 months (2005-01 – 2008-12) have no case counts.
    Verify that:
    - A `Data Completeness & Gaps` warning card appears above the chart.
    - It explains that case data is missing for 48 of 72 periods (66.7%), gives the
      exact missing range, and states the deterministic reason (`outside_source_coverage`
      with available range 2009-01 – 2023-12).
    - It offers one-click action buttons: "Search other case-data sources" (opens
      `SourceSearchDialog`) and "Adjust period to available data" (pre-fills 2009-01
      to 2010-12 in the form without auto-submitting).
    - The exported metadata JSON and PDF report contain the `data_coverage` breakdown.

14. **Alternative source comparison (FR-27 / A19).** After running an integration
    (e.g. Thailand Dengue with Open-Meteo ERA5), click the `Compare sources`
    button next to the download bar:
    - **Climate comparison:** Select an alternative climate source (Open-Meteo ERA5,
      NASA POWER MERRA-2, TMD if configured for Thailand, or an uploaded CSV).
    - **Disease cases comparison:** Switch to "Disease/Case Sources" and pick Source B:
      - Search and pick a WHO GHO indicator via the search dialog (runs both sources
        at yearly resolution on complete calendar years only; partial years are
        excluded and listed in `excluded_years`, without disaggregation).
      - Specify a custom CSV URL.
      - Upload a custom epidemiological CSV file (via `POST /api/compare-sources/upload`).
    - Click `Compare`. The backend runs deterministic integration for both sources
      bypassing LLM generation.
    - Inspect the side-by-side metrics: Pearson correlation coefficient r,
      mean difference ($B - A$), Mean Absolute Difference (MAD), and relative MAD%.
    - Observe the verdict chip (e.g. "Very similar" or "Similar") and the
      domain notes explaining the shared seasonal cycle (climate) or surveillance definitions (cases).
    - Review the sparkline overlay showing both normalized series together.

## 5. Configuration reference

| Variable                       | Required? | Effect if unset                                                                                                                                                 |
| ------------------------------ | --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GEMINI_API_KEY`               | No        | AI-assisted parsing (§4.2) shows an unavailable message; explanations fall back to a static description (`explanation_source: "fallback"` in the API response). |
| `GEMINI_MODEL`                 | No        | Defaults to `gemini-flash-lite-latest`.                                                                                                                         |
| `TMD_API_UID` / `TMD_API_UKEY` | No        | The TMD climate source (§4.7) fails with a clear error; Open-Meteo and NASA POWER are unaffected.                                                               |

Set these in `backend/.env` (copy `backend/.env.example`) for local runs, or
in the hosting provider's environment-variable settings for the deployed
instance.

## 6. Quick API reference

```bash
BASE=http://127.0.0.1:8000   # or the deployed URL

curl "$BASE/api/health"
curl "$BASE/api/options"
curl "$BASE/api/search-case-sources?disease=malaria&region=Kenya"

curl -X POST "$BASE/api/integrate" \
  -H "Content-Type: application/json" \
  -d '{"disease":"dengue","region":"Thailand","variables":["temperature","precipitation"],"start_date":"2020-01-01","end_date":"2020-06-01"}'
```

## 7. Known limitations (by design, not oversights)

- **No automatic gap filling (A20)** — the platform detects data gaps and suggests alternative sources (FR-26), but deliberately never merges or interpolates missing values from a secondary source automatically. As discussed in Clarke et al. 2024, different sources often use incompatible case definitions (e.g. all suspected dengue cases vs. confirmed/DHF cases) or temporal resolutions (annual vs. monthly). Merging them silently would create artificial jumps and violate dataset transparency (NFR-01/FR-18).
- **TMD's demo credential tier only returns the current year** — a
  registered (non-demo) account may unlock historical years, but that's
  unverified without one; see `backend/app/services/tmd.py`'s module
  docstring for everything else discovered from a real live response.
- **The coverage-window warning (§4.5) is advisory, not enforced** — the
  backend deliberately still runs an out-of-window query rather than
  rejecting it, so a user can still explore what data does exist.
- **Population after the last source year is held constant** — months after
  the last year of a population source keep that year's value (e.g. Thai
  provinces in 2023 keep the 31 Dec 2022 value). The processing steps say so,
  but the completeness card counts these months as present, not as a gap.
- **CSV exports carry no attribution themselves** — sources and licences are
  in the JSON export and the PDF report; a CSV shared alone loses them.
- **One backend test needs internet access** —
  `test_integrate_end_to_end_dengue_thailand` is the only test that calls a
  real external API (Open-Meteo); everything else mocks its network calls.
