# ანგარიში — დავალება K (FR-28 ნაწილი 2: რეგიონული კლიმატი, ვარიანტი C)

**თარიღი:** 2026-11-26  
**სტატუსი:** კოდი, წერტილების ფაილები (4 ქვეყანა), ტესტები და დოკუმენტაცია დასრულებულია; `build_climate_admin1.py THA` რეალური გაშვება შეჩერდა HTTP 429-ზე (3/76 პროვინცია დისკ-ქეშში შენახულია, გასაგრძელებელია). git commit/push და `THESIS_KNOWLEDGE_BASE.md`-ის პირდაპირი რედაქტირება არ განხორციელებულა (წესი 1).

---

## 1. შექმნილი და განახლებული ფაილები (რა და რატომ)

| ფაილი | ცვლილება და მიზანი |
|---|---|
| `backend/requirements-scripts.txt` | **ახალი:** ოფლაინ სკრიპტებისთვის დაემატა `shapely==2.2.0` (`requirements.txt` უცვლელია, Docker იმიჯი მცირე რჩება). |
| `.gitignore` | დაემატა `backend/.cache/`, რათა HDX-ის დიდი GeoJSON არქივები და Open-Meteo-ს ნედლი JSON პასუხები git-ში არ მოხვდეს. |
| `backend/scripts/build_admin1_points.py` | **K1:** HDX CKAN API-ით (`package_show?id=cod-ab-<iso3>`) პოულობს Admin1 GeoJSON რესურსს (CC BY-IGO), ითვლის `shapely` `representative_point()`-ს (გარანტირებულად პოლიგონის შიგნით; `TH43` Nong Khai-სთვის `TH43+TH38` გაერთიანების წერტილს: `representative_point_of_union`) და წერს `admin1_points_<ISO3>.csv` + `.meta.json` ფაილებს. |
| `backend/app/data/admin1_points_{THA,LAO,LKA,SLV}.csv` + `.meta.json` | **ახალი:** ოთხივე ქვეყნის წარმომადგენლობითი წერტილები (4 დონემდე დამრგვალებული კოორდინატები) და წარმომავლობის მეტამონაცემები. |
| `backend/app/services/climate.py` | **K2 & K3:** `fetch_climate`-დან დღიური $\rightarrow$ პერიოდული აგრეგაცია გამოიყო საჯარო ფუნქციაში `aggregate_daily(daily, resolution)` ქცევის შეუცვლელად; დაემატა `load_climate_admin1(iso3, start, end)` (`case_data.py::load_dengue_admin1`-ის სტილში: alpha-3 შემოწმება, `mtime_ns`-ზე მიბმული `lru_cache`, A20 წესით ხარვეზების შეუვსებლობა). |
| `backend/scripts/build_climate_admin1.py` | **K2:** იყენებს `aggregate_daily`-სა და იგივე Open-Meteo მოთხოვნას (`OPEN_METEO_FIELDS`, `timezone="UTC"`), ინახავს თითოეულ ნედლ JSON პასუხს `backend/.cache/open_meteo/<ISO3>/<pcode>_<start>_<end>.json`-ში, აჯამებს `X-RateLimit-Cost` სათაურს და HTTP 429-ზე სუფთად ჩერდება გასაგრძელებლად. ნაგულისხმევად ტოვებს `CHANGED_UNITS` წყარო-ერთეულს (`TH38`), რადგან `TH43` უკვე ფარავს გაერთიანებულ ტერიტორიას (`76` პროვინცია). |
| `backend/tests/test_climate.py` | დაემატა 4 ტესტი: `aggregate_daily` == `fetch_climate`, `load_climate_admin1` ფილტრაცია/ხარვეზები (fixture CSV), უცნობი ISO3 და path-injection უარყოფა. |
| `backend/README.md`, `docs/TESTING_GUIDE.md`, `docs/requirements/anforderungskatalog.tex`, `docs_ka/anforderungskatalog_ka.tex`, `docs_ka/dokumentacia.tex`, `docs/thesis/RECOMMENDATIONS.md` | განახლდა `CHANGE_DOCUMENTATION_GUIDE.md`-ის მიხედვით (FR-28 ნაწილი 2 / Task K). |

