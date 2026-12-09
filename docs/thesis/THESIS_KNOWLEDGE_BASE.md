# Thesis Knowledge Base — LLM-Climate-Health

> **ქართულად:** ეს ფაილი ბაკალავრის ნაშრომის „მეხსიერებაა“. აქ ინახება ყველა
> შემოწმებული ფაქტი, წყარო, ციტატა, გადაწყვეტილება და ღია საკითხი. ტექსტი
> ინგლისურადაა, რომ Gemini-მ და Claude-მ ზუსტად წაიკითხონ და თეზისის (გერმანულ)
> ტექსტში გამოიყენონ. ყოველი ახალი მნიშვნელოვანი რამ აქ დაამატე.

**Purpose:** Single source of truth for writing the bachelor thesis. Any AI
assistant (Gemini, Claude) helping to write the thesis MUST read this file first
and follow the rules in §0.

**Last updated:** 2026-11-19

---

## Current status (start here in a new chat)

*Update this block at the end of every work session.*

- **MASTER PLAN (start here): `docs/thesis/GEGMA.md`** (Georgian): done / open / weekly timeline. Registration form sent 2026-11-26; 16 weeks from admission (BPO 2020 § 6). The older notes below are history.

- **Phase:** literature-based motivation + requirements derivation (after
  supervisor feedback, §3). Code changes started 2026-10-31: A17 population
  interpolation DONE (by Claude, task D spec); 2026-11-01 task B DONE (Gemini,
  reviewed by Claude): FR-23 lag columns 1–6 + lag buffer (A1, A22); task C DONE
  (FR-24 Tmin/Tmax, A2, backend + minimal frontend); A16 package DONE (FR-25
  provenance export + A14 licences + A15a disclaimer + lag/Tmin/Tmax columns in
  table/CSV/PDF); task E DONE (FR-26 gap detection, Gemini, reviewed); task F DONE
  (FR-27 source comparison, Gemini, reviewed); task F2 DONE (source B:
  WHO GHO yearly / URL / upload). Draft of thesis ch. 1 + 3 (German):
  `docs/thesis/entwurf/`. Next: A13
  (which OpenDengue release built the bundled file).
- **Read + translated (Georgian study PDFs in `docs_ka/motivacia/papers/`):**
  P1 Suttirat 2026 (main case study), P3 OpenDengue 2024, P4 Lowe 2021
  (Brazil; confirms preprocessing steps are typical).
- **Next paper to read:** P2 Colón-González (PARTLY) or a malaria/cholera
  paper for Case Study 2 (see Gemini task A2) — ask Sergi.
- **Open P0 items:** see `docs/thesis/RECOMMENDATIONS.md` (A1–A3, A13, A14,
  A16; B1–B4) and §9 below.
- **Gemini:** tasks in `docs_ka/motivacia/gemini_tasks_02.md` (A literature,
  B lag columns, C Tmin/Tmax, D population interpolation) and
  `docs_ka/motivacia/gemini_tasks_03.md` (E gap detection = A18, F source
  comparison = A19) — results to be reviewed by Claude. Every code change must
  also update the documents listed in `docs/thesis/CHANGE_DOCUMENTATION_GUIDE.md`. Sergi's own code task: A16 provenance in export
  (`docs_ka/motivacia/A16_gegma.md`).
- **Supervisor meetings:** questions + answers in `docs/thesis/supervisor_meetings/` (one file per meeting). Meeting 2026-11-02 held: results + TODO list in `supervisor_meetings/2026-11-02_shedegebi_da_TODO.md` (decisions D1–D8, see §10). **Meeting 2026-11-19** held (Thomas, in person): results in `supervisor_meetings/2026-11-19_shedegebi.md` (M1 title A; M2 3–4 countries enough, regional cases done; M3 evaluation = reproduce datasets of other published modelling studies; M4 persistent cache to save tokens/API calls; M5 Sergi submits the registration form). Gemini handoff: `docs_ka/motivacia/GEMINI_HANDOFF.md` (next tasks K regional climate option C, L population, M API/form). Biggest new task: subnational (regional) data for endemic countries (D1).
- **Working style:** user (Sergi) wants explanations in Georgian, to be taught
  (not just handed results), and every important finding recorded here.

## 0. Rules for AI assistants (read first)

1. **Only use facts marked VERIFIED in this file** for claims about publications.
   Anything else must be marked `[UNVERIFIED]` or `[CITE: ...]` in drafts.
2. **Never invent** publications, quotes, numbers, page numbers, or author
   statements. If unsure, write `[TODO: verify]`.
3. **Never attribute an opinion to authors that they did not write.** See §6
   (known false claims) — these were produced by an AI earlier and are WRONG.
4. Thesis language is **German** (academic register, Bachelorarbeit Informatik,
   University of Bremen). Quotes from English sources stay in English (see §8).
5. Do not overclaim system capabilities. Use the capability table in §5;
   the system's real behaviour is defined by the code in `backend/app/`.
6. Do not modify this file's VERIFIED entries without re-checking the source.

---

## 1. Project in one paragraph

An LLM-driven ETL platform for climate-health data integration (practical part
of the thesis). A researcher describes the dataset they need (disease, region,
time span, climate variables) in a form or in natural language; Gemini turns
the text into a structured request. The system selects suitable data sources
(disease case counts, ERA5 via Open-Meteo or NASA POWER climate, population
data), cleans, temporally aggregates and joins them into one analysis-ready
table, computes incidence per 100,000 and lagged correlations, documents every
step (provenance / audit trail) and explains it in plain language. Alternative
sources can be requested and own CSV data uploaded. **It is not a prediction
model** — it prepares input data for downstream data-based models.
Validation case: dengue in Thailand (OpenDengue + ERA5).
Stack: FastAPI + pandas backend, Flutter web frontend, single Docker image.

### 1.1 Core statement (Kernaussage)

> Das System nimmt Forschenden die der Modellierung vorgelagerte
> Datenvorbereitung ab (Quellensuche, Bereinigung, Harmonisierung,
> Zusammenführung, Dokumentation) – ohne Programmierkenntnisse und
> nachvollziehbar –, sodass sie sich auf das eigentliche Modell konzentrieren
> können.

Value is NOT only "saves searching on websites": it covers find → download →
clean → harmonise resolution → join → derive (incidence, lags) → document.
Plus: no programming needed (P1 used pandas/R scripts) and transparency /
reproducibility (P1 omits e.g. its spatial averaging method; the system logs
every step). "Saves time" must be MEASURED in case studies before claiming it;
until then write "reduziert den manuellen Aufwand", not "spart Wochen".

## 2. People

| Role | Name | Positions (from e-mail signatures, Oct 2026) |
|---|---|---|
| Author | Sergi Koniashvili | Informatics, University of Bremen |
| Supervisor | Prof. Dr. Peter Haddawy ("Peter") | Global Talent Professor of Computer Science and Director, Mahidol-Bremen Medical Informatics Research Unit (MIRU), Faculty of ICT, Mahidol University, Thailand; **Honorarprofessor of Medical Informatics, Faculty of Informatics, Universität Bremen** -> FB3 examiner category a (honorary professors count; listed by name under a) |
| Supervisor | Dr. Thomas Barkowsky ("Thomas") | Senior Researcher, Bremen Spatial Cognition Center (BSCC), University of Bremen; Studiendekan / Dean of Academic Affairs; Adjunct Professor, Faculty of ICT, Mahidol University -> FB3 examiner category c; main contact in Bremen (in-person meetings) |
| Advisor (role not formally stated) | Myat Su Yin Maung, signs her e-mails **"Lin"** | **"Lin" and "Myat Su Yin" are the SAME person.** Co-author of P1 Suttirat et al. 2026 ("Su Yin, M.", data curation). Works on Bangkok time; affiliation not stated in the e-mails (probably Mahidol, unverified). Gave the HDX COD-AB, DHIS2 and DART tips (meeting chat 2026-11-02). Best contact for Thailand data / CS1. |

Meetings with all three are online; Bremen and Bangkok time differ (Bangkok = Bremen + 6 h in winter).
Thomas's October 2026 feedback (e-mail of 9 Oct 2026 to Peter and Lin) is quoted in §3.

Note: Peter Haddawy is a co-author of the main case-study paper (§4, P1).
His listed author contribution there is "Writing – review & editing" only;
data curation was done by Suttirat, Chadsuthi, Aekthong, Su Yin (Mahidol).

## 3. Supervisor feedback and resulting thesis strategy

**Feedback (Barkowsky, mail to Haddawy and "Lin", Oct 2026):** The system does
what it should (describe a dataset → suitable sources selected → integrated
table; alternatives, more data; well documented and interactively explorable).
Missing: a grounded motivation. Next step: look into **sample publications
(data-based modeling)** and use them

1. as **motivation** for the work,
2. to **derive the system's requirements**,
3. as **case studies** to demo the system's capabilities.

**Core weakness to fix:** the original requirements catalogue
(`docs/requirements/anforderungskatalog.tex`, FR-01…FR-22, NFR-01…NFR-09) was
written without derivation from literature. Each requirement should be traced
to a publication (traceability matrix) or justified otherwise (e.g. usability
for non-programmers).

### 3.1 Argument chain for the Motivation chapter

```
(1) Researchers build data-based climate-health models
      e.g. Suttirat et al. 2026 (dengue, Thailand)
(2) Before modelling they must perform many manual data-preparation steps
      evidence: P1 Methods, p. 4–5 (see §4 quotes)
(3) These steps are typical, not specific to one study
      evidence: P4 Lowe et al. 2021 + further papers [TODO]
(4) They require programming (pandas, R), knowledge of data sources, time
      evidence: P1 p. 4–5, 8 ("pandas for data manipulation", R 'dismo');
      P3 OpenDengue quotes on difficulty of finding/standardising data
(5) Existing tools do not cover these steps together
      evidence: Related Work [TODO: verify each tool from its docs]
(6) This system automates steps X of them → researchers focus on modelling
      evidence: capability table §5 + case studies §7
```

### 3.2 Evaluation idea ("P → data → model → system → P")

Take a published study P → extract its data needs → state them as a natural-
language request to the system → obtain the integrated dataset → compare with
P's data (variables, sources, resolution, lags) and count manual steps in P vs.
in the system → optionally rerun a simple analysis (e.g. lagged correlation)
and check whether P's main finding qualitatively holds.

**Confirmed by Thomas 2026-11-19 (M3):** find other published disease-modelling
studies (dengue is one), look at the data they used, and show that the system
produces the same dataset from the same requirements. This is the main
evaluation method.

---

## 4. Verified literature

Status legend: **VERIFIED** = existence + DOI checked and the listed facts
were read in the full text. **PARTLY** = existence/DOI checked, details not yet
read in full text.

### P1 — Suttirat et al. 2026 (MAIN CASE STUDY) — VERIFIED

- **Citation:** Suttirat P, Chadsuthi S, Aekthong S, Rocklöv J, Bicout DJ,
  Haddawy P, Su Yin M, Lawpoolsri S, Modchang C. *Machine learning reveals
  temperature as a key predictor of dengue risk across Thailand's provinces:
  A 20-year analysis.* PLoS Negl Trop Dis 20(7): e0014590, published
  2026-07-28. DOI: 10.1371/journal.pntd.0014590. License CC BY.
