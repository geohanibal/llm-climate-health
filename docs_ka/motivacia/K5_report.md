# ანგარიში — დავალება K5 (ქსელის retry, ატომური ქეში, ჯამური ფასი და LAO/LKA/SLV)

**თარიღი:** 2026-12-06  
**სტატუსი:** დასრულებულია (კოდი, ტესტები, `THA` ხელახალი შემოწმება, `LAO`/`LKA`/`SLV` სრული ჩამოტვირთვა, დოკუმენტაცია). git commit/push და `THESIS_KNOWLEDGE_BASE.md`-ის პირდაპირი რედაქტირება არ განხორციელებულა.

---

## 1. შეცვლილი და დამატებული ფაილები

| ფაილი | ცვლილება |
|---|---|
| `backend/scripts/build_climate_admin1.py` | **K5.1:** `requests.exceptions.Timeout` / `ConnectionError`-ზე 3-ჯერადი retry (30 წმ, 60 წმ, 120 წმ), წარუმატებლობისას სუფთა `SystemExit(2)`; HTTP 429 retry-ს გარეშე რჩება; ატომური ჩაწერა (`*.tmp` $\rightarrow$ `os.replace`). **K5.2:** ქვეყნის ქეშში `_ledger.json` (`x_ratelimit_cost`, `fetched_utc`), `.meta.json`-ში `this_run` და `cumulative`, ხოლო `THA`-სთვის `note` ისტორიული ჯამით (`15862.29`). |
| `backend/tests/test_build_climate_admin1.py` | დაემატა 3 ახალი ტესტი (სულ 6 ტესტი ფაილში): 1) ერთი timeout $\rightarrow$ retry 30 წმ-ში $\rightarrow$ წარმატება; 2) 4 timeout $\rightarrow$ `SystemExit(2)`, 0 CSV, 0 cache, 0 `*.tmp`; 3) `_ledger.json` და წინასწარ არსებული უცნობი ფასის აღრიცხვა. |
| `backend/app/data/climate_monthly_admin1_{LAO,LKA,SLV}.{csv,meta.json}` | **ახალი:** ლაოსის, შრი-ლანკისა და სალვადორის სრული პროვინციული თვიური კლიმატის ფაილები და მეტამონაცემები. |
| `backend/app/data/climate_monthly_admin1_THA.meta.json` | განახლდა `this_run` / `cumulative` / `note` სტრუქტურით (ქეშიდან ხელახლა აწყობისას). |
| `backend/README.md`, `docs/TESTING_GUIDE.md`, `docs/thesis/RECOMMENDATIONS.md` | აისახა K5 ფუნქციონალი და ოთხივე ქვეყნის დასრულება. |

---

## 2. Retry და ატომური ჩაწერის დიზაინი (K5.1)

- **რატომ retry მხოლოდ `Timeout`/`ConnectionError`-ზე:** რეალურ `THA` გაშვებაზე 4 შეწყვეტიდან ყველა იყო 60-წამიანი `ReadTimeout` ან დროებითი DNS-ვარდნა (`getaddrinfo failed`). 3 მცდელობა (30/60/120 წმ) უმკლავდება ხანმოკლე ქსელურ ხარვეზებს, ხოლო HTTP 429-ზე retry არ ხდება (კვოტის პატივისცემა).
- **რატომ ატომური ჩაწერა (`*.tmp` $\rightarrow$ `os.replace`):** წყვეტის შემთხვევაში ნახევრად ჩაწერილი JSON ფაილი არასდროს დარჩება საბოლოო `.json` სახელით და შემდეგი გაშვება მას არ ენდობა.

---

## 3. ტესტების შედეგები (K5.3)

- **მანამდე:** `238 passed, 1 deselected, 1 warning`
- **შემდეგ:** `241 passed, 1 deselected, 1 warning` (`backend\.venv\Scripts\python.exe -m pytest backend\tests -m "not network" -q`).

---

## 4. `THA` ქეშიდან ხელახალი აწყობის შემოწმება

- გაშვება: `build_climate_admin1.py THA --start 2003-01-01 --end 2022-12-31` (`live=0, cached=76`).
- `climate_monthly_admin1_THA.csv` **100% ბაიტ-ბაიტ იდენტურია** (SHA-256 მანამდე და შემდეგ: `d9f8281bf778c307d4a6a3c29a06a9d31503b678cb2f284c0f73fb1504c319f2`).

---

## 5. რეალური გაშვებების შედეგები (4-ვე ქვეყანა)

`LAO`, `LKA`, `SLV` გაეშვა ერთმანეთის მიყოლებით (`Duration: 1h 0m 6s`, **0 retry, 0 HTTP 429**):

| ISO3 | პროვინციები | პერიოდი | სტრიქონები | სტრიქონი/პროვინცია (min / max) | `NaN` ჯამი | `X-RateLimit-Cost` (ჯამური) |
|---|---|---|---|---|---|---|
| **THA** | 76 | `2003-01-01` – `2022-12-01` | 18 240 | 240 / 240 | 0 | `15 862.29` (2026-11-26/27 ისტორიული ჯამი) |
| **LAO** | 16 | `1998-01-01` – `2010-12-01` | 2 496 | 156 / 156 | 0 | `2 170.51` (`135.65715`/პროვ.) |
| **LKA** | 9 | `1996-01-01` – `2004-12-01` | 972 | 108 / 108 | 0 | `845.49` (`93.94286`/პროვ.) |
| **SLV** | 14 | `2000-01-01` – `2009-08-01` | 1 624 | 116 / 116 | 0 | `1 412.40` (`100.88571`/პროვ.) |

---

## 6. როგორ შეამოწმოს სერგიმ თვითონ

```powershell
# 1. ოფლაინ ტესტები
backend\.venv\Scripts\python.exe -m pytest backend\tests -m "not network" -q

# 2. ოთხივე ქვეყნის კლიმატის CSV-ების შემოწმება
backend\.venv\Scripts\python.exe -c "import pandas as pd; [print(c, len(df:=pd.read_csv(f'backend/app/data/climate_monthly_admin1_{c}.csv')), df['admin1_pcode'].nunique(), int(df.isna().sum().sum())) for c in ['THA','LAO','LKA','SLV']]"
```

---

## 7. შემოთავაზებული ჩანაწერი `docs/thesis/THESIS_KNOWLEDGE_BASE.md`-სთვის (§10)

> | 2026-12-06 | Task K5 (FR-28 Part 2 complete for Option C): `build_climate_admin1.py` hardened with 3x retry (30/60/120 s) on `Timeout`/`ConnectionError` (never retrying HTTP 429), atomic cache writes (`*.tmp` -> `os.replace`), and per-country `_ledger.json` for cumulative cost reporting (`this_run` + `cumulative` in `.meta.json`). Offline tests: 241 passed, 1 deselected. THA rebuilt from cache byte-identical (`d9f8281b...`, 18,240 rows). Built LAO (16 provs, 1998–2010, 2,496 rows, cost 2,170.51), LKA (9 provs, 1996–2004, 972 rows, cost 845.49), and SLV (14 provs, 2000–2009, 1,624 rows, cost 1,412.40) in one 1h0m run with 0 retries, 0 HTTP 429, 0 NaNs. Report: `docs_ka/motivacia/K5_report.md`. |