---

## 2. K1 — HDX რესურსების URL-ები, თარიღი და P-კოდების შესაბამისობა

ყველა რესურსი მოიძებნა HDX CKAN API-ით (`2026-11-26`), ლიცენზია ოთხივეგან: `Creative Commons Attribution for Intergovernmental Organisations (CC BY-IGO)`.

| ISO3 | HDX GeoJSON რესურსის URL (წაკითხულია `2026-11-26`) | GeoJSON ფაილი | საზღვრის P-კოდები | შემთხვევების P-კოდები | `in_case_not_border` | `in_border_not_case` | ჩაწერილი წერტილები |
|---|---|---|---|---|---|---|---|
| **THA** | `https://data.humdata.org/dataset/d24bdc45-eb4c-4e3d-8b16-44db02667c27/resource/89a09f13-7b83-458a-9531-4f2418613065/download/tha_admin_boundaries.geojson.zip` | `tha_admin1.geojson` | 77 | 77 | `[]` | `[]` | 77 (`TH43` = `representative_point_of_union`) |
| **LAO** | `https://data.humdata.org/dataset/9eb6aff1-9e3f-43d3-99a6-f415fe4b4dff/resource/3541e1a1-a15f-4c5f-982a-0747e441611a/download/lao_admin_boundaries.geojson.zip` | `lao_admin1.geojson` | 18 | 16 | `[]` | `['LA01', 'LA10']` (ორი გადაუჭრელი Vientiane სერია Task I-დან) | 16 |
| **LKA** | `https://data.humdata.org/dataset/0bedcaf3-88cd-4591-b9d5-5d3220e26abf/resource/ac173fa4-dd42-4be4-aaed-a2e445525865/download/lka_admin_boundaries.geojson.zip` | `lka_admin1.geojson` | 9 | 9 | `[]` | `[]` | 9 |
| **SLV** | `https://data.humdata.org/dataset/08bfc7f6-3acc-45df-a69a-b853cf1cff05/resource/1fda0e08-9988-461c-88a4-8ac62c3dcbb1/download/slv_admin_boundaries.geojson.zip` | `slv_admin1.geojson` | 14 | 14 | `[]` | `[]` | 14 |

---

## 3. K2 — Open-Meteo პირობები და რეალური გაშვების შედეგი (`THA`)

- **Open-Meteo პირობები** (წაკითხულია `2026-11-26`, `https://open-meteo.com/en/terms`): უფასო არაკომერციული API — დღეში `< 10'000`, საათში `5'000`, წუთში `600` call; ლიცენზია `CC BY 4.0`.
- **გაშვებული ბრძანება:**
  `backend\.venv\Scripts\python.exe backend\scripts\build_climate_admin1.py THA --start 2003-01-01 --end 2022-12-31`
- **შედეგი:**
  - `(1/76) TH10 Bangkok`: `X-RateLimit-Cost=208.71428` (cumulative=`208.71`)
  - `(2/76) TH11 Samut Prakan`: `X-RateLimit-Cost=208.71428` (cumulative=`417.43`)
  - `(3/76) TH12 Nonthaburi`: `X-RateLimit-Cost=208.71428` (cumulative=`626.14`)
  - მე-4 პროვინციაზე (`TH13`, `14.0961, 100.6277`) Open-Meteo-მ დააბრუნა **HTTP 429 Too Many Requests** (რადგან `626.14 > 600` call/წუთში ლიმიტს გადააჭარბა). სკრიპტი სუფთად გაჩერდა (`Done: 3/76, Left: 73`) და 3-ვე პასუხი შენახულია `backend/.cache/open_meteo/THA/`-ში.
  - **მნიშვნელოვანი დაკვირვება:** 4 ცვლადი × 20 წელი (2003–2022) ერთ წერტილზე ღირს `208.71428` call. შესაბამისად, 76 პროვინციისთვის საჭიროა ≈ `15 862` call, რაც უფასო დღიურ ლიმიტს (`10 000`/დღე) აღემატება — ანუ `THA` საჭიროებს ორ დღეზე გაყოფას (~21 წამიანი პაუზით მოთხოვნებს შორის წუთობრივი 600 ლიმიტის გამო), ან დროებით პერიოდის/ცვლადების შემცირებას. დანარჩენი 3 ქვეყანა (`LAO`, `LKA`, `SLV`) ჯერ არ გაშვებულა კვოტის გამო.

