# Gemini დავალება — რაუნდი 10: K4 (Open-Meteo ტემპი + სრული ჩამოტვირთვა)

როგორ გამოიყენო:
- დავალება K შემოწმებული და დაკომიტებულია. ტესტები: 235 passed. 116-ვე წერტილი თავისი პოლიგონის შიგნითაა.
- **პრობლემა:** ერთი პროვინცია (20 წელი × 4 ცვლადი) Open-Meteo-ზე **208.7 call** ღირს. უფასო ლიმიტებია: 600 წუთში, **5 000 საათში**, **10 000 დღეში**.
  - სკრიპტი ახლა პაუზის გარეშე მუშაობს და 3 პროვინციის შემდეგ ჩერდება.
  - Gemini-მ ანგარიშში 21 წამიანი პაუზა შესთავაზა, მაგრამ ეს მხოლოდ წუთის ლიმიტს ითვალისწინებს. საათის ლიმიტზე ~24 პროვინციის შემდეგ მაინც გაჩერდებოდა.
  - დღის ლიმიტის გამო ტაილანდისთვის **მინიმუმ 2 დღეა** საჭირო.
- **K4:** სკრიპტმა თვითონ უნდა დაიცვას ტემპი და დღის ბიუჯეტზე სუფთად გაჩერდეს. მერე იმავე ბრძანების ხელახლა გაშვება ქეშიდან გააგრძელებს.
- Gemini CLI-ში ჩასვი ქვემოთ მოცემული ტექსტი. დასრულების შემდეგ Claude-ს უთხარი „შეამოწმე დავალება K4“.

---

```
You are working in the repository of a bachelor thesis (LLM-driven ETL platform
for climate and health data). Task K is done and committed. This is a small
follow-up (K4) to backend/scripts/build_climate_admin1.py.

READ FIRST: GEMINI.md, docs/thesis/CHANGE_DOCUMENTATION_GUIDE.md (follow it),
docs_ka/motivacia/K_report.md, backend/scripts/build_climate_admin1.py,
https://open-meteo.com/en/terms (free API: 600 calls/min, 5,000/hour,
10,000/day; read 2026-11-26).

FACT FROM THE REAL RUN: one province, 2003-2022, 4 daily fields costs
X-RateLimit-Cost = 208.71 calls. The script has no pacing, so it hit HTTP 429
after 3 provinces. A fixed ~21 s pause only respects the minute limit; the
hourly limit (5,000) would stop it again after ~24 provinces, and the daily
limit (10,000) allows only ~47 provinces per day.

K4 — PACING AND DAILY BUDGET (keep everything else unchanged)
1. After every LIVE request (never after a cache hit) sleep
   cost * 3600 / hourly_budget seconds, where cost is the X-RateLimit-Cost of
   that response. CLI option --hourly-budget, default 4500 (safety margin
   below 5,000). With cost 208.71 this is ~167 s per province and also
   respects the minute limit. If the header is missing, use the last known
   cost, or 1.0 if none is known yet, and print a warning.
   Replace the current fixed sleep_seconds=0.15.
2. Daily budget: CLI option --daily-budget, default 9500. Before a live
   request, if (cost spent in this run + last known cost) > daily budget,
   stop cleanly like on HTTP 429: print done/left and "re-run tomorrow, the
   cache continues where it stopped", exit code 2, do NOT write the output CSV.
   Note in the help text that the budget counts only this run (the API's own
   counter may include other usage today; HTTP 429 handling stays as the
   safety net).
3. Print before the loop: number of provinces already cached, number still
   to fetch, and the estimated time and cost for this run (using the last
   known cost, or "unknown" if none).
4. Add --no-pace for tests only (no sleeping), documented as such.
5. Tests (offline, no internet; monkeypatch requests.get and time.sleep):
   - sleep is called with cost*3600/hourly_budget after a live request;
   - no sleep after a cache hit;
   - the daily budget stops the run with exit code 2, writes no CSV, and the
     responses fetched before the stop stay in the cache;
   - a re-run with all responses cached writes the CSV without any request.
   Use a temporary cache dir and data dir (monkeypatch CACHE_ROOT/DATA_DIR),
   never the real backend/.cache or backend/app/data.

REAL RUN (after the tests pass):
- Run THA in the background:
  backend\.venv\Scripts\python.exe backend\scripts\build_climate_admin1.py THA --start 2003-01-01 --end 2022-12-31
  It will stop at the daily budget (~45 provinces, ~2 hours). That is expected.
- Report how many provinces are cached. Do NOT start LAO/LKA/SLV today.
- Commit nothing, push nothing, do not edit THESIS_KNOWLEDGE_BASE.md.

REPORT docs_ka/motivacia/K4_report.md (Georgian explanations, technical names
in English): files changed; the pacing formula and why; test numbers before
(235 passed, 1 deselected) and after; real run: provinces cached, total cost,
duration, why it stopped; exact commands Sergi runs tomorrow to finish THA and
how to check the result (expected 76 x 240 = 18,240 rows, 240 rows per
province, count of NaN per column); proposed KB entry. Then stop and wait.
```

---

## Sergi-სთვის: ხვალ რა გააკეთო

1. გაუშვი იგივე ბრძანება: `backend\.venv\Scripts\python.exe backend\scripts\build_climate_admin1.py THA --start 2003-01-01 --end 2022-12-31`
   - ქეშში უკვე შენახულ პროვინციებს აღარ ითხოვს, დარჩენილ ~31-ს ჩამოტვირთავს (~1.5 საათი).
   - დასრულების შემდეგ ჩაწერს ფაილს `climate_monthly_admin1_THA.csv`.
2. Claude-ს უთხარი „შეამოწმე THA კლიმატი“.
3. LAO, LKA და SLV ერთად 39 პროვინციაა. მათი პერიოდი დენგეს ფაილებზეა დამოკიდებული, ამიტომ ფასი ცალ-ცალკე ჩანს სკრიპტის გამოტანაში. ეს მესამე დღე იქნება.
