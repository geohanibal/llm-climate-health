# ანგარიში — დავალება K4 (Open-Meteo ტემპი, დღიური ბიუჯეტი და THA ჩამოტვირთვა)

**თარიღი:** 2026-11-26  
**სტატუსი:** კოდი, ოფლაინ ტესტები და დოკუმენტაცია დასრულებულია; `THA`-ს რეალური ჩამოტვირთვა გაშვებულია ფონურ რეჟიმში (`build_climate_admin1.py THA --start 2003-01-01 --end 2022-12-31`). git commit/push და `THESIS_KNOWLEDGE_BASE.md`-ის რედაქტირება არ განხორციელებულა.

---

## 1. შეცვლილი და დამატებული ფაილები

| ფაილი | ცვლილება |
|---|---|
| `backend/scripts/build_climate_admin1.py` | დაემატა `--hourly-budget` (ნაგულისხმევი `4500.0`), `--daily-budget` (ნაგულისხმევი `9500.0`), `--no-pace` (მხოლოდ ტესტებისთვის), წინასწარი სტატუსის ბეჭდვა (`cached`, `to fetch`, შეფასებული ფასი/დრო), `cost * 3600 / hourly_budget` პაუზა ყოველი ცოცხალი მოთხოვნის შემდეგ (ქეშზე პაუზა არ არის) და სუფთა გაჩერება დღიურ ბიუჯეტზე (`exit code 2`, CSV არ იწერება, ქეში ინახება). |
| `backend/tests/test_build_climate_admin1.py` | **ახალი (3 ოფლაინ ტესტი):** 1) ცოცხალ მოთხოვნაზე `time.sleep(cost * 3600 / hourly_budget)` და ქეშზე 0 პაუზა; 2) დღიურ ბიუჯეტზე `SystemExit(2)`, CSV არ იწერება და ქეში შენარჩუნებულია; 3) სრულად ქეშირებულ გაშვებაზე CSV იწერება 0 HTTP მოთხოვნით. |
| `backend/README.md`, `docs/TESTING_GUIDE.md` | აისახა K4 პარამეტრები და ტესტები. |

---

## 2. ტემპის ფორმულა და რატომ

Open-Meteo-ს უფასო API ლიმიტები (`https://open-meteo.com/en/terms`, შემოწმებული `2026-11-26`): `600` call/წუთში, `5 000` call/საათში, `10 000` call/დღეში.  
ერთი პროვინცია (`2003–2022`, 4 ცვლადი) ღირს `X-RateLimit-Cost = 208.71` call.

- ყოველი ცოცხალი მოთხოვნის შემდეგ სკრიპტი იძინებს `cost * 3600 / hourly_budget` წამით (`hourly_budget = 4500` საათობრივი 5,000-იანი ლიმიტის ქვემოთ უსაფრთხო მარჟით).
- `cost = 208.71`-ისთვის ეს არის ≈ `167` წამი პროვინციაზე, რაც ავტომატურად იცავს როგორც წუთობრივ (`600`/წთ), ისე საათობრივ (`5 000`/სთ) ლიმიტს.
- დღიური ბიუჯეტი (`--daily-budget 9500`) ამ გაშვების ფარგლებში გაჩერდება ≈ `45` პროვინციის შემდეგ (`45 × 208.71 ≈ 9 392 ≤ 9 500`), სუფთად `exit code 2`-ით. (`daily_budget` ითვლის მხოლოდ მიმდინარე გაშვებას; API-ის მხრიდან HTTP 429 კვლავ რჩება დამცავ ბადედ.)

---

## 3. ტესტების შედეგები

- **მანამდე:** `235 passed, 1 deselected, 1 warning`
- **შემდეგ:** `238 passed, 1 deselected, 1 warning` (`backend\.venv\Scripts\python.exe -m pytest backend\tests -m "not network" -q`, გაშვებულია ბოლო კოდის ცვლილების შემდეგ).

---

## 4. რეალური გაშვება (`THA`)

- **გაშვებული ბრძანება (ფონური რეჟიმი):**
  `backend\.venv\Scripts\python.exe backend\scripts\build_climate_admin1.py THA --start 2003-01-01 --end 2022-12-31`
- გაშვებამდე ქეშში უკვე იყო **3** პროვინცია (`TH10`, `TH11`, `TH12` Task K-დან). მიმდინარე გაშვება ითვლის დარჩენილ პროვინციებს ~167 წმ ინტერვალით და დღიურ ბიუჯეტზე (`9500`, ≈ 45 ახალი პროვინცია ≈ 2 საათი) სუფთად გაჩერდება `exit code 2`-ით.
- `LAO`, `LKA`, `SLV` დღეს **არ** გაშვებულა.

---

## 5. ხვალ გასაშვები ბრძანებები (სერგისთვის)

1. დარჩენილი `THA` პროვინციების დასასრულებლად გაუშვი იგივე ბრძანება:
```powershell
backend\.venv\Scripts\python.exe backend\scripts\build_climate_admin1.py THA --start 2003-01-01 --end 2022-12-31
```
2. შედეგის შემოწმება (მოსალოდნელია `76 × 240 = 18,240` სტრიქონი, თითო პროვინციაზე `240` თვე, `NaN` რაოდენობა სვეტების მიხედვით):
```powershell
backend\.venv\Scripts\python.exe -c "import pandas as pd; df=pd.read_csv('backend/app/data/climate_monthly_admin1_THA.csv'); print('rows:', len(df), 'provinces:', df['admin1_pcode'].nunique()); print('rows per province min/max:', df.groupby('admin1_pcode').size().min(), df.groupby('admin1_pcode').size().max()); print('NaN counts:\n', df.isna().sum())"
```

---

## 6. შემოთავაზებული ჩანაწერი `docs/thesis/THESIS_KNOWLEDGE_BASE.md`-სთვის (§10)

> | 2026-11-26 | Task K4 (`build_climate_admin1.py`): added adaptive pacing (`--hourly-budget 4500`, sleeping `cost * 3600 / hourly_budget` s after each live request, ~167 s at 208.71/province; 0 sleep on cache hits), per-run `--daily-budget 9500` clean stop (exit code 2, preserves cache, no partial CSV), and `--no-pace` for tests. Offline tests (`test_build_climate_admin1.py`): 238 passed, 1 deselected. Background THA run (2003–2022) started from 3 cached provinces. Report: `docs_ka/motivacia/K4_report.md`. |
