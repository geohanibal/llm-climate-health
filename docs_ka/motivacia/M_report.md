# ანგარიში — დავალება M (FR-28: პროვინციების მონაცემები API-სა და ფორმაში, მინიმალური)

**თარიღი:** 2026-12-06  
**სტატუსი:** დასრულებულია (ბოლო ფუნქციური დავალება კოდის გაყინვამდე). git commit/push და `THESIS_KNOWLEDGE_BASE.md`-ის პირდაპირი რედაქტირება არ განხორციელებულა.

---

## 1. შეცვლილი და დამატებული ფაილები

| ფაილი | ცვლილება |
|---|---|
| `backend/app/models.py` | `IntegrationRequest`-ს დაემატა `spatial_level: Literal["country", "admin1"] = "country"`. |
| `backend/app/services/etl.py` | დაემატა `_run_admin1_integration`: `load_dengue_admin1` + `load_climate_admin1` შეერთება `(admin1_pcode, month)`-ზე, lag/moving-average გამოთვლა პროვინციის შიგნით (`groupby admin1_pcode`), `population=None`, `incidence_rate_per_100k=None`, `statistical_summary=None`, `data_coverage` + არასრული პროვინციების ჩამონათვალი `steps`-ში. |
| `backend/app/main.py` | `_validate_admin1_request` (HTTP 400 შეუსაბამო პარამეტრებზე), `spatial_level` ქეშის გასაღებში, `REGIONAL_CASE_DATA_SOURCES` წყაროები და ლიცენზიები (`CC BY 4.0` + `CC BY-IGO`). |
| `backend/tests/test_api_admin1.py` | **ახალი (7 ოფლაინ API ტესტი):** THA 2010 (912 სტრიქონი, 0 `TH38`, CSV-ებთან დამთხვევა, `null` მოსახლეობა), `lag_periods=[1]` პროვინციის შიგნით (გაჟონვის გარეშე), 4 ვალიდაციის ტესტი (400), LKA 2000 `LK5` გამოტოვებული თვეების შენარჩუნება (A20). |
| `frontend/lib/models/integration_request_params.dart`, `api_client.dart` | დაემატა `spatialLevel` (ნაგულისხმევად `'country'`) JSON მოთხოვნაში. |
| `frontend/lib/models/period_record.dart`, `export_metadata.dart`, `dataset_export_service.dart`, `dataset_table_card.dart` | დაემატა `admin1_pcode` და `admin1_name` როგორც პირველი სვეტები ცხრილში, CSV/JSON ექსპორტსა და `metadata.columns`-ში (`spatial_level: "admin1"`). |
| `frontend/lib/widgets/request_form_card.dart`, `core/localization.dart` | ფორმაში დაემატა ტრილინგვური (`ka/en/de`) `Spatial level` ამომრჩევი, რომელიც ჩანს მხოლოდ `dengue` + `{Thailand, Laos, Sri Lanka, El Salvador}` შემთხვევაში. |
| `frontend/lib/widgets/results_view.dart`, `report_pdf_service.dart` | `admin1` რეჟიმში გრაფიკი იმალება მოკლე შენიშვნით (`chartCountryOnlyNote`), ხოლო PDF ცხრილს ემატება `P-code` და `Province` სვეტები. |
| `frontend/test/request_form_card_test.dart`, `dataset_export_service_test.dart` | დაემატა 2 ტესტი: `Spatial level` ხილვადობა და `admin1` CSV + metadata ექსპორტი. |
| `backend/README.md`, `docs/TESTING_GUIDE.md`, `docs/thesis/RECOMMENDATIONS.md` | განახლდა FR-28 / A8 სტატუსი. |

---

## 2. დიზაინის გადაწყვეტილებები

- **რატომ ერთი ველი (`spatial_level`) ახალი endpoint-ის ნაცვლად:** `/api/integrate` უკვე ფლობს ქეშირებას, ვალიდაციას, FR-25 ლიცენზიებს, FR-26 დაფარვას და LLM ახსნას; `spatial_level="country"` ნაგულისხმევად ინარჩუნებს 100%-იან უკუთავსებადობას.
- **რატომ გამორთულია კორელაციები (`statistical_summary=None`):** პროვინცია-თვეების ერთ საერთო მასივში გაერთიანება აურევს სივრცით და დროით ვარიაციას; კორელაციები რჩება მხოლოდ ქვეყნის დონეზე.
- **რატომ არ არის lag-ბუფერი `admin1`-ში:** ჩაშენებული კლიმატის ფაილები იწყება შემთხვევების პირველი თვიდან (Open-Meteo კვოტის გამო ბუფერი არ ჩამოტვირთულა), ამიტომ თითოეული პროვინციის საწყისი $k$ თვის lag-სვეტები ცარიელია (`null`) და ეს ღიად წერია `steps`-ში.

---

## 3. ტესტების შედეგები (მანამდე vs. შემდეგ)

