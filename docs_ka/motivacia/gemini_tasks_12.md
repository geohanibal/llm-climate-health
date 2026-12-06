# Gemini დავალება — რაუნდი 12: M (პროვინციების მონაცემები API-სა და ფორმაში, მინიმალური)

როგორ გამოიყენო:
- ოთხივე ქვეყნის (THA, LAO, LKA, SLV) შემთხვევები და კლიმატი პროვინციების მიხედვით უკვე
  backend-შია (`load_dengue_admin1`, `load_climate_admin1`, commit `916ae61`), მაგრამ მომხმარებელი
  მათ ვერ იღებს. M ამ მონაცემებს ფორმაში, ცხრილსა და ექსპორტში გამოაჩენს.
- ეს არის **ბოლო ფუნქციური დავალება კოდის გაყინვამდე** (GEGMA §4). ამიტომ მოცულობა შეგნებულად მინიმალურია:
  ახალი ქსელური მოთხოვნები არ კეთდება, პროვინციების მოსახლეობა და ინციდენტობა არ ითვლება
  (ეს ნაშრომში „Ausblick“-ში გადადის).
- მთავარი გადაწყვეტილება: ახალი endpoint არ კეთდება. არსებულ `/api/integrate`-ს ემატება ველი
  `spatial_level` ("country" ან "admin1").
- Gemini CLI-ში ჩასვი ქვემოთ მოცემული ტექსტი. დასრულების შემდეგ Claude-ს უთხარი „შეამოწმე დავალება M“.

---

