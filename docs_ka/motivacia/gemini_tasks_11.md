# Gemini დავალება — რაუნდი 11: K5 (ქსელის შეცდომები, ჯამური ფასი, LAO/LKA/SLV)

როგორ გამოიყენო:
- ტაილანდის კლიმატი დასრულებული და შემოწმებულია (`2e90b19`): 18 240 სტრიქონი, 0 ხარვეზი.
- გაშვებისას ორი ნაკლი გამოჩნდა:
  1. ქსელის დროებითმა შეცდომამ (ReadTimeout, DNS) სკრიპტი 4-ჯერ ჩამოაგდო და ხელით ხელახლა გაშვება გახდა საჭირო.
  2. `.meta.json` მხოლოდ ბოლო გაშვების ფასს წერს და არა ჯამურს.
- K5 ამ ორს ასწორებს. ამის შემდეგ Gemini ლაოსის, შრი-ლანკისა და სალვადორის კლიმატს ჩამოტვირთავს.
- Gemini CLI-ში ჩასვი ქვემოთ მოცემული ტექსტი. დასრულების შემდეგ Claude-ს უთხარი „შეამოწმე დავალება K5“.

---

```
You are working in the repository of a bachelor thesis (LLM-driven ETL platform
for climate and health data). Tasks K and K4 are done and committed; Thailand
regional climate is complete (backend/app/data/climate_monthly_admin1_THA.csv).

READ FIRST: GEMINI.md, docs/thesis/CHANGE_DOCUMENTATION_GUIDE.md (follow it),
docs_ka/motivacia/K4_report.md, backend/scripts/build_climate_admin1.py,
backend/tests/test_build_climate_admin1.py.

PROBLEMS SEEN IN THE REAL THA RUN:
(a) the script crashed 4 times on transient network errors
    (requests ReadTimeout after 60 s, DNS "getaddrinfo failed") and had to be
    restarted by hand;
(b) climate_monthly_admin1_<ISO3>.meta.json records only the LAST run's
    live_requests and total_x_ratelimit_cost (THA: 11 / 2,295.86), not the
    cumulative values over all runs (76 / 15,862.29).

K5.1 — NETWORK ERRORS
- On requests.exceptions.Timeout / ConnectionError for a live request: retry
  the same province up to 3 times with waits of 30 s, 60 s, 120 s (print each
  retry). If it still fails: stop cleanly exactly like on HTTP 429 (print
  done/left, "re-run the same command later, the cache continues", exit code 2,
  no output CSV). Never retry HTTP 429 (keep current behaviour). Never write a
  cache file for a failed request.
- Write each cache file atomically: write to "<name>.json.tmp", then
  os.replace() to the final name, so an interrupted write never leaves a broken
  JSON that a later run would trust.

K5.2 — CUMULATIVE COST LEDGER
- Keep a small ledger per country in the cache folder:
  backend/.cache/open_meteo/<ISO3>/_ledger.json mapping each cache file name to
  {"x_ratelimit_cost": <float or null>, "fetched_utc": "<ISO time>"}.
  Add an entry whenever a live response is cached.
- For files that were cached before the ledger existed (THA), the cost is
  unknown: record null, do not invent a number.
- In the output .meta.json add "cumulative": {"live_requests_total": <number of
  ledger entries + files without entry>, "total_x_ratelimit_cost_known": <sum of
  non-null costs>, "responses_with_unknown_cost": <count>}, and keep the
  existing per-run fields, renamed in the JSON as "this_run": {...}.
- For THA, add the known historical totals ONLY as a documented note field:
  "note": "Before the ledger existed: 76 live requests, total X-RateLimit-Cost
  15862.29 over 2026-11-26/27 (see THESIS_KNOWLEDGE_BASE.md)". Rebuild the THA
  CSV from cache (no network: all 76 cached) and check the CSV is byte-identical
  to the committed one (only the meta.json may change).

K5.3 — TESTS (offline, temp dirs, monkeypatch requests.get and time.sleep)
- Timeout on first try then success: one retry, cache written, CSV written.
- Timeout 4 times: SystemExit(2), no CSV, no cache file, no *.tmp left.
- Ledger: entry added after a live request; cumulative fields correct; a
  pre-existing cache file without ledger entry counts as unknown cost.

REAL RUNS (after all tests pass), one after the other, in the background:
  backend\.venv\Scripts\python.exe backend\scripts\build_climate_admin1.py LAO
  backend\.venv\Scripts\python.exe backend\scripts\build_climate_admin1.py LKA
  backend\.venv\Scripts\python.exe backend\scripts\build_climate_admin1.py SLV
(default dates = the country's dengue file period). If the daily budget stops
a run, report it and stop; Sergi resumes the next day.

Commit nothing, push nothing, do not edit THESIS_KNOWLEDGE_BASE.md.

REPORT docs_ka/motivacia/K5_report.md (Georgian explanations, technical names
in English): files changed; retry/atomic-write design and why; test numbers
before (238 passed, 1 deselected) and after; THA rebuild check (CSV identical?);
per country: provinces, period, rows, NaN count, rows per province min/max,
cost, duration, retries/stops; how Sergi checks it himself; proposed KB entry.
Then stop and wait.
```
