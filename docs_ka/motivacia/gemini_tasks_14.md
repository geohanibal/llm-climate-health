# Gemini დავალება, რაუნდი 14: L-THA (ტაილანდის პროვინციების მოსახლეობა და ინციდენტობა)

როგორ გამოიყენო:
- M და M2 დასრულებულია. Admin1 რეჟიმში ჯერ `population` და `incidence_rate_per_100k` ცარიელია.
- სერგის გადაწყვეტილება (2026-12-07): პროვინციების მოსახლეობა **მხოლოდ ტაილანდისთვის**. LAO, LKA და SLV
  Ausblick-ში რჩება.
- წყარო: DOPA-ს რეგისტრირებული მოსახლეობა (ზუსტად ის, რასაც Suttirat et al. 2026 იყენებს, BORA). BORA-ს და
  data.go.th-ის პორტალები გერმანიიდან არ იხსნება (DNS შეცდომა / 403). ამიტომ ვიღებთ NSO-ს სტატისტიკის
  წელიწდეულიდან (Statistical Yearbook Thailand, Table „Population from Registration Record by Region, Province
  and Sex“). ცხრილის წყაროდ იქ DOPA წერია.
- შემოწმებულია (2026-12-07): 2024 და 2025 წლის გამოცემებში ცხრილი ცალკე PDF-ია. ძველი გამოცემები
  ფლიპბუქებია, მაგრამ მათ `basic-html` გვერდებზე ტექსტი ამოღებადია, ანუ OCR არ სჭირდება.
- იმავე დავალებაში შედის მცირე შესწორება: იქ, სადაც მოსახლეობა არ არის (LAO/LKA/SLV), ხარვეზის მიზეზი
  „unknown“-ის ნაცვლად „not_provided_by_source“ უნდა იყოს და „Search population sources“ ღილაკი აღარ
  უნდა ჩანდეს.
- მოსალოდნელი დრო: 2–3 დღე. Gemini CLI-ში ჩასვი ქვემოთ მოცემული ტექსტი. დასრულების შემდეგ Claude-ს
  უთხარი „შეამოწმე დავალება L-THA“.

---