```
You are working in the repository of a bachelor thesis (LLM-driven ETL platform
for climate and health data). Tasks H, I, K, K4, K5 are done and committed:
province-level (Admin1) monthly dengue cases and Open-Meteo ERA5 climate exist
for THA, LAO, LKA, SLV as bundled files, with loaders
backend/app/services/case_data.py::load_dengue_admin1 and
backend/app/services/climate.py::load_climate_admin1. They are not yet reachable
through the API or the UI. This task (M) makes them reachable, MINIMALLY. It is
the last feature before the code freeze: keep the scope exactly as below.

READ FIRST: GEMINI.md, docs/thesis/CHANGE_DOCUMENTATION_GUIDE.md (follow it),
docs_ka/motivacia/K5_report.md, backend/app/main.py (/api/integrate),
backend/app/models.py (IntegrationRequest, PeriodRecord, DataCoverage),
backend/app/services/etl.py, case_data.py, climate.py, coverage.py,
backend/app/config.py (REGIONAL_CASE_DATA_SOURCES), backend/app/data/*.meta.json
of the admin1 files, frontend/lib/pages/home_page.dart,
frontend/lib/models/integration_request_params.dart, period_record.dart,
frontend/lib/widgets/dataset_table_card.dart,
frontend/lib/services/dataset_export_service.dart.

M.1 — BACKEND (request + integration)
- IntegrationRequest: add
    spatial_level: Literal["country", "admin1"] = "country"
  Default "country" => existing behaviour must stay byte-for-byte the same
  (all existing tests unchanged and green).
- When spatial_level == "admin1", validate (HTTP 400 with a clear message
  otherwise): disease == dengue; region resolves to THA, LAO, LKA or SLV (use
  the existing region -> ISO3 resolution; do not invent a new mapping);
  case_data_source == "builtin"; climate_source == "open-meteo-era5";
  aggregation == "native" (monthly only). custom_upload stays country-only.
- Data: cases from load_dengue_admin1(iso3, start, end) (Bueng Kan merged as
  now), climate from load_climate_admin1(iso3, start, end). NO network calls.
  Join on (admin1_pcode, month). Missing months stay missing (rule A20): never
  fill, never interpolate.
- Output rows: one PeriodRecord per province-month, sorted by admin1_pcode,
  then period, with two extra fields admin1_pcode and admin1_name
  (PeriodRecord already allows extra fields), case_count and the selected
  climate variables in the SAME column names/units as the country level.
  population and incidence_rate_per_100k = null (no province population in
  this version).
- Lags: lag_periods, case_lag_periods and climate_moving_average are computed
  PER PROVINCE (groupby admin1_pcode), never across province boundaries. The
  bundled climate starts at the first case month, so there is no lag buffer:
  the first k months of each province have empty lag columns. Do not fetch a
  buffer; report it (see coverage/steps).
- Steps (the "steps" list shown to the user) must state in plain words:
  provinces used, Bueng Kan -> Nong Khai merge for THA (Suttirat et al. 2026,
  p. 5), climate = one representative point per province (Open-Meteo ERA5, not
  an area average), no province population => no incidence, lag columns empty
  for the first months because no buffer exists.
- Sources/licences: list the case source and climate source exactly as
  recorded in config.py and the admin1 .meta.json files (OpenDengue V1.3,
  HDX COD-AB, Open-Meteo ERA5 CC BY 4.0). Do not invent licence text.
- data_coverage: compute over all province-months; additionally, if any
  province has fewer months than requested, mention which (pcode + name +
  first/last available month) in steps.
- statistical_summary (correlations): set to null in admin1 mode and add one
  step saying correlations are only computed at country level (pooling
  provinces would mix spatial and temporal variation).
- Cache key must include spatial_level.
- LLM explanation: must not break; if it gets the records, give it at most a
  compact summary (number of provinces, months, missing counts), not all rows.

M.2 — FRONTEND (Flutter web)
- Form: a "Spatial level" selector (Country / Provinces), visible and enabled
  ONLY when disease is dengue and the selected region is one of the 4
  countries; otherwise hidden and "country" is sent. Localise the labels in
  every language the app already supports (ka/en/de - check localization.dart).
- Result in admin1 mode: the dataset table and CSV/JSON export include
  admin1_pcode and admin1_name as the first columns. The export metadata
  (FR-25) states spatial_level = admin1 and the sources/licences above.
- The chart and the PDF report must not crash in admin1 mode. Minimal
  acceptable behaviour: hide the case chart in admin1 mode and show a short
  note ("chart only at country level"); the PDF report may print the same note.
- No other UI changes.

M.3 — TESTS (offline; no network)
Backend:
- admin1 THA, 2010-01..2010-12, temperature + precipitation: 76 provinces x 12
  = 912 rows; no TH38 rows; values for one province/month equal the bundled
  CSVs; population/incidence null.
- lag_periods=[1] per province: the first month of EVERY province has an empty
  lag, the second month's lag equals that province's previous month (proves no
  leakage across provinces).
- validation: admin1 with malaria / with Brazil / with nasa-power / with
  aggregation "yearly" -> 400.
- spatial_level omitted -> response identical to before (existing tests).
- a province with missing months stays missing (no filled values).
Frontend:
- selector visible only for dengue + the 4 countries;
- export of an admin1 result has admin1_pcode/admin1_name columns.

Run: backend offline suite (before: 241 passed, 1 deselected) and
`flutter test` + `flutter analyze` (report the numbers before and after).

DOCS: update backend/README.md, docs/TESTING_GUIDE.md and the FR-28 / A8 row in
docs/thesis/RECOMMENDATIONS.md (status: API + UI minimal done; province
population = future work). Follow CHANGE_DOCUMENTATION_GUIDE.md.

Commit nothing, push nothing, do not edit THESIS_KNOWLEDGE_BASE.md.

REPORT docs_ka/motivacia/M_report.md (Georgian explanations, technical names
in English): files changed; design (why one field instead of a new endpoint,
why correlations are off, why no lag buffer); test numbers before/after;
one real example request + the first 5 rows of the response (THA admin1);
screenshots or a short description of the form/table; how Sergi checks it
himself in the browser (step by step); open limitations; proposed KB entry.
Then stop and wait.
```