- **Backend (`pytest -m "not network" -q`):** `243 passed, 1 deselected` $\rightarrow$ **`250 passed, 1 deselected, 1 warning`**
- **Frontend (`flutter test`):** `91 passed` $\rightarrow$ **`93 passed`**
- **Frontend (`flutter analyze`):** `23 issues found` $\rightarrow$ **`23 issues found`** (0 ახალი შენიშვნა, 0 შეცდომა).

---

## 4. რეალური მაგალითი (`THA admin1`, 2010)

მოთხოვნა `POST /api/integrate`:
```json
{
  "disease": "dengue",
  "region": "Thailand",
  "variables": ["temperature", "precipitation"],
  "start_date": "2010-01-01",
  "end_date": "2010-12-31",
  "aggregation": "native",
  "climate_source": "open-meteo-era5",
  "case_data_source": "builtin",
  "spatial_level": "admin1"
}
```
პასუხი: `200 OK`, სულ `912` სტრიქონი (`76` პროვინცია $\times 12$ თვე). პირველი 5 სტრიქონი:
```json
[
  {"period": "2010-01", "case_count": 198.0, "population": null, "incidence_rate_per_100k": null, "temperature_mean_c": 26.68, "precipitation_sum_mm": 33.1, "admin1_pcode": "TH10", "admin1_name": "Bangkok"},
  {"period": "2010-02", "case_count": 172.0, "population": null, "incidence_rate_per_100k": null, "temperature_mean_c": 28.75, "precipitation_sum_mm": 4.0, "admin1_pcode": "TH10", "admin1_name": "Bangkok"},
  {"period": "2010-03", "case_count": 171.0, "population": null, "incidence_rate_per_100k": null, "temperature_mean_c": 29.52, "precipitation_sum_mm": 10.3, "admin1_pcode": "TH10", "admin1_name": "Bangkok"},
  {"period": "2010-04", "case_count": 132.0, "population": null, "incidence_rate_per_100k": null, "temperature_mean_c": 30.91, "precipitation_sum_mm": 23.2, "admin1_pcode": "TH10", "admin1_name": "Bangkok"},
  {"period": "2010-05", "case_count": 97.0, "population": null, "incidence_rate_per_100k": null, "temperature_mean_c": 30.67, "precipitation_sum_mm": 83.8, "admin1_pcode": "TH10", "admin1_name": "Bangkok"}
]
```

---

## 5. როგორ შეამოწმოს სერგიმ ბრაუზერში (ნაბიჯ-ნაბიჯ)

1. გაუშვი backend (`uvicorn app.main:app --port 8000`) და frontend (`flutter run -d chrome`).
2. ფორმაში აირჩიე `Dengue` და `Thailand` (ან `Laos`, `Sri Lanka`, `El Salvador`) $\rightarrow$ გამოჩნდება ველი **Spatial level** (`Country` / `Provinces (Admin1)`).
3. აირჩიე **Provinces (Admin1)**, პერიოდი `2010-01-01` – `2010-12-31` და დააჭირე **Run integration**.
4. შეამოწმე: გრაფიკის ნაცვლად ჩანს შენიშვნა *„Chart is only available at country level“*, ცხრილის პირველი სვეტებია `admin1_pcode` (`TH10`...) და `admin1_name` (`Bangkok`...), ხოლო **CSV** / **JSON** ექსპორტში იგივე სვეტები და `spatial_level: "admin1"` მეტამონაცემებია.

---

## 6. ცნობილი შეზღუდვები (Ausblick / Future Work)

- პროვინციული მოსახლეობა და ინციდენტობა (`100,000`-ზე) არ ითვლება (რჩება `null`).
- რეგიონული კლიმატი ეყრდნობა პროვინციის ერთ შიდა წერტილს (ვარიანტი C) და არა ფართობით/მოსახლეობით შეწონილ ERA5 ბადეს (ვარიანტი B).
- lag-ბუფერის არარსებობის გამო თითოეული პროვინციის საწყისი $k$ თვის lag-ები ცარიელია.

---

## 7. შემოთავაზებული ჩანაწერი `docs/thesis/THESIS_KNOWLEDGE_BASE.md`-სთვის (§10)

> | 2026-12-06 | Task M (FR-28 API + UI minimal complete, code freeze): added `spatial_level: Literal["country", "admin1"] = "country"` to `IntegrationRequest`. `_run_admin1_integration` joins bundled `load_dengue_admin1` + `load_climate_admin1` offline for THA/LAO/LKA/SLV, computes lags/moving averages strictly per province (`groupby admin1_pcode`, no buffer), keeps `population`/`incidence`/`statistical_summary` null, and attaches OpenDengue V1.3, HDX COD-AB, and Open-Meteo ERA5 licences. Flutter UI adds localized (`ka`/`en`/`de`) `Spatial level` selector (visible only for `dengue` + 4 countries), `admin1_pcode`/`admin1_name` table & CSV/JSON export columns, and country-only chart/PDF note. Tests: backend 250 passed (1 deselected), frontend 93 passed, `flutter analyze` 23 pre-existing info issues. Report: `docs_ka/motivacia/M_report.md`. |