- **Data + code:** https://doi.org/10.5281/zenodo.21053822
- **Local files:** `docs_ka/motivacia/papers/suttirat_2026_plosntd.pdf`
  (original), `docs_ka/motivacia/papers/suttirat_2026_targmani.pdf`
  (Georgian study translation — NOT citable).
- **Facts (from full text):**
  - Monthly dengue hemorrhagic fever (DHF) cases, 77 provinces, 2003–2022,
    Bureau of Epidemiology, Ministry of Public Health Thailand (p. 5).
  - Bueng Kan cases merged into Nong Khai (administrative split 2011) (p. 5).
  - Climate: **TerraClimate** (~4 km grid), NOT ERA5. Six variables:
    precipitation, Tmin, Tmax, soil moisture, vapour pressure, wind speed (p. 5).
  - Gridded data "spatially averaged to the provincial level" — weighting
    method not stated (p. 5).
  - 19 bioclimatic indicators via R package `dismo` (p. 5).
  - Socioeconomic: GPP (NESDC, inflation-adjusted), population + household
    size (BORA), household income (NSO, biennial, linearly interpolated with
    pandas) (p. 5).
  - Annual socioeconomic values assigned to every month of the year (p. 4–5).
  - Remote sensing: MODIS MOD09A1, NDVI and MNDWI as % of provincial pixels (p. 5).
  - 54 features total, of which 24 are lag features (lags 1, 2, 3 months for
    all climate and remote-sensing variables) (Table 1, p. 6–7; p. 7).
  - Outcome: monthly DHF incidence per 100,000 per province, binarised at the
    training-period national median 2.78/100,000 (p. 7).
  - Model: XGBoost + SHAP; train 2003–2016, test 2017–2022 (p. 5–8).
  - Tools: Python 3.10, pandas, numpy, scikit-learn, XGBoost, SHAP (p. 8).
  - Findings: temperature 7 of top-10 features; thresholds ~21 °C (tmin lag 1)
    and ~32 °C (tmax lag 3); precipitation minor; GPP 4th; COVID-19 degraded
    AUC to 0.62 (2021) (p. 9–14).
  - Maps use HDX Thailand subnational boundaries (cod-ab-tha) (Fig. 1, p. 10).