```
You are working in the repository of a bachelor thesis (LLM-driven ETL platform
for climate and health data). Tasks M and M2 are done: spatial_level="admin1"
returns monthly dengue cases + ERA5 climate per province for THA, LAO, LKA, SLV,
but population and incidence_rate_per_100k are always null there.

GOAL: add annual registered population per province for THAILAND ONLY
(2003-2022), interpolate it to months, and compute incidence per 100,000 in
admin1 mode. Other countries stay without population, but their gap must be
reported correctly. Keep the scope exactly as below.

READ FIRST: GEMINI.md, docs/thesis/CHANGE_DOCUMENTATION_GUIDE.md (follow it),
docs_ka/motivacia/M_report.md, docs_ka/motivacia/M2_report.md,
backend/app/services/etl.py (_run_admin1_integration and the country path
around the incidence computation), backend/app/services/population.py
(_interpolate_annual_population), backend/app/services/coverage.py,
backend/app/services/case_data.py (load_dengue_admin1, CHANGED_UNITS),
backend/app/data/admin1_name_map_THA.csv, admin1_points_THA.csv,
climate_monthly_admin1_THA.meta.json, backend/scripts/build_climate_admin1.py
(pattern for build scripts, cache and .meta.json), backend/tests/test_api_admin1.py,
frontend/lib/widgets/data_coverage_card.dart.

SOURCE (do not use any other source; never invent or estimate numbers)
- Statistical Yearbook Thailand, National Statistical Office (NSO), table
  "Population from Registration Record by Region, Province and Sex" (Table 1.5
  in the 2024 and 2025 editions; the number may differ in older editions).
  The table credits the Department of Provincial Administration (DOPA),
  Ministry of Interior. Registration figures refer to 31 December of the year
  printed in the table title.
- Known URLs (verified 2026-12-07):
  * 2025 edition (data 2024):
    https://www.nso.go.th/public/e-book/Statistical-Yearbook/SYB-2025_webPage/File%20SYB/2025/1/T%201.5%202025.pdf
  * 2024 edition (data 2023): same pattern with 2024.
  * Older editions are flipbooks with text pages under
    .../Statistical-Yearbook/SYB-<edition>/files/assets/basic-html/page<N>.html
    e.g. SYB-2547 (= 2004 edition, Buddhist year) page20.html is the chapter
    intro "Population and Housing Statistics". Later editions use Gregorian
    folder names (e.g. SYB-2012, SYB-2019). Discover the exact page per edition.
- Needed: data years 2003-2022 (= editions 2004-2023). ALWAYS take the data year
  from the table title, never assume edition-1.
- If one year cannot be obtained, leave it out and record why; interpolation
  covers single missing years. Do not fill it by hand.
- Polite crawling: one request at a time, >= 1 s pause, cache every raw page
  under backend/.cache/nso_yearbook/ (gitignored like .cache/open_meteo) so a
  re-run makes no network requests.

L1 - BUILD SCRIPT backend/scripts/build_population_admin1_THA.py
- Downloads (or reads from cache) each edition's table, parses province rows
  (Total column only) and the national total row.
- Maps names to admin1_pcode with an EXPLICIT mapping table
  backend/app/data/population_name_map_THA.csv (yearbook_name, admin1_pcode,
  note) - every spelling variant listed once, no silent fuzzy matching. Any
  unmapped name stops the script with an error.
- Bueng Kan (TH38, exists from 2011): add its population to Nong Khai (TH43)
  for every year, exactly like the case data (Suttirat et al. 2026, p. 5).
  Output therefore has 76 units for every year.
- VALIDATION (script fails if a hard check fails):
  * hard: sum of all provinces (before the TH38 merge) == national total row of
    the same table, exactly; print any difference with year and edition.
  * hard: 76 units per year after the merge; no duplicates; all pcodes exist in
    admin1_points_THA.csv.
  * soft (warning, listed in meta): a province changes by more than 5 % from the
    previous year. Expect a break around 2004 (DOPA corrected double counting) -
    report, do not "fix".
- Output backend/app/data/population_annual_admin1_THA.csv with columns
  iso3, admin1_pcode, admin1_name, year, population, source_edition, source_table
- Output population_annual_admin1_THA.meta.json: source + publisher (NSO,
  data DOPA), list of URLs used per year (edition, page/table), retrieval date,
  reference date "31 December", years covered and missing years with reason,
  validation results (national-total check per year, soft warnings),
  licence: quote the NSO terms only if you find them on nso.go.th with URL;
  otherwise write "licence not stated on the source page (checked <date>)".

L2 - INTEGRATION (admin1 mode, THA only)
- Loader in population.py (or case_data.py, follow the existing structure):
  load_population_admin1(iso3) -> DataFrame or None if no file for that iso3.
- Interpolation: reuse _interpolate_annual_population per province. Add an
  optional parameter for the anchor date (default stays 1 July, so the country
  path is unchanged); DOPA figures are anchored at 31 December of their year.
  Outside the covered years keep the nearest value (existing behaviour).
- incidence_rate_per_100k = cases / population * 100000, rounded exactly like
  the country path (reuse the same code if possible). Null if either is null.
- Steps: for THA replace the sentence "No province-level population data are
  bundled..." with one stating source (NSO Statistical Yearbook, data DOPA,
  registered population on 31 December), years covered, interpolation (linear,
  anchored at 31 December), Bueng Kan merge. LAO/LKA/SLV keep a sentence that
  province population is not provided in this version.
- Sources/licences list in the response (as built in M) gets the population
  source for THA.
- Cache keys: no change needed unless the response shape depends on new inputs.

L3 - GAP REASON FIX (all four countries)
- In admin1 mode analyze_data_coverage receives population_source="worldbank",
  which is wrong. Pass the real source (THA) or a value meaning "none".
- When admin1 population is not provided (LAO/LKA/SLV), the coverage entries for
  population and incidence_rate_per_100k must get reason "not_provided_by_source"
  and must not appear in the "Checked data completeness" step as gaps (same
  pattern as TMD temperature). The frontend already hides the "Search population
  sources" button for that reason (data_coverage_card.dart:127) - verify, do not
  change the frontend unless needed.
- Country mode must stay exactly as it is.

L4 - TESTS (offline, no network)
- Build script: unit tests on small fixture text (one parsed table with 3
  provinces + total; name mapping error; total mismatch fails; TH38 merge).
- admin1 THA 2010, admin1_codes ["TH10","TH50"]: population not null in all 24
  rows; incidence == round(cases / population * 1e5, same rounding); July and
  December values consistent with the 31-Dec anchor (Dec 2010 == annual 2010).
- admin1 THA 2012 with TH43: population equals Nong Khai + Bueng Kan from the CSV.
- admin1 LKA: population and incidence null; coverage reason
  "not_provided_by_source" for both; the completeness step does not list them.
- country mode Thailand: identical output to before (regression).
- Data file: 76 units x every covered year; every year passes the national
  total check (read from meta).
Run: backend offline suite (before: 253 passed, 1 deselected) and flutter test
(before: 95) + flutter analyze (before: 23 pre-existing infos, 0 new allowed).

DOCS: update backend/README.md (data files + build script), docs/TESTING_GUIDE.md,
the L row / A3 in docs/thesis/RECOMMENDATIONS.md. Commit nothing, push nothing,
do not edit THESIS_KNOWLEDGE_BASE.md or anything under docs/thesis/arbeit/.

REPORT docs_ka/motivacia/L_THA_report.md (Georgian explanations, technical names
in English):
- files changed; design decisions;
- table: data year -> edition -> URL/page -> national total -> check passed;
- missing years and why; soft warnings (> 5 % jumps) with years;
- three example values Sergi can check by hand against the yearbook
  (province, year, edition, page, number);
- licence finding (quoted, with URL) or "not found";
- test numbers before/after;
- how Sergi checks it in the browser (step by step, localhost:8000);
- proposed KB entry.
Then stop and wait.
```
