# Gemini დავალება — რაუნდი 9: K (რეგიონული კლიმატი, ვარიანტი C)

როგორ გამოიყენო:
- Thomas-მა 2026-11-19-ს დაადასტურა: **ჯერ ვარიანტი C, მერე B** (M6) და **3–4 ქვეყანა საკმარისია** (M2).
- სამუშაო მდგომარეობა დაკომიტებულია (`f2e0850`).
- Gemini CLI-ში ჩასვი ქვემოთ მოცემული ტექსტი. Gemini ჯერ გეგმას გეტყვის, შენ უპასუხე „start“.
- დასრულების შემდეგ Claude-ს უთხარი „შეამოწმე დავალება K“.

სამი ნაწილია (K1 წერტილები, K2 კლიმატის ფაილები, K3 ჩამტვირთავი). API და ფორმა **არ** შედის (ეს დავალება M-ია).

---

```
You are working in the repository of a bachelor thesis (LLM-driven ETL platform
for climate and health data; Python FastAPI backend in backend/, Flutter web
frontend in frontend/).

READ FIRST:
- GEMINI.md, backend/README.md, docs/thesis/CHANGE_DOCUMENTATION_GUIDE.md
  (you MUST follow it)
- docs/thesis/supervisor_meetings/2026-11-19_regionuli_monacemebi_gegma.md
  (options A/B/C, Open-Meteo cost test, grid point counts)
- docs/thesis/supervisor_meetings/2026-11-19_shedegebi.md (decisions M2, M6)
- backend/app/services/climate.py (fetch_climate, _fetch_open_meteo_daily,
  OPEN_METEO_FIELDS, the aggregation rules: temperature = mean of daily
  values, precipitation = sum with min_count=1, timezone UTC)
- backend/app/services/case_data.py (load_dengue_admin1, CHANGED_UNITS)
- backend/scripts/build_dengue_admin1.py and docs_ka/motivacia/I_report.md
  (style to follow: CLI per ISO3, provenance, exclusions documented)
- backend/app/data/admin1_name_map_*.csv, dengue_monthly_admin1_*.csv

GOAL
Monthly climate per province (Admin1) for the countries that already have
regional dengue files: THA, LAO, LKA, SLV. Option C = ONE point per province,
taken from Open-Meteo (ERA5), same variables and the same aggregation as the
existing national climate. The result is a bundled CSV per country, built
offline by a script (like the dengue Admin1 files), so the running web app
spends NO API calls and NO LLM tokens for it.

RULES
1. Do NOT commit, push, or edit docs/thesis/THESIS_KNOWLEDGE_BASE.md. Put a
   proposed KB entry at the end of your report.
2. Never invent data, codes, coordinates, sources or licences. Every source
   needs a URL + the date you read it. If unsure, write "not verified".
3. Existing behaviour must not change. All existing tests must pass:
   backend/.venv/Scripts/python.exe -m pytest -q (report the numbers).
   Tests must NOT call the internet (mock requests). If pytest hangs, stop.
4. Gaps are never filled (rule A20). Missing days/months stay missing.
5. New third-party packages only for the offline scripts, in a new file
   backend/requirements-scripts.txt (pinned versions). The web app's
   backend/requirements.txt must not change (keep the Docker image small).
6. Before you start, explain your plan to Sergi in Georgian (3-5 lines) and
   wait for "start".

K1 — ONE POINT PER PROVINCE: backend/scripts/build_admin1_points.py
- CLI: python backend/scripts/build_admin1_points.py THA [LAO LKA SLV]
- Province borders: HDX COD-AB administrative boundaries (licence CC BY-IGO,
  already used for the P-codes). Find the Admin1 GeoJSON/Shapefile resource
  through the HDX CKAN API (package_show, dataset "cod-ab-<iso3 lowercase>");
  print and record the exact resource URL and the date.
- For each Admin1 polygon compute shapely `representative_point()` (a point
  guaranteed INSIDE the polygon; do NOT use the centroid, it can fall outside
  for concave shapes or in the sea).
- Changed units (CHANGED_UNITS in case_data.py, Thailand TH38 Bueng Kan ->
  TH43 Nong Khai): the point for the target unit must come from the UNION of
  both polygons, so the merged unit matches the merged case data.
- Only P-codes that appear in dengue_monthly_admin1_<ISO3>.csv are needed.
  Report every P-code that is in the case file but not in the borders, and
  the other way round. Do not match by name.
- Output: backend/app/data/admin1_points_<ISO3>.csv with columns
  admin1_pcode, admin1_name, lat, lon (rounded to 4 decimals), method
  ("representative_point" or "representative_point_of_union"),
  plus backend/app/data/admin1_points_<ISO3>.meta.json (source URL, licence,
  retrieved date, script version).

K2 — MONTHLY CLIMATE PER PROVINCE: backend/scripts/build_climate_admin1.py
- CLI: python backend/scripts/build_climate_admin1.py THA --start 2003-01-01
  --end 2022-12-31 (defaults: the min/max month of the country's dengue file).
- Refactor first, without changing behaviour: move the daily -> period
  aggregation in climate.fetch_climate into a public function
  `aggregate_daily(daily: pd.DataFrame, resolution: str) -> pd.DataFrame`
  that fetch_climate calls. The script MUST use the same function and the
  same Open-Meteo request (same daily fields, timezone UTC), so national and
  regional values are computed identically. Add a test that fetch_climate
  output is unchanged.
- Variables: all variables the national Open-Meteo source supports in
  OPEN_METEO_FIELDS.
- DISK CACHE + RESUME (important, Thomas asked about not repeating work):
  save every raw Open-Meteo JSON response to
  backend/.cache/open_meteo/<ISO3>/<pcode>_<start>_<end>.json (add
  backend/.cache/ to .gitignore). On a re-run, provinces with a cached
  response are NOT requested again.
- Rate limit: the free Open-Meteo API has per-minute, per-hour and per-day
  limits (read and cite https://open-meteo.com/en/terms with the date). Read
  the response header X-RateLimit-Cost (it was present in our test, see the
  regional plan) and log it. On HTTP 429: stop cleanly, print how many
  provinces are done and how many are left, and tell the user to re-run
  later (the cache makes the re-run continue where it stopped). Never retry
  in a tight loop.
- Output: backend/app/data/climate_monthly_admin1_<ISO3>.csv with columns
  admin1_pcode, admin1_name, month (YYYY-MM-01), then one column per
  variable (same names as the national dataset), plus a .meta.json (source
  "Open-Meteo Historical Weather API (ERA5)", licence text exactly as in
  config.py for open-meteo-era5, point file used, period, retrieved date,
  total X-RateLimit-Cost).
- Run it for real for THA (2003-01-01..2022-12-31) if the quota allows and
  commit nothing; report the cost header sum and the number of rows
  (expected 76 provinces x 240 months = 18,240 rows if no gaps). If the
  quota stops you, report how far it got. Then the other three countries
  only if quota remains.

K3 — LOADER: load_climate_admin1(iso3, start, end) in services/climate.py
- Same style and validation as case_data.load_dengue_admin1 (alpha-3 check
  before any path is built, mtime-keyed lru_cache, ValueError if no file).
- Returns admin1_pcode, admin1_name, month, <variables> within [start, end].
- Tests with a small fixture CSV (no internet): filtering, unknown ISO3,
  path-injection attempt, missing months stay missing.
- Not in this task: joining with the case data, API, form (task M).

REPORT docs_ka/motivacia/K_report.md (Georgian explanations, technical names
in English): files changed; what and why; the HDX resource URLs and dates;
P-code mismatches per country; real run results (rows, cost, time, stopped
or complete); how Sergi can check it himself (exact commands + expected
output, e.g. count rows per province with pandas); test numbers before and
after; open questions; proposed KB entry. Then stop and wait.
```