---

## 4. ტესტების შედეგები (წესი 3)

- **მანამდე:** `227 passed, 1 deselected, 1 warning`
- **შემდეგ:** `235 passed, 1 deselected, 1 warning` (`backend\.venv\Scripts\python.exe -m pytest backend\tests -m "not network" -q`, გაშვებულია ბოლო ცვლილების შემდეგ).

---

## 5. როგორ შეამოწმოს სერგიმ თვითონ

```powershell
# 1. ოფლაინ ტესტების შემოწმება
backend\.venv\Scripts\python.exe -m pytest backend\tests -m "not network" -q

# 2. შექმნილი წერტილების შემოწმება (THA: 77, LAO: 16, LKA: 9, SLV: 14)
backend\.venv\Scripts\python.exe -c "import pandas as pd; [print(c, len(pd.read_csv(f'backend/app/data/admin1_points_{c}.csv'))) for c in ['THA','LAO','LKA','SLV']]"

# 3. THA კლიმატის გაგრძელება დისკ-ქეშიდან (1 წუთის შემდეგ; ქეშირებული 3 პროვინცია აღარ მოითხოვება)
backend\.venv\Scripts\python.exe backend\scripts\build_climate_admin1.py THA --start 2003-01-01 --end 2022-12-31
```
მოსალოდნელი შედეგი სრული `THA` დასრულებისას: `76` პროვინცია × `240` თვე = `18,240` სტრიქონი `climate_monthly_admin1_THA.csv`-ში.

---

## 6. ღია კითხვები

1. `THA` (2003–2022, 4 ცვლადი) ჯამურად ღირს ≈ `15 862` Open-Meteo call (`208.71`/პროვინცია), რაც 1 დღის `10 000`-იან ლიმიტზე მეტია: გავაგრძელოთ 2 დღეში დისკ-ქეშით თუ გამოვიყენოთ წუთობრივი ~21 წმ ინტერვალი?
2. `build_admin1_points.py`-ში `TH38` (Bueng Kan) და `TH43` (Nong Khai = union) ორივე ჩაწერილია წერტილების ფაილში (`77` მწკრივი), ხოლო `build_climate_admin1.py` ნაგულისხმევად ტოვებს `TH38`-ს (`76` პროვინცია). სასურველია თუ არა `TH38`-ის ცალკე კლიმატიც (`--include-merged-sources`)?

---

## 7. შემოთავაზებული ჩანაწერი `docs/thesis/THESIS_KNOWLEDGE_BASE.md`-სთვის (§10)

> | 2026-11-26 | Task K (FR-28 Part 2, regional climate Option C): `backend/scripts/build_admin1_points.py` (`shapely==2.2.0` in `requirements-scripts.txt`) computes interior `representative_point()` from HDX COD-AB GeoJSON (CC BY-IGO) for THA (77, `TH43` = union `TH43+TH38`), LAO (16, `LA01`/`LA10` excluded), LKA (9), SLV (14). `aggregate_daily(daily, resolution)` extracted from `climate.py::fetch_climate` (behaviour unchanged); `load_climate_admin1(iso3, start, end)` added with alpha-3 validation + A20 gap preservation. `build_climate_admin1.py` adds disk cache (`backend/.cache/open_meteo/`) and clean HTTP 429 resume; live THA run (2003–2022, 4 vars) measured `X-RateLimit-Cost=208.71/province` (stopped at 429 after 3/76 due to 600/min limit; full 76 provinces ≈ 15,862 calls > 10,000/day free limit). Tests: 235 passed, 1 deselected. Report: `docs_ka/motivacia/K_report.md`. |