- **Verified quotes:**
  - "Gridded climatic and remote-sensing data were spatially aggregated to the
    provincial level; lagged variables and bioclimatic indices were then
    derived from monthly provincial temperature and precipitation series.
    Socioeconomic data were obtained directly at the provincial level: the
    biennially reported household income series was linearly interpolated to
    fill missing years, and all socioeconomic series were then upsampled to
    monthly resolution by assigning each year's reported value (typically
    released at year-end) to every month of that year." (Methods >
    Methodology workflow, p. 4)
  - "To capture delayed environmental effects on dengue transmission, we
    generated 1-, 2-, and 3-month lagged values for all climate and remote
    sensing variables, expanding our feature set to account for temporal
    dependencies in disease dynamics." (Methods, p. 7)
  - "Most existing models suffer from a limited geographic scope or analyze
    only short time periods [28,30,31]." (Introduction, p. 3)
  - "Future modeling efforts should consider incorporating real-time mobility
    data, healthcare utilization patterns, and other behavioral indicators to
    maintain predictive accuracy during unprecedented circumstances."
    (Discussion, p. 18)
  - "More broadly, our findings suggest that the next generation of dengue
    prediction systems will need to combine environmental signals with
    real-time indicators of mobility, vector populations, and surveillance
    coverage to remain reliable through periods of societal change."
    (Conclusions, p. 19)
  - "All analyses were conducted using Python 3.10 with the following key
    packages: pandas for data manipulation, numpy for numerical operations,
    scikit-learn for preprocessing and evaluation, XGBoost for model
    training, and SHAP for interpretability analysis." (Methods > Machine
    learning approach > Implementation details, p. 8)
  - "we derived 19 bioclimatic indicators from monthly temperature and
    precipitation data using the R package `dismo'" (Methods > Climate
    variables, p. 5)
  - "The household income series, reported biennially by the Thai
    authorities, was linearly interpolated using the pandas interpolate
    method to fill missing years." (Methods > Socioeconomic indicators, p. 5)
- **Argument "programming required" (chain step 4; NFR usability /
  no-code):** P1's data preparation was done with own scripts in Python
  (pandas) and R (`dismo`) — see the three quotes above. The system offers
  the same preparation steps via natural language / form without programming.
  ⚠ Careful wording: the P1 authors are modelers who CAN program; they do not
  say it was hard. The argument is: *this workflow presupposes programming
  skills*, which is a barrier for researchers without them (e.g.
  epidemiologists, public-health staff) — that is the thesis author's
  interpretation, not the paper's claim.
  German draft: „Die Datenaufbereitung erfolgte in eigenen Skripten mit
  Python (pandas) und R (dismo) [P1, S. 5, 8]. Ein solcher Arbeitsablauf
  setzt Programmierkenntnisse voraus, über die nicht alle Forschenden im
  Bereich Public Health verfügen [CITE: TODO — find a source on programming
  skills / data-science skills gap in public health]. Das hier entwickelte System stellt
  vergleichbare Aufbereitungsschritte ohne Programmierung bereit.“
- **Use in thesis:** motivation (manual ETL steps), requirement derivation
  (incidence/100k, lags 1–3, Tmin/Tmax, subnational aggregation), case study 1.

### P2 — Colón-González et al. 2021 — PARTLY

- *Projecting the risk of mosquito-borne diseases in a warmer and more
  populated world: a multi-model, multi-scenario intercomparison modelling
  study.* Lancet Planet Health 2021; 5: e404–14.
  DOI: 10.1016/S2542-5196(21)00132-7.
- Uses climate MODEL PROJECTIONS (4 GCMs, RCP/SSP scenarios), outcome =
  length of transmission season and population at risk (not incidence/100k,
  not ERA5).
- **Use only for general motivation** (climate change expands dengue/malaria
  risk). Not suitable to justify FR-17 or ERA5.

### P3 — Clarke et al. 2024 (OpenDengue) — VERIFIED (full text read 2026-10-31)

- Clarke J, Lim A, Gupte P, Pigott DM, van Panhuis WG, Brady OJ.
  *A global dataset of publicly available dengue case count data.*
  Sci Data 11, 296 (2024). DOI: 10.1038/s41597-024-03120-7. Type: Data Descriptor.
  (Correct title — NOT "OpenDengue: data platform for global dengue
  surveillance and forecasting".)
- **Dataset citation (preferred, cite IN ADDITION to the paper):** Clarke J,
  Lim A, Gupte PR, Pigott DM, van Panhuis WG, Brady O (2023). OpenDengue: data
  from the OpenDengue database. Version [1.2]. figshare. Dataset.
  https://doi.org/10.6084/m9.figshare.24259573
- **Local files:** `docs_ka/motivacia/papers/clarke_2024_opendengue.pdf`,
  `docs_ka/motivacia/papers/clarke_2024_targmani.pdf` (Georgian study
  translation — NOT citable).
- **Facts:** v1.2: >56 million cases, 102 countries, 1924–2023, 843 sources;
  99.8 % of records weekly/monthly; subnational for 40 countries; >95 % from
  ministries of health (p. 1, 8). Three extracts: best national (Admin0),
  maximised temporal, maximised spatial resolution (p. 5, 7). Records are not
  made spatially consistent (Admin2 sum may differ from Admin0) (p. 5). Epi
  weeks converted with R `EpiWeek`, CDC definition: week 1 contains >= 4
  January days, Sunday–Saturday (p. 5). `dengue_total` = all severities and
  confirmation methods (p. 5) — differs from P1, which uses DHF only. Imputed /
  zero-filled records flagged with a UUID suffix (p. 5–6). Manual extraction:
  PDF scraping (pdftools, tabulizer), WebPlotDigitizer for figures, Google
  Translate, hand transcription, column standardisation in R (p. 4). Source
  metadata: access date, URL, navigation steps, search terms (p. 4). v1.1 had
  duplicate counts for the Americas, fixed in v1.2 (p. 8). New versions at
  least every 6 months (p. 12). **Licence: CC BY-SA — all adaptations must be
  shared under the same terms** (p. 12).
  **UPDATE 2026-11-01 (Claude, checked online):** the CURRENT release V1.3
  (figshare 10.6084/m9.figshare.24259573, version 4, 2025-05-27) and
  opendengue.org state **CC BY 4.0**. The paper's CC BY-SA applies to the
  earlier releases it describes. Which release built our bundled file is
  still open (A13); data reach 2025-03, consistent with V1.3. Table 1 (p. 2) compares Tycho, PAHO
  PLISA, ECDC, GIDEON, ProMED (useful for Related Work, health-data side).
- **Verified quotes:**
  - "Tracking the expansion of the burden of dengue is challenging due to the
    difficulties in collecting and aggregating consistent and comparable dengue
    incidence and prevalence data." (Background & Summary, p. 1)
  - "While many countries regularly publish dengue case statistics, they can
    often be difficult to find and no single database aggregates data from
    multiple countries to assess trends at the global level." (p. 1)
  - "Gathering data across all dengue endemic regions would enable re-analysis
    to better understand the drivers of transmission, monitor progress towards
    disease reduction targets, evaluate the impact of public health
    interventions and model the possible future burden and spatial limits
    under different climate scenarios." (p. 1)
  - ProMED "does not have tabular machine readable download options and while
    a very useful resource, requires substantial manual processing." (p. 2)
  - "To date, no repository has been able to combine global coverage, public
    availability, machine readable accessible formats at high spatial-temporal
    resolution and sustained updates over long time periods." (p. 2)
  - "Dengue case data exists in multiple formats from a wide variety of sources
    that require various processing methodologies. Detailed source metadata is
    important to ensure case counts can be traced back to their original
    reporting source, and to enable assessment of comparability between
    sources. Locating, extracting, processing and standardising data all takes
    time but is essential to enable reuse and re-analysis." (p. 2) <- KEY QUOTE
  - "Examples include identifying worst affected areas and years,
    understanding drivers of transmission such as climate factors and
    interventions and predicting future trends and outbreak risk."
    (Usage Notes, p. 9)
  - "Applications that explore changes in dengue dynamics over time including
    time series analysis, forecasting and national programme evaluation should
    use the temporal extract which preferentially selects data records that
    maximise the temporal resolution of the data." (Usage Notes > Choice of
    extract, p. 10)
  - "It is recommended for users to specify which version of OpenDengue they
    use in their analyses and routinely check for updates at relevant points in
    their project lifecycle." (Usage Notes > Dataset version control, p. 12)
- WARNING: these quotes concern the HEALTH-data side. The paper does NOT say
  that users must join climate data themselves. Argument (thesis author's
  interpretation): OpenDengue solves case-data collection; joining with
  climate — named by the authors as a use case — remains the researcher's job;
  the system performs that step.
- **Use in thesis:** motivation (chain steps 2 and 4: "takes time", "manual
  processing"), provenance requirement (FR-18), requirements: correct extract,
  version citation, licence; Related Work (Table 1).

### P4 — Lowe et al. 2021 (Brazil) — VERIFIED (full text read 2026-10-31)

- Lowe R, Lee SA, O'Reilly KM, Brady OJ, Bastos L, Carrasco-Escobar G,
  de Castro Catão R, Colón-González FJ, Barcellos C, Carvalho MS,
  Blangiardo M, Rue H, Gasparrini A. *Combined effects of hydrometeorological
  hazards and urbanisation on dengue risk in Brazil: a spatiotemporal
  modelling study.* Lancet Planet Health 2021; 5(4): e209–e219.
  DOI: **10.1016/S2542-5196(20)30292-8**. Licence CC BY 4.0.
  Data + R code: github.com/drrachellowe/hydromet_dengue, Zenodo
  10.5281/zenodo.4632205.
- **Local files:** `docs_ka/motivacia/papers/lowe_2021_lancetph.pdf`
  (original, from Fiocruz ARCA repository), `lowe_2021_targmani.pdf`
  (Georgian study translation — NOT citable). Page numbers = journal pages e209–e219.
- **Data & preprocessing (Methods, p. e211–e212):**
  1. Monthly notified dengue cases, 558 microregions, 2001-01 … 2019-12, SINAN
     via DATASUS (Ministry of Health). (Summary says "January, 2019" —
     inconsistency in the paper; Methods says December 2019.)
  2. Yearly population estimates (IBGE via DATASUS) → incidence per 100 000 per
     month (Ministry definition). Paper does NOT say how annual population was
     mapped to months — do not claim interpolation.
  3. Climate: CRU TS v4.04, monthly mean daily Tmin, Tmax, self-calibrated
     PDSI, 0.5° grid, 2000-01 … 2019-12 — **one extra year before the first
     case observation "to allow for a lag period"**.
  4. Spatial aggregation with R `exactextractr`: mean of grid cells within each
     microregion, partially covered cells **area-weighted**.
  5. Socioeconomic: % urban + % piped water access (2010 census, static);
     water-supply interruptions (SNIS 2000–2016) = count / (years × municipalities).
  6. Collinearity check with **Pearson r** (urban vs water access r = 0.73 →
     water access dropped).
  7. DLNM lags **0–6 months** for Tmin, Tmax, PDSI; Tmin + PDSI fitted better
     than Tmax (p. e215).
  Model (out of system scope): Bayesian hierarchical negative binomial,
  R-INLA, state-month + microregion-year random effects.
- **Findings:** 12 895 293 cases; risk up 0–3 months after extremely wet
  conditions (max RR 1.56 at lag 1) and 3–5 months after drought (max RR 1.43
  at lag 4); drought effect stronger in highly urbanised areas, wet effect
  stronger in rural areas (Table, p. e216).
- **Limitations (p. e217):** passive surveillance; only 10–30 % lab-confirmed;
  misclassification with Zika/chikungunya since 2016; static 2010 urbanisation.
- **Verified quotes:**
  - "The effect of climate variability and climate change on dengue
    transmission is complex, non-linear, and often delayed by several weeks to
    months, which limits the inferences that can be made from traditional
    linear modelling methods." (Introduction, p. e211)
  - "We obtained monthly notified dengue cases for each of the 558
    microregions of Brazil between January, 2001, and December, 2019, from the
    Notifiable Diseases Information System, which is freely available via the
    Ministry of Health Information Department (DATASUS)." (p. e211)
  - "The monthly mean daily minimum temperature (Tmin; °C), maximum
    temperature (Tmax; °C), and the self-calibrated PDSI were obtained from the
    Climatic Research Unit gridded Time Series (version 4.04), for the period
    January, 2000, to December, 2019, at a spatial resolution of 0·5° longitude
    × 0·5° latitude (data for 2000 were extracted to allow for a lag period
    before the first dengue observation in January, 2001)." (p. e211)
  - "The gridded datasets were aggregated to each microregion using the
    exactextractr package in R (version 4.0.2), by calculating the mean of grid
    boxes lying within each microregion. Grid boxes that were partially covered
    by the microregion were weighted by the percentage that lay within the
    microregion." (p. e211)
  - "DLNMs were used to explore possible non-linear and delayed associations
    between dengue incidence, temperature (Tmin and Tmax), and the PDSI from 0
    to 6 months." (p. e212)
  - "All data used in this study is open access and freely available on the
    internet, see the methods section for details." (Data sharing, p. e218)
  - "SAL collated and managed the database and helped with visualisation and
    drafting of the manuscript. CB, RdCC, and MSC collected data and did a
    literature search." (Contributors, p. e218)
- WARNING: the paper does NOT say data preparation was difficult or
  time-consuming. Allowed argument (thesis author's interpretation): data were
  open but came from five heterogeneous sources (SINAN/DATASUS, IBGE, CRU TS,
  2010 census, SNIS) with different formats and resolutions (monthly, annual,
  static, multi-year aggregate, 0.5° grid), and database collation is listed
  as a separate contributor task -> "open is not the same as analysis-ready".
- **Use in thesis:** chain step 3 ("steps are typical": steps 1–4, 6, 7 also
  in P1); requirements FR-17 (incidence), Tmin/Tmax (task C), lag columns
  (task B, 1–6 justified), lag buffer (A22), spatial aggregation limitation
  (A6), case-definition warning (A15a); possible Case Study (open data + code).

### P5 — Keshav 2007 (method, not cited in thesis necessarily)

- S. Keshav, "How to Read a Paper", ACM SIGCOMM CCR, 2007 — reading method.

### P6 — Nissan, Ukawuba & Thomson 2021 (malaria) — VERIFIED (full text read 2026-12-07)
- **Ref:** Nissan H., Ukawuba I., Thomson M. (2021). Climate-proofing a malaria
  eradication strategy. *Malaria Journal* 20, 190. doi:10.1186/s12936-021-03718-x.
  Review, CC BY 4.0. Affiliations: LSE Grantham Institute; IRI and Mailman School,
  Columbia University. bib key `nissan2021`.
- **Files:** `docs_ka/motivacia/papers/nissan_2021_malariaj.pdf` (16 pp.),
  Georgian study translation `nissan_2021_targmani.tex/.pdf`.
- **Correction** (doi 10.1186/s12936-021-03747-6, PMC8111891, read 2026-12-09):
  formatting only — the six "Practical recommendations" were not numbered and the
  last sentence of the Box was outside the box in the PDF. No quoted text affected.
- **Verified quotes (page = journal PDF):**
  - p. 2: "Malaria has always been understood as a climate-sensitive disease, with
    transmission historically associated with summer months in temperate zones and
    humid lowlands in tropical regions."
  - p. 4: "Given the non-linear dependence of malaria transmission on changes in
    temperature and rainfall, climate variability has much more important
    implications for efforts to control and eliminate malaria than gradual
    long-term trends, particularly for rainfall."
  - p. 4: WMO recommends trends only between windows of "at least 30 years in duration".
  - p. 5: "These changes favour malaria transmission within an optimum relative humidity range of approximately 60–80%" (their refs [29], [30]).
  - p. 6: "The interaction of minimum and maximum temperature with rainfall may
    complicate the impact on malaria [...]" and "Lag relationships exist between
    temperature, humidity, rainfall and their individual and combined effect on
    malaria transmission, increasing the difficulty of untangling relationships."
  - p. 7: "lack of sufficiently-long data records on malaria incidence, vector
    control programmes and local climate [...]".
  - p. 9: "uncertainty in the temperature data was by far the most significant
    source of uncertainty"; global climate datasets "are based on sparse
    meteorological observations, particularly in Africa [...] only as reliable as
    the data that went into them".
  - p. 11: "This invaluable resource is largely underutilized by the public health
    community." + information "at the appropriate timescale and spatial resolution".
  - p. 13: ENACTS (national station + satellite + reanalysis, national repositories).
- **Use:** Kap. 2 (malaria climate-sensitive); Kap. 1/2 motivation (p. 11
  "underutilized"); Kap. 3 one paragraph: FR-23 (lags), FR-24 (Tmin/Tmax), FR-28
  ("at any particular locality") also hold for malaria; Kap. 4 ENACTS (verify
  official page); Kap. 8 limits (global reanalysis, short series vs 30-year rule,
  humidity not offered); Kap. 9 (humidity, lags > 6 months).
- **Do NOT:** cite Hacket 1937, Parham & Michael, Botswana/Venezuela studies
  directly (secondary: "zit. nach Nissan et al. 2021"); do not use the
  eradication-policy critique.

### P7 — Usmani et al. 2021 (cholera) — VERIFIED (full text 2026-12-07, pages checked in journal PDF 2026-12-09)
- **Ref:** Usmani M., Brumfield K. D., Jamal Y., Huq A., Colwell R. R., Jutla A.
  (2021). A Review of the Environmental Trigger and Transmission Components for
  Prediction of Cholera. *Tropical Medicine and Infectious Disease* 6(3), 147.
  doi:10.3390/tropicalmed6030147. Review, CC BY 4.0. bib key `usmani2021`.
- **Files:** `docs_ka/motivacia/papers/usmani_2021_tropicalmed.pdf` (13 pp.,
  downloaded by Sergi 2026-12-09), Georgian translation `usmani_2021_targmani.tex/.pdf`.
- **Verified quotes (page = journal PDF, "x of 13"):**
  - p. 1 (Abstract): "Climate variables influence the occurrence, growth, and
    distribution of Vibrio cholerae in the aquatic environment. Together with
    socio-economic factors, these variables affect the incidence and intensity
    of cholera outbreaks."
  - p. 2: "The dominant hypothesis for epidemic cholera is related to conditions
    when the air temperature is suddenly anomalously high and excess rainfall occurs
    with insufficient and/or damaged WASH infrastructure in the region." (checked
    verbatim against PDF 2026-12-09; the hypothesis itself cites refs [14,15])
  - p. 4: environmental parameters (SST, sea surface height, chlorophyll,
    precipitation, salinity) "suggested their use in cholera risk prediction";
    p. 4 also the "four weeks" trigger hypothesis = their ref. [15] (secondary).
  - p. 6: "The integration of environmental variables into SEIR models will
    therefore be expected to yield better performance."
  - p. 7: "models relying solely on the variability of environmental factors have
    shown remarkable success in real-time cholera prediction".
  - p. 8: climate-change / emergence quotes (Discussion).
- **Use:** Kap. 2 (cholera climate-sensitive, environmental trigger); Kap. 8
  limitation: cholera/malaria in the system only annual national WHO GHO data,
  while trigger models work weekly/local; Kap. 9: SST, chlorophyll, salinity,
  anomalies not offered.
- **Do NOT:** cite the "four weeks" trigger hypothesis as Usmani's own finding —
  it is their reference [15] (secondary: "zit. nach Usmani et al. 2021");
  no direct citation of Baracchini or Jutla works via this review.

### P8 — Hersbach et al. 2020 (ERA5) — PARTLY VERIFIED (metadata + abstract, 2026-12-09)

- Hersbach H, Bell B, Berrisford P, Hirahara S, Horányi A, Muñoz-Sabater J,
  Nicolas J, Peubey C, Radu R, Schepers D, Simmons A, Soci C, et al. (43
  authors). *The ERA5 global reanalysis.* Q J R Meteorol Soc 146(730):
  1999–2049 (2020). DOI 10.1002/qj.3803. CC BY 4.0. Bib key `hersbach2020`.
- Checked: metadata via Crossref API; abstract read (Crossref). Bib entry
  proposed by Gemini, confirmed by Claude. Full 51-page PDF NOT read (Wiley
  blocks automated download).
- **Facts (Abstract only):** produced by ECMWF within the Copernicus Climate
  Change Service (C3S); global atmosphere, land surface, ocean waves from 1950
  onwards; replaces ERA-Interim; based on IFS Cy41r2; horizontal resolution
  31 km (ERA-Interim 80 km); hourly output; ensemble uncertainty estimate.
- **Use:** Kap. 2.2 (ERA5 = reanalysis of ECMWF/C3S, hourly, 31 km), cited
  as `\parencite[Abstract]{hersbach2020}`. Do NOT claim anything beyond the
  abstract (e.g. "most used reanalysis") without reading the full text.

### P9–P12 — Sources for Kap. 2.3 (ETL) and 2.4 (LLM) — VERIFIED 2026-12-09

All four: metadata checked via Crossref API; wording checked in the full text
(open versions). Only paraphrases used in the thesis, no direct quotes.
- **P9 Vassiliadis P (2009).** A Survey of Extract–Transform–Load Technology.
  Int J Data Warehousing and Mining 5(3):1–27, doi 10.4018/jdwm.2009070101.
  Author's PDF (cs.uoi.gr, journal layout, same page numbers). Bib `vassiliadis2009`.
  p. 1: ETL = processes for initial loading and periodic refreshment of a data
  warehouse; three problems: different schemata -> common global schema;
  quality problems ("conflicting or missing information"); regular refresh.
  p. 2: tasks (i) extraction, (ii) transportation, (iii) transformation incl.
  computation of new values, (iv) isolation and cleansing of problematic
  tuples, (v) loading. Use: Kap. 2.3 definition.
- **P10 Wilkinson MD et al. (2016).** The FAIR Guiding Principles for
  scientific data management and stewardship. Sci Data 3:160018, doi
  10.1038/sdata.2016.18 (Europe PMC PMC4792175). Bib `wilkinson2016`.
  Principles verbatim: "R1.1. (meta)data are released with a clear and
  accessible data usage license"; "R1.2. (meta)data are associated with
  detailed provenance". Use: Kap. 2.3 provenance (FR-18), licences.
- **P11 Ji Z et al. (2023).** Survey of Hallucination in Natural Language
  Generation. ACM Comput Surv 55(12):1–38, doi 10.1145/3571730. Bib `ji2023`.
  Wording checked in arXiv 2202.03629 (page numbers differ from the journal ->
  cite by section). Sect. 2: hallucination = "the generated content that is
  nonsensical or unfaithful to the provided source content"; Sect. 2.1:
  intrinsic (contradicts the source) vs extrinsic (cannot be verified from
  the source).
- **P12 Huang L et al. (2025).** A Survey on Hallucination in Large Language
  Models: Principles, Taxonomy, Challenges, and Open Questions. ACM Trans Inf
  Syst 43(2):1–55, doi 10.1145/3703155. Bib `huang2025`. Wording checked in
  arXiv 2311.05232 -> cite by section. Sect. 1: LLMs generate "plausible yet
  nonfactual content"; convincing human-like responses make detection
  difficult. Sect. 2: factuality vs faithfulness hallucination. Sect. 2.1:
  LLMs = general-purpose transformer-based models trained on massive corpora
  (GPT-3, PaLM, LLaMA, GPT-4, Gemini); emergent abilities: in-context
  learning, chain-of-thought, instruction following.

### Candidates still to find

- Case study 2: malaria or cholera paper with MONTHLY/WEEKLY data and open data.
- Related-work systems to verify from official docs: Copernicus Climate Data
  Store, Google Earth Engine, IRI ENACTS, DHIS2 Climate & Health / CHAP,
  Malaria Atlas Project, WHO GHO.

---

## 5. System capabilities vs. P1 data-preparation steps

(Checked against code on 2026-10-31. Update when code changes.)

| # | Manual step in P1 | System today | Code | Status |
|---|---|---|---|---|
| 1 | Retrieve data from several sources | Source discovery, OpenDengue, WHO GHO, ERA5/NASA POWER, World Bank/UN WPP, upload; NL request via Gemini | `source_discovery.py`, `case_data.py`, `climate.py`, `population.py`, `who_gho.py`, `llm.py` | ✓ |
| 2 | Harmonise changing admin units (Bueng Kan → Nong Khai) | not supported (country level only) | — | ✗ |
| 3 | Climate variables Tmin, Tmax, etc. | mean temperature, precipitation and (since 2026-11-01, FR-24) Tmin/Tmax from ERA5 / NASA POWER (TMD: none); no soil moisture, vapour pressure, wind, bioclim | `climate.py` | ~ |
| 4 | Spatial aggregation of grid to province | climate from ONE point (lat/lon) per country | `climate.py` | ✗ |
| 5 | Lag 1–3 feature columns | lags 0–3 only as correlations in the report | `statistics.py` | ~ |
| 6 | Bioclimatic indices | not supported | — | ✗ |
| 7 | Linear interpolation of missing years | Population: annual values anchored at 1 July and linearly interpolated to monthly/daily values; missing middle years interpolated; outside the available years held constant (`population.py::_interpolate_annual_population`). Before 2026-10-31 it was a step function with nearest-year fill. (`etl.py:202` is the separate case-rate downscaling, FR-20.) | `population.py` | ✓ (fixed 2026-10-31, A17: annual values anchored at 1 July, linear interpolation, constant outside available years) |
| 8 | Annual → monthly resolution | resolution handling, mass-preserving downscaling (FR-20) | `etl.py` | ✓ |
| 9 | Incidence per 100,000 | yes (FR-17) | `population.py`, `etl.py` | ✓ |
| 10 | Remote sensing (NDVI, MNDWI) | out of scope | — | ✗ |
| 11 | Join everything into one table | core function | `etl.py` (`run_integration`) | ✓ |
| 12 | Document steps (provenance) | automatic audit trail + LLM explanation (FR-18) | `etl.py`, `llm.py` | ✓ (P1 omits some details, e.g. averaging method) |

Important data facts: bundled case data is national (`*_by_iso3.csv`);
WHO GHO data (malaria, cholera) is **annual** only. Thailand dengue in the
bundled file: 2009-01 … 2025-03 (195 months) — implies an OpenDengue version
newer than 1.2; extract and build procedure undocumented. OpenDengue
`dengue_total` = all cases (P1 uses DHF only, so numbers will differ).

### 5.1 Requirements derived from literature (candidates)

| ID | Requirement | Source | Decision |
|---|---|---|---|
| FR-new-1 | Subnational (admin-1) spatial units | P1 | open — ask supervisors |
| FR-new-2 | Area-averaged gridded climate per region (instead of a point) | P1 | open |
| FR-24 (was FR-new-3) | Tmin / Tmax variables, aggregated as mean of daily min/max | P1 (p. 5), P4 (p. e211 "monthly mean daily minimum temperature") | implemented 2026-11-01 (task C); PDF table pending (A16) |
| FR-23 (was FR-new-4) | Lagged climate feature columns (lag 1–6) in output table, computed with a climate lag buffer before start_date | P1, P4 (p. e211) | implemented 2026-11-01 (task B); backend only, frontend display/export pending |
| FR-17 (existing) | Incidence per 100,000 | P1 (p. 7) | justified |
| FR-19 (existing) | Lagged correlations 0–3 | P1 (p. 7), P4 | justified |
| FR-new-5 | Lagged outcome columns (cases/incidence lag 1–3) | P1 p. 9–10: residual autocorrelation (lag-1 0.54) removed by adding previous month's risk status | proposed (RECOMMENDATIONS A1b) |
| FR-new-6 | Optional non-climate covariates (interventions, mobility) | P1 p. 18–19 (COVID-19 failure, AUC 0.62) | Future Work |
| — | Limitation of FR-19: Pearson r measures only linear association; P1 found non-linear threshold effects (~21 °C tmin-1, ~32 °C tmax-3, p. 12) | P1 | mention in thesis; Spearman ALREADY implemented (statistics.py) — threshold effects still not captured |
| FR-20 (existing) | Temporal resolution harmonisation | P1 (p. 4–5) | justified; note P1 repeats annual values (level variable) while FR-20 preserves sums (count variable) — discuss in thesis |

---

## 6. Known FALSE claims (from earlier AI output — never use)

- ✗ "Suttirat et al. used ERA5" → they used **TerraClimate**.
- ✗ "Suttirat et al. state that collecting/harmonising the data required huge
  manual effort" → no such sentence in the paper.
- ✗ "Suttirat paper published 2024/2025" → published **2026-07-28**.
- ✗ "Colón-González et al. 2021 required incidence per 100,000 / used ERA5".
- ✗ "OpenDengue authors emphasise that researchers must join climate data
  themselves" — not stated.
- ✗ OpenDengue title "data platform for global dengue surveillance and
  forecasting" → wrong title.
- ✗ Lowe 2021 DOI ending in `-3` → correct `30292-8`.
- ✗ "Lowe et al. / Sirisena et al. — early warning systems" → no concrete paper.
- ✗ "Researchers spend up to 80 % of their time on data preparation" →
  no scientific source; do not use.
- ✗ "The system reproduces the Suttirat dataset exactly" → false (see §5).
- ✗ "90 seconds instead of 2 weeks" → never measured; only use measured numbers.
- ✗ Case study with WHO GHO malaria monthly lags → GHO is annual only.
- ✗ "Compare OpenDengue with WHO GHO dengue data" → WHO GHO has NO dengue indicator (checked 2026-11-01: 0 of
  3102 indicators mention dengue; malaria has many, e.g. MALARIA_CONF_CASES, MALARIA_EST_CASES). The yearly
  WHO comparison of F2 is therefore relevant for malaria/cholera (WHO as A, monthly upload/URL as B), not dengue.
- ✗ "Our 6-month Thailand correlation (Tmin lag 1, Tmax lag 3) confirms
  Suttirat et al." → n = 6, p > 0.05, seasonal confounding; never use as evidence.
- ✗ "Suttirat et al. aggregated daily Tmin/Tmax to monthly means" → they used
  monthly TerraClimate; the mean-of-daily-minima definition is from P4 (p. e211).

---

## 7. Case studies (plan)

| CS | Content | Status |
|---|---|---|
| CS1 | Reproduce (simplified, national-level) data preparation of P1: dengue Thailand, temperature + precipitation, lags, incidence/100k; compare with P1 / Zenodo data; count manual steps | planned |
| CS2 | Malaria or cholera study with monthly/weekly data (via CSV upload if needed) | paper to be found (Gemini task A2) |
| CS3 | Researcher's own CSV + automatic climate matching, ideally using open data of a paper (e.g. P1 Zenodo) | planned |

Measure, don't guess: time, number of manual steps, variable coverage,
correlation between system climate series and paper's series.

**CS1 method (decided 2026-10-31):** comparative run — same simplified target
dataset (Thailand, national, monthly, 2009–2022 (bundled data starts 2009), ERA5 temp + precip,
incidence/100k, lags) built (A) manually with Python/pandas and (B) with the
system; log time per step, manual steps, tools, lines of code, errors; then
check correctness by comparing both tables. Protocol:
`docs/thesis/evaluation_protocol_CS1.md`. Threats: single developer-tester
(learning effect), simplified scope vs. P1.

---

## 8. Citation and language rules (German thesis, English sources)

- Prefer **paraphrase** in German with citation (indirektes Zitat).
- Direct quotes from English sources stay in **English**, in German quotation
  marks „…", exact wording, with page number; omissions […], insertions [ ].
- Own translation of a quote must be marked "[eigene Übersetzung]".
- Translating without citing = plagiarism.
- Citation style: [TODO: ask supervisors — numeric (IEEE) or author-year].
  Use BibLaTeX + `csquotes` (`\enquote{}`).

---

## 9. Open questions / TODO

- [ ] Sergi: read P1 Methods (p. 4–8) + Table 1 in the original.
- [ ] Ask Haddawy: how long did data preparation for P1 take? (→ "persönliche
      Mitteilung" as evidence)
- [ ] Ask Haddawy: may the Zenodo data be used for CS1 comparison? (not answered 2026-11-02)
- [x] Ask supervisors: which of FR-new-1…4 to implement vs. list as limitation? (2026-11-02: subnational data required, D1)
- [x] Citation style: NOT a supervisor question any more; look it up in the official regulations (2026-11-02).
- [ ] Find 2–3 more modelling papers (supervisors 2026-11-02, D4) and CS2 paper.
- [x] Skills-gap source (D3) found 2026-11-19, see §10; quotes still to be checked in the PDFs by Sergi. Programming itself is NOT measured in either study -> draft wording says so.
- [ ] Subnational data for endemic countries (D1): plan sources (OpenDengue Admin1, boundaries, regional climate, regional population) + licences, then Thailand provinces MVP (new FR-28).
- [ ] Check Uni Bremen Prüfungsamt page: rules for AI tool use + declaration; formal thesis requirements (D8).
- [ ] Decide position of Related Work chapter (D7, open).
- [ ] Myat Su Yin (meeting chat 2026-11-02): Thailand admin boundary shapefiles on HDX: https://data.humdata.org/dataset/cod-ab-tha — check admin levels, format, licence, update date on the official page before use.
- [ ] Myat Su Yin (meeting chat 2026-11-02): two well-known systems for Related Work: DHIS2 (https://dhis2.org/) and DART, Viet Nam (https://www.dartdengue.org/) — describe only from official documentation / publications, with URL + check date.
- [ ] Verify Related Work systems from official documentation.
- [x] OpenDengue quotes with page numbers added (2026-10-31).
- [ ] Check which OpenDengue extract (temporal/national/spatial) and version built `backend/app/data/dengue_monthly_by_iso3.csv`, and how epi weeks spanning two months were assigned (no build script in repo).
- [ ] Thailand in the bundled dengue file starts 2009-01 (ends 2025-03): CS1 period must be 2009–2022 unless earlier OpenDengue data exists.
- [x] DONE 2026-11-01 (A16, FR-25): licence + Figshare DOI shown in every export and PDF (`config.py` license fields). Release of the bundled file still open (A13).
- [x] DONE 2026-11-01 (A14): OpenDengue V1.3 = CC BY 4.0 (figshare + opendengue.org); Open-Meteo API data CC BY 4.0 + ERA5 Copernicus licence; NASA POWER names no licence (asks for citation + notification); World Bank CC BY 4.0 (default); UN WPP 2024 CC BY 3.0 IGO; WHO GHO = WHO data terms (no CC; public-health use, no commercial promotion, modification needs authorisation); TMD not verified. URLs + date in `backend/app/config.py` comments. Original task: Verify exact CC BY-SA version (3.0 or 4.0) on opendengue.org / Figshare, and licences of all other sources (ERA5/Copernicus, Open-Meteo, NASA POWER, World Bank, WHO GHO) on official pages — record URL + check date (RECOMMENDATIONS A14).
- [x] DONE 2026-11-01 (task B, `services/lags.py`): Lag columns (task B) must fetch climate data `max(lag)` periods BEFORE start_date, otherwise first rows are empty (Lowe 2021 p. e211; RECOMMENDATIONS A22).
- [ ] Thesis: subsection on licensing (legal/ethical aspects), incl. ShareAlike consequence for system output (RECOMMENDATIONS B11).
- [x] FIXED 2026-10-31 (A17): population now linearly interpolated (`population.py::_interpolate_annual_population`). Former issue: population was NOT linearly interpolated (step function per year, nearest-year fill; verified in export `climate_health_dataset (4).csv`). See RECOMMENDATIONS A17.
- [ ] CSV/JSON export contains ONLY 6 data columns: no region, sources, dataset versions, licence, retrieval date or request parameters (verified 2026-10-31, `dataset_export_service.dart`). PDF report has steps + sources + "Generated" time (= run/cache time, not upstream retrieval date / dataset version). See RECOMMENDATIONS A16.
- [ ] Build traceability matrix (FR ↔ papers) in `anforderungskatalog.tex`.

## 10. Decision log

| Date | Decision |
|---|---|
| 2026-10-30 | Thesis strategy follows supervisor feedback: literature-based motivation, requirements derivation, case studies. |
| 2026-10-31 | P1 (Suttirat et al. 2026) chosen as main case-study paper (co-author = supervisor Haddawy). |
| 2026-10-31 | Why dengue only (prepared answer, see supervisor_meetings/2026-11-02): open MONTHLY data (OpenDengue) needed because climate effects appear at 0–6 month lags (P1, P4 p. e212); malaria (WHO GHO = modelled estimates, annual, 110 countries) and cholera (reported, annual, sparse: 216 rows / 71 countries) are wired in but annual; system is disease-agnostic (FR-12, CSV upload). Limitation acknowledged; CS2 should use another disease. |
| 2026-10-31 | P4 (Lowe 2021) fully read and translated: confirms typical steps (incidence, gridded climate -> area-weighted regional mean, Tmin/Tmax, lags 0–6, Pearson collinearity check); new requirements A22 (climate lag buffer before start date) and A23 (drought index, Future Work). |
| 2026-10-31 | Requirements catalogue deliberately consolidated (Sergi's decision): FR-01…FR-22, NFR-01…NFR-07; trilingual UI, LLM rate limit and API-key protection are no longer listed as requirements (features still exist in code). New requirements start at FR-23. |
| 2026-10-31 | Missing data: system will DETECT gaps and SUGGEST alternative sources (A18) and optionally COMPARE two sources (A19); automatic gap filling from another source deliberately NOT implemented (A20: different case definitions, resolutions, hidden source mixing) — Future Work only with user confirmation + per-row source column. Proposed new FR-23 lags, FR-24 Tmin/Tmax, FR-25 provenance, FR-26 gap detection, FR-27 comparison (to be confirmed by Sergi). |
| 2026-11-01 | Task E (FR-26, A18): `coverage.py` reports per column the share of missing periods, missing ranges and a deterministic reason (`outside_source_coverage`, `gaps_inside_source`, `not_provided_by_source` e.g. TMD temperature, `unknown`); lag-buffer months excluded; result cached and exported (metadata `data_coverage`, PDF). `DataCoverageCard` (ka/en/de) offers search / adjust-period (intersection with requested period) / other climate source — only pre-fills the form; gaps never filled (A20). Origin of FR-26 corrected by Claude: own export check + Clarke 2024 (Gemini had added Suttirat, who FILLS gaps, not detects them). Report: `docs_ka/motivacia/E_report.md`. |
| 2026-11-01 | Task F (FR-27, A19): `POST /api/compare-sources` + `source_comparison.py` re-run `run_integration` for source A and B (lag_periods=[], no LLM call, main cache/export untouched) and report per variable n overlap, Pearson r (formatted p, never "significant"), mean difference B−A, MAD, relative MAD %; heuristic verdict (very_similar r≥0.90 & relMAD≤10 %, similar r≥0.70 & ≤25 %, else clearly_different; n<6 too_few_points) labelled "rule of thumb, not a statistical test"; climate note on shared seasonal cycle, cases note on case definitions. Cases only via custom_url; different resolutions → resolution_mismatch, no numbers. Claude fixes: constant series → r/p empty (was invented r=0, p=1); relative MAD empty when baseline ≈0; requests with uploaded files → clear 400 (uploads not stored server-side). Live Thailand 2010–2020 ERA5 vs NASA POWER: temperature r=0.94, −0.21 °C, relMAD 3.0 % (very_similar); precipitation r=0.93, +2.69 mm, relMAD 23.4 % (similar). Not in PDF/export yet (follow-up). Report: `docs_ka/motivacia/F_report.md`. |
| 2026-11-01 | Task F2 (FR-27 extension): source B can be a WHO GHO indicator (via /api/search-case-sources), custom_url, an uploaded CSV (new multipart POST /api/compare-sources/upload, file kept in memory only, 10 MB limit) or, for climate, TMD (only if API keys configured, `tmd_configured` in /api/options) / uploaded climate CSV. When WHO GHO (yearly) is involved, BOTH sides run at native resolution and are summed to COMPLETE calendar years only (12 months / all days present); partial or gappy years are excluded and listed (`excluded_years`), never filled or scaled (A20); no yearly→monthly disaggregation. Claude fixes: complete-year rule applied to both sides (Gemini applied it only to source A, so WHO as A + monthly B summed partial years), duplicated run_integration calls refactored into `_run_side`, blocking comparison moved to thread pool in the async upload endpoint, TMD hidden while options unknown. Report: `docs_ka/motivacia/F2_report.md`. |
| 2026-11-01 | Live test by Sergi found that FR-23 lags could NOT be requested from the form: task B added backend + table display, but no form control and the frontend never sent `lag_periods` (Claude had tested lags only via the API). Fixed by Claude: lag chips 1–6 in `request_form_card.dart`, `lagPeriods` in `IntegrationRequestParams`, sent in JSON and multipart requests; widget test. Also: comparison dialog taller with visible scrollbar. Lesson: verify every FR through the UI, not only the API. |
| 2026-11-01 | Significance rule fixed (`statistics.py::is_significant`): a lagged correlation is labelled "significant" only if n >= 10 pairs AND Pearson p < 0.05 AND Spearman p < 0.05. Found during the local Docker test (Thailand 2010-01…06): lag 3 had 3 pairs, Spearman rho = 1 -> scipy p = 0.0 -> labelled significant while Pearson p = 0.25; the step text said "p < 0.05 … p=0.25". Bug existed since commit 7427d3f. Thesis: good example for the validation chapter (tests passed, output still scientifically wrong). Rule now documented in FR-19 (DE/EN/KA) and TESTING_GUIDE; PDF stats table header "Significant*" with footnote; step text uses p<0.001 instead of a rounded p=0.0 and shows n. Also: LLM explanation is stripped of LaTeX $...$ (seen literally in the PDF). |
| 2026-11-01 | A16 (FR-25): provenance travels WITH the data. JSON export = `{"metadata", "data"}`; CSV stays a plain table + separate `<prefix>_metadata.json` (no `#` comment lines: Excel/pandas misread them). Metadata: disease, region, resolution, request echo, table period AND period actually covered by case counts, sources, licences, steps, retrieved_at, exported_at, system_version (APP_VERSION env or git commit), case-definition note (A15a). Backend adds `licenses` + `system_version` to the response. Lag columns now in table + CSV (not in PDF: too wide). Written by Claude with Sergi (plan: `docs_ka/motivacia/A16_gegma.md`). |
| 2026-10-31 | Checked real export (Thailand 2005–2010 monthly): no provenance in CSV/JSON; population step-wise per year — earlier claim "population interpolated (etl.py:202)" was WRONG, corrected. |
| 2026-10-31 | P3 (OpenDengue) fully read and translated; findings: extract / version / licence requirements, Thailand data only from 2009. |
| 2026-10-31 | Gemini tasks prepared (`docs_ka/motivacia/gemini_tasks_02.md`): A literature, B lag columns, C Tmin/Tmax. Code tasks only after A is reviewed. |
| 2026-11-01 | Task B (FR-23): lags are computed on the climate series fetched `max(lag_periods)` periods before start_date (buffer measured in target-resolution periods, decade = 10 years per lag), then cut back to the requested period; case/population rows never include the buffer. The series is reindexed to a complete period grid before shifting, so a missing period yields NaN instead of a silently wrong value (found in Claude review). Lag columns are dynamic fields of `PeriodRecord` (`extra="allow"`); report: `docs_ka/motivacia/B_report.md`. |
| 2026-11-19 | Regional data (D1) feasibility checked. OpenDengue V1.3 Spatial extract (GitHub `data/releases/V1.3/Spatial_extract_V1_3.zip`, inspected with pandas): Thailand 27,024 Admin1 rows, all monthly, 1993–2022; provinces 72 (1993–2002), 76 (2003–2010), 77 (2011–2022: BUNGKAN added) -> boundary harmonisation (Bueng Kan -> Nong Khai, P1 p. 5) becomes necessary; case definitions "Suspected and confirmed" (18,384 rows) and "Total" (8,640) -> check per year. 30 countries have monthly/weekly Admin1 data (e.g. Indonesia 46 regions 2004–2024, Mexico 32 weekly 2002–2022, Viet Nam 64 1994–2010). HDX COD-AB Thailand (HDX API package_show cod-ab-tha): Admin1 77 provinces, Admin2 928, Admin3 7,425; SHP/GeoJSON/GDB/XLSX; licence CC BY-IGO; source Royal Thai Survey Department, published by OCHA; boundaries 2022-01-01, reviewed 2025-10-30. Open: regional climate (A multi-point mean / B ERA5 area-weighted / C centroid), regional population, endemic-country source. Plan: `supervisor_meetings/2026-11-19_regionuli_monacemebi_gegma.md`. Draft (DE/EN/KA) updated: FR-28 row (planned), chat/map as usability requirements, Abgrenzung + open questions revised. |
| 2026-11-19 | Related systems from official pages (read 2026-11-19): DHIS2 (HISP Centre, Univ. Oslo; BSD-3; 80+ LMICs; Climate App uses ERA5-Land, CHIRPS via Google Earth Engine, aggregated to DHIS2 org units; CHAP modelling platform for forecasts/early warning; users: ministries of health, disease programmes) — some statements from page summaries, verify wording before citing. DART = Dengue Advanced Readiness Tools (OUCRU, Wellcome; Viet Nam: Hanoi, Ho Chi Minh City; district-level forecasts up to 4 weeks; ECMWF forecasts, ERA5, case/serotype, mosquito, mobility data; no publications listed on site). |
| 2026-11-19 | Skills-gap sources (D3), read via web fetch, verbatim quotes: (1) Boylan S, Kiosia A, Retford M, Pruner Marques L, Thedim Costa Bueno F, Islam MS, Wozencraft A (2025). Exploring the landscape of essential health data science skills and research challenges: a survey of stakeholders in Africa, Asia, and Latin America and the Caribbean. Front Public Health 13:1523873, doi 10.3389/fpubh.2025.1523873 — online survey, 262 respondents, 54 LMICs (convenience sample); Sect. 3.3.2: "a lack of essential health data science skills in global health ecosystem"; Table 1: "Lack of specific health data science skills". Respondents (checked 2026-11-19 in the article, Sect. 3.1.2/3.1.3): 276 responses from 61 countries, 262 kept from 54 LMICs; occupations: doctors/clinicians 16.5 %, academics 15.8 %, epidemiologists 10 %, senior researchers/PIs 9.2 %, data analysts 8.5 %, early career researchers 8.1 %, nurses 6.9 % (researchers + academics + epidemiologists + analysts ≈ 52 %, "about half"); institutions: academic 26.5 %, government research institutes 16.2 %, hospitals 14.6 %; convenience sampling (Sect. 2.1), so not representative (Sect. 5 also names selection bias). Rajamani 2026 = US governmental public health staff, not researchers: weaker support. (2) Rajamani S, Gunashekar DR, Ghimire U, Leider JP, Dixon BE (2026). Training needs in data, informatics and technical skills in the US governmental public health workforce. Front Public Health 14:1766682, doi 10.3389/fpubh.2026.1766682, CC BY — Abstract: "Results highlight a widespread training need in incumbent PH workforce to address the data-related/technical skills gaps"; Introduction: "Public health education in majority of academic programs does not include informatics and data science as one of the core competencies". (3) Rajamani S et al. (2025) JAMIA 32(4):748–754, doi 10.1093/jamia/ocaf019 (OUP, not CC): informatics skill gaps; "more than 20% perceived a gap". NONE of them measures programming/coding skills -> the thesis must say "data science / informatics skills", not "cannot program". Draft DE/EN/KA updated with (1)+(2), TODO "check quotes in PDF". **2026-12-09: both quotes verified verbatim in full text (Europe PMC PMC11985845 Sect. 3.3.2; PMC12901342 Abstract/Discussion); TODO removed in Kap. 1.** |
| 2026-11-19 | Regional inputs checked (official pages, 2026-11-19): Open-Meteo forecast + historical APIs accept multiple comma-separated coordinates in one request; free non-commercial tier "Less than 10'000 API calls per day, 5'000 per hour and 600 per minute"; >10 variables or >2 weeks per location count as fractional extra calls; how N locations in one request are counted is NOT stated (test or ask); data CC BY 4.0 with attribution "Weather data by Open-Meteo.com"; public research at public institutions = non-commercial. WorldPop: data CC BY 4.0 (hub footer); Global2 gridded population counts 100 m / 1 km for 2015–2030 (GeoTIFF) — admin1 totals would need zonal aggregation (not offered as such, not confirmed). Thai provincial population: official source = Bureau of Registration Administration (DOPA) registration counts, published yearly; portal licence NOT found. WHO dengue fact sheet (21 Aug 2025): "The disease is now endemic in more than 100 countries." — no country list -> endemic-country rule still needs a source with a list. |
| 2026-11-19 | Candidate paper for D4/CS2: Armando CJ, Rocklöv J, Sidat M, Tozan Y, Mavume AF, Bunker A, Sewe MO (2023). Climate variability, socio-economic conditions and vulnerability to malaria infections in Mozambique 2016–2018: a spatial temporal analysis. Front Public Health 11:1162535, doi 10.3389/fpubh.2023.1162535. Methods (verbatim, Sect. 2.2): weekly malaria cases (MoH surveillance) "first aggregated to monthly temporal resolution for 159 districts"; daily climate from NCEP reanalysis II (0.25°), aggregated to monthly (means; cumulative totals for precipitation); grid-to-district method NOT stated; WorldPop gridded population as denominator; lags "up to 6 months"; DLNM + BYM, INLA in R. Data availability (not verbatim-confirmed): malaria data on request from the corresponding author -> not usable as open CS2 data, but good as a step-evidence paper. Also candidate: Colón-González et al. 2021 PLOS Med (Viet Nam, provinces) — Sergi reads Methods. |
| 2026-11-19 | Related systems, deeper check (official sites, GitHub, PMC; read 2026-11-19). **Closest to this thesis: DART-Pipeline** - Dasgupta A, Perez-Fernandez I, Huynh T, Mills C, Nicholls RC, et al. (13 authors, last Kraemer MUG). *Scalable, open-access and multidisciplinary data integration pipeline for climate-sensitive diseases.* Wellcome Open Res 10:467 (v1 2025-08-29, v3 2026), doi 10.12688/wellcomeopenres.24774.3, CC BY; code github.com/kraemer-lab/DART-Pipeline (MIT). Does: country + period + resolution -> downloads ERA5 (+ ECMWF forecasts), WorldPop, Meta RWI, GADM; zonal statistics with exactextract, population-weighted mean (instantaneous) / area-weighted sum (accumulative); daily/weekly/monthly; output netCDF (time, region). Does NOT: join case data (cases aggregated by the authors), lags, gap/missing-data handling (stated limitation: "does not accommodate tools for correcting for possible delays in reporting or missing data"), not all steps automatable; CLI, Python 3.11 + CDO, ERA5 API access needed; tested macOS/Linux. Intro: researchers "potentially apply complex and time-consuming preprocessing steps manually" (motivation quote, no time figure). DART system: OUCRU, Jan 2022-2025, weekly HCMC forecasts up to 12 weeks (news 2026-06-09), platform under test; code github.com/DART-Vietnam (MIT/GPL-3.0), data mostly restricted. DHIS2: Climate App (DHIS2 instance + Google Earth Engine; ERA5-Land, CHIRPS, daily/monthly; aggregation method not described) and Chap (chap-core, AGPL-3.0; combines national DHIS2 health data with climate data for forecasting; usable without DHIS2 in principle; no published paper yet, only planned manuscripts). Also found, not yet checked: IDExtremes (Wellcome). Slide 4 of the 2026-11-19 deck updated. |
| 2026-11-19 | Task J (Gemini, checked by Claude): J1 `case_lag_periods` (1-6) -> `cases_lag<k>` with case-data buffer before start_date (evidence P1 pp. 9-10; Colón-González 2021 p. 9); J2 `climate_moving_average` (2-6) -> `<var>_ma<w>` = mean of lag 0..w-1, NaN if any value missing (Colón-González 2021 p. 9); both off by default, API only (not in the form yet). J3 `backend/scripts/build_dengue_national.py`: the bundled `dengue_monthly_by_iso3.csv` is reproduced 100 % (2,308/2,308 rows, 39 countries) from OpenDengue V1.3 **National extract, T_res == Month rows only**; weekly rows were never converted -> A13 resolved, and this explains why Thailand's national series starts 2009 (earlier Thai data exist only at Admin1). Claude fix: frontend treated `temperature_max_lag3` as a moving average (substring `_ma`); now only a trailing `_ma<digits>` counts. Tests: backend 228, frontend 91 passed. Report `docs_ka/motivacia/J_report.md`. |
| 2026-11-19 | UI: data-coverage warning card text was light-on-light in dark mode (card background is always light amber/red); text now uses fixed dark colours on those backgrounds. |
| 2026-11-19 | Task I (Gemini, reviewed by Claude): generic multi-country `build_dengue_admin1.py` (CLI: ISO3 list) + Admin1 monthly datasets LKA (9 provinces, 1996-2004, 960 rows), SLV (14, 2000-2009, 1,587 rows), LAO (see correction); THA byte-identical. Claude verified all cells against raw OpenDengue V1.3 and all P-codes against HDX XLSX. Correction: LAO `VIENTIANE CAPITAL` (7,177 cases) and `VIENTIANE CAPITAL [PREFECTURE]` (29,223) cover the same 156 months with the same FAO_GAUL 1768 / RNE LA-VI; the capital was historically called Vientiane Prefecture, so the name match to LA01 is not evidence -> BOTH excluded (LAO 16 provinces, 2,419 rows, 63,534 cases); unresolved names now override automatic matches. Removed Gemini's unsourced claim about Xaisomboun (dissolved 2006 / re-established 2013). Weekly countries (MEX: 19.6 % of rows span two months; BOL: 20.1 %) analysed but not built. Tests 206 passed. Report `docs_ka/motivacia/I_report.md`. |
| 2026-11-19 | Task H (FR-28 part 1, Gemini 4 Argon, reviewed by Claude): `backend/scripts/build_dengue_admin1.py` builds `backend/app/data/dengue_monthly_admin1_THA.csv` (27,024 rows, Thailand Admin1 monthly 1993-2022) from OpenDengue V1.3 Spatial extract + HDX COD-AB `tha_admin1`; name map `admin1_name_map_THA.csv` (78 OpenDengue names -> 77 HDX P-codes; 70 automatic, 8 romanisation variants; PRACHIN BURI 1993-2002 / PHACHINBURI 2003-2022 = same TH25). case_definition: 1993-2002 "Total", 2003-2022 "Suspected and confirmed" -> series not homogeneous before 2003. Amnat Charoen, Mukdahan, Nong Bua Lam Phu, Sa Kaeo only from 2003 (gaps not filled). Loader `load_dengue_admin1(iso3, start, end, merge_changed_units=True)` merges Bueng Kan TH38 into Nong Khai TH43 (P1 p. 5: "cases from Buengkarn province incorporated into Nong Khai province ... for consistency"); merged 2003-2022 = 76 provinces x 240 months = 18,240 province-months, which equals P1 p. 4 ("Across the 18,240 province-months of the 2003-2022 study period") - independent confirmation that the reconstruction matches P1's spatial units. Claude review: P-codes checked against HDX xlsx (0 mismatches, TH38 Bueng Kan, TH43 Nong Khai); built file compared cell by cell with raw OpenDengue (all 27,024 cells equal, totals 1,410,795); added iso3 validation (alpha-3 only before building a file path) + test; backend tests 198 passed. Report: `docs_ka/motivacia/H_report.md`. Next: regional climate (option A) and population, then API/UI. |
| 2026-11-19 | **Thesis language = GERMAN** (Sergi's decision, corrected the same day; an earlier note said English - that was wrong). Allowed: BPO Informatik VF 2026 and 2020, § 6 (5): "Die Bachelorarbeit wird in deutscher oder englischer Sprache angefertigt." The German draft stays the main version (EN/KA are working translations). BPO 2026 § 6: 120 CP + listed modules, 16 weeks, one extension max. 5 weeks, single or group (max. 2). No length/citation/template rule in BPO or FB3 pages; an FB3 working group (Digital Public) recommends about 40 pages main text (not binding for us). Code: only the PDF is forwarded to examiners -> ask Thomas about a GitHub/Zenodo link. Sergi plans to register within ~2 weeks (deadline ~end of March 2027). Forms saved in `docs/thesis/formulare/`; checklist `docs/thesis/registracia_da_formati.md`; slides for Thomas `supervisor_meetings/2026-11-19_presentation.pptx`. |
| 2026-11-19 | Thesis regulations (FB3 Informatik, read 2026-11-19). szi.uni-bremen.de pages say "Diese Seite wird seit Oktober 2026 nicht mehr aktualisiert"; current info: uni-bremen.de/fb3/studium/studienberatung-studienzentrum/studienzentrum-informatik/studienabschlussphase. Examiners (verbatim): "Eine/einer der Gutachtenden muss aus Kategorie a oder b stammen." Examiner list: Peter Haddawy = Kategorie a (professor) -> can be first examiner; Thomas Barkowsky = Kategorie c -> second examiner. From page summary (NOT verbatim, verify): registration before start with "Antrag auf Zulassung zur Abschlussarbeit" at FB3-Prüfungsamt; "Benennung der Zweitgutachterin/des Zweitgutachters" at least two weeks before submission; Bachelor processing time min. 1 month, max. 16 weeks, one extension up to 5 weeks; submission as PDF on a USB stick at the Prüfungsamt (not by e-mail), signed declarations scanned into the PDF, file name Nummer_Vorname_Nachname.pdf; reviews 3 weeks, colloquium within 6 weeks after submission. No citation-style or length rules found -> citation style = own choice / supervisor. **Verified verbatim 2026-11-26** (studienabschlussphase page): admission needs "mindestens 120 Kreditpunkten aus dem Bachelor Informatik" + passed modules (BPO 2026: Mathematik, Theoretische Informatik 1, Programmiergrundlagen, Algorithmen und Datenstrukturen, Software- und Datenbank-Grundlagen, Softwareprojekt; BPO 2020: Mathematik 1, Theoretische Informatik 1, Praktische Informatik 1+2, Datenbankgrundlagen und Modellierung, Softwareprojekt); "Die Bearbeitungszeit beginnt mit der Zulassung zur Bachelorarbeit und beträgt mindestens einen Monat und höchstens 16 Wochen" (+ one extension max. 5 weeks on justified application); form "beim FB3-Prüfungsamt eingereicht" "mit den Unterschriften der beiden Prüfer:innen"; Prüfungsamt states the latest submission date in writing at admission; submission as PDF on USB stick (Nummer_Vorname_Nachname.pdf, signed declarations scanned in; envelope by post or MZH 1st level mailboxes 153/154). Form used: FB3 `Antrag_Zulassung_FB03.pdf` (student part filled 2026-11-26, title A, Erstversuch, Bachelor, Informatik, German, no group work). |
| 2026-11-26 | Open format questions researched in official texts (read 2026-11-26, verbatim): studienabschlussphase page, FB3 Prüfungsamt page, AT-BPO Lesefassung 10.04.2026 (§§ 10, 11), BPO Informatik VF 2020 and 2026 (§ 6). **No rule on length (pages), citation style or template** in any of them -> agree with supervisors / own choice, document it. **Code:** "Es wird lediglich die PDF-Datei an die Prüfer:innen weitergeleitet (keine weiteren Dateien wie zum Beispiel Codes usw.)" -> a repository link (GitHub/Zenodo) in the PDF is the only way examiners see the code; nothing forbids it. AT-BPO § 10 (10): format of submission "bestimmt das Prüfungsamt" (PDF on USB stick); § 10 (11): declaration of independent work + further declarations per Prüfungsamt (publication, plagiarism software); § 10 (12): two reports, within 3 weeks; § 10 (6): topic issued by the Prüfungsausschuss, start date recorded; § 11: colloquium 20-40 min, at the latest 6 weeks after submission, only if thesis >= ausreichend. BPO 2020 § 6: thesis 67 % + colloquium 33 % of the module grade; § 7: thesis module weighted 24 CP (double) in the overall grade. BPO 2026 applies only to students starting WS 2026/27 (switch deadline 15.11.2026), so Sergi is under BPO 2020. Structure (related work after requirements) = author's decision, no rule. |
| 2026-11-19 | AI rules (D8) found: official Uni Bremen form "Eigenständigkeits- und Einverständniserklärung" (bilingual, "Stand: 04/26", user's copy `Downloads/Eigenstaendigkeitserklaerungen_BA_MA_deu_engl.pdf`): declaration A explicitly covers "KI-basierte Anwendungen oder Werkzeuge"; checkbox: "Ich habe KI-basierte Anwendungen und/oder Werkzeuge genutzt und diese im Anhang 'Nutzung KI basierte Anwendungen' dokumentiert." Pages A–C must be included unchanged and signed (scan suffices); B archive consent, C plagiarism-software consent (voluntary). An older 2-page version (`Einverstaendniserklaerung_QM.pdf`, three printed copies) also exists — confirm with Prüfungsamt which one applies. Thesis needs an appendix "Nutzung KI-basierter Anwendungen" (Claude, Gemini: what for). |
| 2026-11-19 | **Meeting with Thomas** (`supervisor_meetings/2026-11-19_shedegebi.md`): M1 title = A ("LLM-Supported Integration of Heterogeneous Climate and Health Data for Data-Driven Modelling"; DE version on slide 8). M2 regional data: not all 30 countries, 3 are enough (4 built: THA, LAO, LKA, SLV) → FR-28 part 1 closed. M3 evaluation: reproduce the datasets of other published modelling studies with the system (= §3.2). M4 Thomas asked whether the system must search data every time or can store it to save tokens: current `services/cache.py` is in-memory, 15-min TTL, exact-request key, lost on restart; literature extraction + chat not cached → new task: persistent cache (Render free disk is ephemeral: storage choice open). M5 Sergi fills and sends the registration form. M6 regional climate: option C first, then B — approved ("yes, do it like that"). M7 gaps: Sergi's note "gaps / by region we do not have data" — meaning to be clarified (gaps come from missing regional data, or FR-26 gap detection not yet per province). Q4 (Related Work position): no answer recorded. Open by email: examiners, length/citation/template, code link. |
| 2026-11-26 | Task K (FR-28 part 2, regional climate option C; Gemini, reviewed by Claude): `backend/scripts/build_admin1_points.py` (`shapely==2.2.0` in separate `backend/requirements-scripts.txt`, Docker image unchanged) computes `representative_point()` from HDX COD-AB GeoJSON (CC BY-IGO, read 2026-11-26) -> `admin1_points_<ISO3>.csv` + `.meta.json`: THA 77 (TH43 = point of union TH43+TH38), LAO 16, LKA 9, SLV 14; 0 P-code mismatches vs case files (LAO borders have LA01/LA10 extra, not in case data). `climate.py`: aggregation moved into public `aggregate_daily(daily, resolution)` (behaviour unchanged, test), new `load_climate_admin1(iso3, start, end)` (alpha-3 check, mtime lru_cache, A20). `build_climate_admin1.py`: same Open-Meteo request as national (4 daily fields, UTC), raw JSON disk cache `backend/.cache/open_meteo/<ISO3>/` (gitignored), stop on HTTP 429 + resume. Measured cost: X-RateLimit-Cost = 208.71 per province (20 years x 4 variables); free limits (open-meteo.com/en/terms, read 2026-11-26): 600/min, 5,000/h, 10,000/day -> THA 76 provinces = ~15,862 = at least 2 days; first run stopped after 3/76 (minute limit). Claude review: tests 235 passed (offline); all 116 points re-checked inside their polygons (TH43 inside union) with the cached HDX files; cached TH10 response gives 240 complete months via `aggregate_daily`. Note for thesis (limitation of option C): the TH43 union point lies inside the former Bueng Kan (TH38) polygon, i.e. one point per (merged) province, not an area average (that is option B). Open: pacing for the hourly limit (task K4, `docs_ka/motivacia/gemini_tasks_10.md`). Report: `docs_ka/motivacia/K_report.md`. |
| 2026-11-26 | Task K4 (Gemini, reviewed by Claude): `build_climate_admin1.py` v1.1.0 paces itself: after each live request it sleeps `cost * 3600 / hourly_budget` s (default 4,500/h -> ~167 s at 208.71/province, also below 600/min), no sleep on cache hits; per-run `--daily-budget` (default 9,500 = ~45 provinces) stops cleanly (exit 2, cache kept, no partial CSV); HTTP 429 stays as safety net; `--no-pace` for tests. Tests 238 passed (3 new offline tests with temp cache/data dirs). Real THA run 2026-11-26 19:07-~21:14: 45 live provinces (TH13-TH61), total cost 9,392.14, 0x HTTP 429, stopped cleanly at the daily budget; 48/76 cached (all 48 files checked: 7,305 days each), 28 left for the next day (~1.2 h). Minor, accepted: the start-of-run estimate is 'unknown' (cost not persisted between runs); cache JSON written non-atomically (a kill exactly during the write would leave a broken file -> delete it and re-run). Report: `docs_ka/motivacia/K4_report.md`. |
| 2026-11-27 | **THA regional climate complete** (`backend/app/data/climate_monthly_admin1_THA.csv` + `.meta.json`, Open-Meteo ERA5, 76 points, 2003-01..2022-12): 18,240 rows, 240 months per province, 0 NaN; joins 1:1 with `load_dengue_admin1('THA')` (18,240 both, 0 unmatched); TH38 merged into TH43 as in P1. Total cost over both days 15,862.29 calls (76 x 208.71), 0x HTTP 429. Checked by Claude 2026-12-01 (all 76 cache files 7,305 days). Two findings for a follow-up task: (1) the run crashed 4x on transient network errors (60 s ReadTimeout, DNS getaddrinfo) and had to be restarted by hand - should stop cleanly or retry with backoff like on 429; (2) `.meta.json` records only the LAST run's live_requests (11) and cost (2,295.86), not the cumulative 76 / 15,862 -> thesis must cite the cumulative figure from this KB row. |
| 2026-12-06 | Task K5 (Gemini, reviewed by Claude): `build_climate_admin1.py` v1.2.0 retries `Timeout`/`ConnectionError` 3x (30/60/120 s), then stops cleanly (exit 2, like HTTP 429, which is never retried); cache JSON written atomically (`*.tmp` -> `os.replace`); per-country `backend/.cache/open_meteo/<ISO3>/_ledger.json` -> `.meta.json` has `this_run` + `cumulative` (THA: 76 responses with unknown cost + note with the historical 15,862.29). Claude re-ran: offline tests 241 passed, 1 deselected; THA CSV unchanged in git (rebuilt from cache; the SHA in the K5 report is of the CRLF working copy). **FR-28 regional climate complete for all 4 countries** (Open-Meteo ERA5, option C, one point per province, period = the country's case file): LAO 16 provinces 1998-01..2010-12, 2,496 rows; LKA 9, 1996-01..2004-12, 972 rows; SLV 14, 2000-01..2009-08, 1,624 rows; each 0 NaN, equal months per province, every case P-code has climate; plausible ranges (e.g. Tmean LAO 9.0-30.8 °C). Cost (ledger): LAO 2,170.51, LKA 845.49, SLV 1,412.40; one run ~1 h, 0 retries, 0x 429. Note for task M: the bundled climate starts exactly at the first case month, so a lag buffer (FR-23, Lowe p. e211) is NOT included -> first lag months empty unless M fetches a small buffer request or documents it. Report: `docs_ka/motivacia/K5_report.md`. |
| 2026-12-06 | Task M (Gemini, reviewed by Claude): province level reachable in API + UI, minimal. `IntegrationRequest.spatial_level` ("country" default, unchanged behaviour / "admin1"); admin1 allowed only for dengue + THA/LAO/LKA/SLV + builtin cases + Open-Meteo ERA5 + monthly (else HTTP 400). `etl.py::_run_admin1_integration` joins bundled cases + climate on (admin1_pcode, month), no network; lags/MA computed per province on a gap-safe monthly timeline (`lags.py` reindex); population/incidence null (no province population = future work); correlations off in admin1 mode (pooling provinces mixes spatial and temporal variation); no lag buffer -> first months of each province have empty lag columns, stated in steps; provinces with fewer months listed in steps. Frontend: selector Country/Provinces (ka/en/de) only for dengue + the 4 countries; table/export with admin1_pcode/admin1_name first, export metadata spatial_level; chart hidden with a note. Claude review: end-to-end THA 2001-2004 with lags (TestClient, network patched to fail): 76 provinces, 3,552 rows, no TH38, lag1 = previous month of the same province in all rows (0 mismatches); 4 invalid requests -> 400. Claude fix: the bundled file holds all 4 variables, so lag columns appeared for unrequested variables -> climate filtered to the requested variables + test. Tests: backend 250 passed, 1 deselected; frontend 93 passed, analyze 23 pre-existing infos. Report: `docs_ka/motivacia/M_report.md`. |
| 2026-12-07 | Task M2 (Gemini, reviewed by Claude; Sergi's decision: users pick provinces in the form instead of filtering in Excel, in line with the no-programming goal): `GET /api/admin1-units?region=` (offline from `admin1_points_<ISO3>.csv`, merged units excluded: THA 76 without TH38, LAO 16, LKA 9, SLV 14); `IntegrationRequest.admin1_codes` (None = all provinces; validated: only with admin1, unknown codes -> 400, TH38 -> 400 citing Suttirat p. 5); filter applied before per-province lags, so values are identical to the all-provinces run (Claude check: TH10+TH50 2010 with lags = 24 rows, all equal to the full run); step 'Selected provinces: 2 of 76 (Bangkok, Chiang Mai)'. Form: Spatial level = Country / All provinces / Selected provinces (ka/en/de), searchable checkbox list, select all/clear, counter, Run disabled at 0. Tests: backend 253 passed, frontend 94, analyze 23 pre-existing infos. Report: `docs_ka/motivacia/M2_report.md`. |
| 2026-12-07 | Task L-THA (Sergi's decision: province population for Thailand only; Gemini wrote the first parser, which hung on a catastrophic-backtracking regex; Claude fixed it and did L2-L4). Source: registered population on 31 Dec (DOPA), taken from NSO Statistical Yearbook Thailand, table "Population from Registration Record by Region, Province and Sex" (Table 1.3/1.4/1.5 depending on edition); BORA portal and data.go.th unreachable from Germany (DNS / 403). `population_annual_admin1_THA.csv`: 76 units x 17 years (2003-2022 without 2004, 2010, 2016: editions SYB-2005/2011/2017 not online); province sum == national total exactly every year (checked in build script); TH38 added to TH43; 13 soft warnings >5% (2-year gaps; 2014->2015 border provinces Tak +14.6%, Mae Hong Son +10.3% - likely registration change, not fixed; mention in Kap. 8). Licence not stated on NSO pages (checked 2026-12-07). Monthly values: linear interpolation per province, anchor 31 Dec (country path unchanged, 1 Jul); incidence same formula as country path. LAO/LKA/SLV: population reason `not_provided_by_source`. Two M bugs fixed: Laos/El Salvador admin1 rejected by the national built-in check (400); empty admin1 window raised 500. Backend 253 -> 266 passed. Report: `docs_ka/motivacia/L_THA_report.md`. FR-28 for THA now cases + climate + population. Note vs Suttirat: they assign each annual value to all months of the year (step); we interpolate (FR-17). |
| 2026-11-02 | Supervisor meeting (Thomas, Peter, Lin; online; Sergi's notes). D1: one representative point per country is NOT sufficient: for countries where the disease is endemic, data must be retrieved per subnational region (needed for modelling); non-endemic countries may be excluded -> subnational data becomes a requirement (planned FR-28), no longer a limitation in "Abgrenzung". D2: Peter allows using Suttirat et al. 2026 as main example. D3: source for the skills-gap claim is needed (Sergi's note "YES" to "do I need one?"; interpretation to confirm). D4: adding 2–3 more papers would be better. D5: chat and map: mention them in the thesis (usability requirements, keep). D6: CS1 plan (same dataset by hand and with the system) approved. D7: position of Related Work still open, Sergi to research. D8: AI tool rules: check Uni Bremen Prüfungsamt page. Not answered/recorded: gap-filling decision, research question, Zenodo data. Next meeting 2026-11-18 (Thomas in person). TODO: `supervisor_meetings/2026-11-02_shedegebi_da_TODO.md`. |
| 2026-11-01 | Task C (FR-24): Tmin/Tmax aggregated as MEAN of daily minima/maxima — justified by P4 Lowe 2021 p. e211 ("monthly mean daily minimum temperature"); P1 Suttirat used already-monthly TerraClimate Tmin/Tmax, so do NOT write "following Suttirat's aggregation". Gemini's C_report claimed a 6-month Thailand correlation "matches Suttirat" — rejected (n = 6, p > 0.05, seasonal confounding); the example only shows that columns are produced correctly. Report: `docs_ka/motivacia/C_report.md`. |

## 11. Related files

- `docs_ka/motivacia/gemini_prompts.md` — round-1 Gemini prompts
- `docs_ka/motivacia/gemini_tasks_02.md` — round-2 Gemini tasks (A literature, B lags, C Tmin/Tmax, D population interpolation = A17)
- `docs_ka/motivacia/gemini_tasks_03.md` — round-3 Gemini tasks (E gap detection + alternative sources, F source comparison; A20 auto-filling deliberately NOT implemented)
- `docs/thesis/CHANGE_DOCUMENTATION_GUIDE.md` — which documents must be updated for each code change (Definition of Done), proposed FR-23…FR-27
- `docs_ka/motivacia/A16_gegma.md` — Sergi's own plan: provenance (region, sources, version, licence, dates) in CSV/JSON export
- `docs_ka/motivacia/kitxvis_furceli.md` — reading-sheet template
- `docs_ka/motivacia/papers/` — PDFs and Georgian translation of P1
- `docs/requirements/anforderungskatalog.tex` — requirements catalogue (DE/EN)
- `docs/thesis/RECOMMENDATIONS.md` — prioritised to-do list (code + thesis)
- `docs/thesis/evaluation_protocol_CS1.md` — CS1 test protocol
| 2026-12-09 | DHIS2 Climate Tools + Chap re-checked (Gemini review). climate-tools.dhis2.org/guides/aggregation/population-weighting: population-weighted mean documented ("Weighted Average = sum(Variable x Population) / sum Population"); org-unit-aggregation guide uses unweighted mean (how=mean); area weighting NOT found. Climate Tools = "open-source, collaborative Python toolkit" (Jupyter). chap.dhis2.org/chap-modeling-platform/webapi/dataset-files/: field chap.provenance (origin, licence, retrieval time) "is checked but not stored yet". Climate App aggregation method not stated (docs page 404). |
| 2026-12-09 | Bug fixes after a manual Admin1 run (findings from a Gemini review, each verified in code): (1) Admin1 climate gaps after the bundled file end (2022-12) now reason outside_source_coverage with available_range (was unknown); (2) /api/options gives admin1_coverage, the form shows the province range in province mode (was the national 2009-2025 range); (3) province mode hides the climate/population dropdowns, shows the fixed bundled sources and always sends open-meteo-era5; (4) coverage card offers no NASA POWER switch for Admin1; (5) KPI card with several provinces: population = sum of latest province values, rainfall = mean per province-period (was mean population / summed rainfall); (6) licences: Open-Meteo CC BY 4.0 link + Copernicus licence v1.2 attribution "Contains modified Copernicus Climate Change Service information <year>" and EC/ECMWF disclaimer (clauses 5.1.2/5.1.3, checked 2026-12-09), CC BY / CC BY-IGO links, OpenDengue V1.3 release date; (7) Admin1 sources show retrieval dates of bundled climate (2026-12-06) and population (2026-12-07) files. Open for Kap. 8: population held constant after last source year counts as complete; CSV alone carries no attribution. |
