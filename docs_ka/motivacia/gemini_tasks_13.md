# Gemini დავალება — რაუნდი 13: M2 (კონკრეტული პროვინციების არჩევა ფორმაში)

როგორ გამოიყენო:
- M დასრულებული და დაქომიტებულია (`74a7397`): „Provinces“ რეჟიმში ქვეყნის ყველა პროვინცია ბრუნდება.
- სერგის გადაწყვეტილება (2026-12-07): მომხმარებელმა კონკრეტული პროვინციებიც უნდა შეძლოს მონიშვნა,
  რომ Excel-ში გაფილტვრა არ დასჭირდეს. ეს გამომდინარეობს მიზნიდან „პროგრამირების გარეშე“.
- ეს არის ბოლო ცვლილება კოდის გაყინვამდე. მოცულობა მცირეა.
- Gemini CLI-ში ჩასვი ქვემოთ მოცემული ტექსტი. დასრულების შემდეგ Claude-ს უთხარი „შეამოწმე დავალება M2“.

---

```
You are working in the repository of a bachelor thesis (LLM-driven ETL platform
for climate and health data). Task M is done and committed (74a7397):
IntegrationRequest.spatial_level = "admin1" returns ALL provinces of THA, LAO,
LKA or SLV. The author decided that users must also be able to pick specific
provinces in the form. This is the last change before the code freeze: keep the
scope exactly as below.

READ FIRST: GEMINI.md, docs/thesis/CHANGE_DOCUMENTATION_GUIDE.md (follow it),
docs_ka/motivacia/M_report.md, backend/app/main.py, backend/app/models.py,
backend/app/services/etl.py (_run_admin1_integration), case_data.py,
backend/app/data/admin1_points_<ISO3>.csv, backend/tests/test_api_admin1.py,
frontend/lib/widgets/request_form_card.dart, frontend/lib/core/localization.dart,
frontend/lib/models/integration_request_params.dart, frontend/lib/services/api_client.dart.

M2.1 — BACKEND
- New endpoint GET /api/admin1-units?region=<region name> returning
  [{"admin1_pcode": "...", "admin1_name": "..."}] sorted by admin1_name, for the
  units that actually appear in the integration output (for THA: 76 units, TH38
  Bueng Kan NOT listed because it is merged into TH43 Nong Khai). Build it from
  the bundled files (no network); 400 for regions without Admin1 data.
- IntegrationRequest: add admin1_codes: list[str] | None = None.
  * None or empty = all provinces (current behaviour, unchanged).
  * Otherwise: only admin1 mode may use it (400 if spatial_level == "country");
    every code must be one of the codes from /api/admin1-units for that region
    (400 listing the unknown codes). Deduplicate and sort.
  * In _run_admin1_integration, filter to these codes BEFORE lags are computed
    (lags stay per province; filtering does not change any value).
  * TH38 sent explicitly -> 400 with a message that Bueng Kan is merged into
    Nong Khai (TH43) following Suttirat et al. (2026, p. 5).
- Add one step: "Selected provinces: <n> of <total> (<names>)" (names only if
  n <= 10, else just counts).
- Cache key must include the sorted admin1_codes.

M2.2 — FRONTEND
- Spatial level selector gets three options (localised ka/en/de):
  Country / All provinces / Selected provinces.
  * "All provinces" = spatial_level "admin1", admin1_codes null.
  * "Selected provinces" = shows a searchable multi-select list loaded from
    /api/admin1-units (checkboxes, a search field, "select all" / "clear"
    buttons, a counter "3 of 76 selected"). Run integration is disabled with a
    short hint while 0 provinces are selected.
- Changing the region resets the selection and reloads the list.
- No other UI changes.

M2.3 — TESTS (offline)
Backend:
- /api/admin1-units Thailand -> 76 units, no TH38, contains TH10 Bangkok;
  Brazil -> 400.
- admin1 THA 2010 with admin1_codes ["TH10","TH50"] -> 24 rows, only these two
  codes, values equal to the all-provinces response for the same rows
  (including lag1 when lag_periods=[1]).
- unknown code -> 400; TH38 -> 400 with the Bueng Kan message;
  admin1_codes with spatial_level "country" -> 400.
- admin1_codes omitted -> identical to the current M behaviour.
Frontend:
- three options visible only for dengue + the 4 countries;
- "Selected provinces" with 0 selected disables Run; with 2 selected the
  request params contain exactly those 2 codes.

Run: backend offline suite (before: 250 passed, 1 deselected) and flutter test
(before: 93) + flutter analyze (before: 23 pre-existing infos, 0 new allowed).

DOCS: update backend/README.md, docs/TESTING_GUIDE.md, the A8 row in
docs/thesis/RECOMMENDATIONS.md. Commit nothing, push nothing, do not edit
THESIS_KNOWLEDGE_BASE.md.

REPORT docs_ka/motivacia/M2_report.md (Georgian explanations, technical names
in English): files changed; design; test numbers before/after; one example
request with 2 provinces + response rows; how Sergi checks it in the browser
(step by step); proposed KB entry. Then stop and wait.
```
