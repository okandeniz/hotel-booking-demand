# Hotel Booking Demand — Machine Learning & Revenue Intelligence

An end-to-end data project with booking data from two hotels in Portugal (a city hotel in Lisbon and a resort hotel in the Algarve), 2015–2017.

The project has four goals:

1. **Data analysis:** Where, when and in which channels do cancellations happen?
2. **Business intelligence:** Define the KPIs that hotel managers need every day and build a Power BI dashboard.
3. **Data science:** Study cancellation risk, historical ADR prediction, weekly booking demand and booking profile segmentation with leakage-aware evaluation and multiple preprocessing pipelines.
4. **Model deployment:** Package accepted models for batch predictions, SQL Server, Power BI, FastAPI and Streamlit.

> **Project status:** Phases 0–6 are implemented at the demonstrated analytical level, including SQL Server, Excel, an eight-page Power BI report and statistical hypothesis testing. Four machine learning studies and deployment are planned, not completed.

**Technical implementation progress:** 7 of 11 phases (63.64%). The Phase 6 statistical analyses and existing strict regression suite are complete. Four ML studies are planned and none has been trained. This percentage counts implemented phases, not work effort.

---

## Project flow

```
Raw CSV -> Python cleaning -> SQL Server -> Power BI / Excel
                 |              |
                 |              +-> Business analysis and statistical tests
                 |
                 +-> ML 01: Cancellation classification
                 +-> ML 02: ADR regression
                 +-> ML 03: Weekly booking demand forecasting
                 +-> ML 04: Booking profile clustering
                              |
                        Model evaluation and acceptance
                              |
                      Batch SQL outputs / Power BI
                      FastAPI / Streamlit demo
```

The planned workflow uses separate booking-level scores and hotel-week forecasts. Models will be served only if their evaluation supports the intended use. The expected booking value is a simplified proxy, not actual revenue.

---

## Business questions

- What is the overall cancellation rate? How does it change by hotel type and over time?
- Which market segments, distribution channels and countries cancel more?
- How do the daily rate (ADR) and demand change during the year? What is the potential booked room value associated with cancellations?
- Which booking features are associated with a higher risk of cancellation? Are these differences statistically significant?
- Can the hotel find high-risk bookings early and take action?
- Can we estimate historical ADR from available booking information?
- Can we forecast weekly recorded bookings by arrival week and hotel?
- Which stable booking profiles can we identify for business analysis?

---

## Phases

| # | Phase | Area | Tools | Status |
|---|---|---|---|---|
| 0 | Project setup | — | conda, VS Code, Git | Complete (technical) |
| 1 | Data understanding | Data analysis | pandas, NumPy, matplotlib, seaborn, SciPy, statsmodels | Complete (technical) |
| 2 | Data cleaning and new features | Data analysis | pandas, pytest | Complete |
| 3 | Business analysis with SQL | Data analysis | SQL Server (T-SQL), Excel | Complete (implementation) |
| 4 | KPI design and Power BI data model | Business intelligence | Power BI (Power Query, DAX) | Complete (implementation) |
| 5 | Power BI dashboard | Business intelligence | Power BI | Complete (implementation) |
| 6 | Hypothesis testing | Data science | SciPy, statsmodels | Complete (analytical implementation) |
| 7 | Multi-model ML development | Data science | scikit-learn, statsmodels, Optuna | Planned |
| 8 | Model packaging and batch predictions | Data science | joblib, SQL Server, Power BI, pytest | Planned |
| 9 | Model API and demo app | Data science | FastAPI, pytest, Streamlit, optional Docker | Planned |
| 10 | Findings and publishing | All | Markdown, GitHub | Planned |

## Phase 1 — Completed work

- Classified all 32 variables and documented their types and business meanings.
- Analyzed descriptive statistics, distributions and outliers using IQR, Z-score and modified Z-score.
- Examined missing values, missingness patterns and statistical associations using chi-square tests, Fisher's exact test, Cramér's V and multiple-testing corrections.
- Investigated exact duplicates, candidate keys and the impact of simulated duplicate removal.
- Evaluated 21 business logic rules, schema consistency and potential data leakage.
- Compared cancellation rates across business groups, lead time ranges and hotel types.
- Documented 17 proposed cleaning decisions for Phase 2.

## Phase 2 — Completed implementation

- Implemented all 17 cleaning decisions in reusable Python functions. No source records were removed.
- Preserved missing company, agent and children values; used `Unknown` for missing country. Kept raw ADR and used a separate analytical ADR for invalid negative values.
- Built 12 engineered features, including dates, guest/stay counts, ordered lead-time groups and booking value proxies.
- Added a technical `source_row_id` and a separate row-level audit with 17 flags. The ID is not an original booking identifier.
- Built a preparation pipeline, schema contract, CSV export and typed CSV loading functions.
- Passed 181 automated tests (including 55 real-data tests), with zero warnings in the final strict run.
- Exported and validated the local 119,390 × 55 CSV through temporary and persistent round-trip tests.

## Phase 3 — SQL Server and Excel implementation

- Created a validated text staging table and a typed 55-column analytical table with a technical primary key, preserving all source records.
- Reconciled all 119,390 rows and 6,566,450 cells against the prepared CSV using [Python/ODBC reconciliation](scripts/reconcile_sql.py); no mismatches were observed.
- Implemented 16 [T-SQL scripts](sql/) for import, data quality, business analysis, window functions and BI views.
- Created booking-detail, hotel-month and hotel-week views. Reconciled booking counts, cancellation counts and value proxies across all three grains.
- Built a local Excel workbook using Power Query, PivotTables, COUNTIFS, SUMIFS, XLOOKUP and a KPI dashboard. Global control totals and selected hotel-month booking counts matched SQL.
- Re-ran the existing 181 automated tests (10.73 seconds, zero warnings) and checked dependencies.

## Phase 4 — Power BI data model and DAX

- Imported the validated SQL booking-detail view into Power BI. The star schema has 119,390 fact rows, seven categorical dimensions and a 1,826-day calendar; eight active and one inactive single-direction relationships.
- Implemented 39 measures for booking performance, behavior, revenue proxies, data quality, advanced analytics, date intelligence and scenario analysis.
- Validated segment filter context, context transition, alternative date roles, weighted ADR, monthly time comparisons and a disconnected cancellation-reduction parameter.
- Reconciled global, hotel and multi-dimensional results against SQL. The existing Python regression suite passed (181 tests, 8.27 seconds, strict warning mode).
- The data-bearing PBIX is local and excluded from Git. Phase 5 builds on this validated model.

## Phase 5 — Power BI dashboard and business intelligence

The report includes five main pages, two drill-through detail pages and one custom report page tooltip. The validated model was reused, with 54 DAX measures in total (39 from Phase 4 and 15 added for report analytics and presentation).

![Executive overview of the hotel booking report](powerbi/screenshots/01_overview.png)

### Dashboard pages

| Page | Business purpose | Preview |
|---|---|---|
| Overview | Booking volume, cancellation rate, ADR, value and lead-time risk | [Screenshot](powerbi/screenshots/01_overview.png) |
| Seasonality | Monthly trends, rolling average, ADR, seasonal demand and time comparisons | [Screenshot](powerbi/screenshots/02_seasonality.png) |
| Channels and Markets | Volume, segment risk, distribution channels and canceled value | [Screenshot](powerbi/screenshots/03_channels_and_markets.png) |
| Countries | Top countries, risk and volume, and country KPI matrix | [Screenshot](powerbi/screenshots/04_countries.png) |
| Scenario Analysis | Relative cancellation reduction and potential value proxy | [Screenshot](powerbi/screenshots/05_scenario_analysis.png) |
| Country Details | Drill-through analysis of Portugal (PRT) | [Screenshot](powerbi/screenshots/06_country_details.png) |
| Market Segment Details | Drill-through analysis of the Groups segment | [Screenshot](powerbi/screenshots/07_market_segment_details.png) |
| KPI Tooltip | Context-sensitive risk and benchmark details for Groups | [Screenshot](powerbi/screenshots/08_kpi_tooltip.png) |

### Interactive features

- Consistent [JSON report theme](powerbi/hotel_theme.json), KPI cards, dynamic titles and conditional formatting.
- Synchronized Hotel and Arrival Year slicers on five main pages, with local segment, country and scenario selections.
- Page navigator, reset bookmarks, back buttons, contextual drill-through and a custom tooltip.
- Context-aware segment and country benchmarks. Low-volume groups are marked neutral; the country scatter uses a minimum of 100 bookings and a logarithmic booking-volume axis.
- Monthly MoM, YoY, YTD and rolling-average measures use observed data coverage and blank guards.

### Scenario example

![What-if cancellation reduction scenario at 10 percent](powerbi/screenshots/05_scenario_analysis.png)

A 10% relative reduction in cancellations changes the overall scenario rate from 37.04% to 33.34%, with 4,422.4 illustrative avoided cancellations and about 1.67 M in recovered value proxy. The scenario assumes unchanged booking volume and proportional reduction in canceled value. This is a sensitivity analysis, not a forecast, actual revenue or proven savings.

### Short portfolio walkthrough

Start with the Executive Overview to see the 119,390 booking records and the 37.04% cancellation rate. Move to Seasonality to compare demand and ADR over time. In Channels and Markets, compare the booking volume of Online TA with the higher relative cancellation risk of Groups. Explore Portugal through the country drill-through and use the tooltip to inspect benchmark context. Finally, adjust the What-if slider to compare the current and scenario cancellation rates. The report supports exploratory business decisions while making its data and financial limitations clear.

The screenshots show the local Power BI report, not a live hosted report. The data-bearing PBIX remains private and is not distributed with this repository.

## Phase 6 — Statistical hypothesis testing and experiment design

- Used the frozen prepared dataset in [Notebook 02](notebooks/02_hypothesis_testing.ipynb) without changing records or source files.
- Evaluated six exploratory primary hypotheses with Pearson chi-square and Welch's t-test, two complementary Mann–Whitney U tests, effect sizes, and unadjusted confidence intervals. Compared Holm and Benjamini–Hochberg multiple-test corrections.
- Investigated common market-segment composition with direct standardization, duplicate-pattern and extreme ADR sensitivity, sparse expected counts and descriptive temporal dependence.
- Designed a hypothetical booking-confirmation A/B experiment and calculated sample sizes for multiple cancellation-reduction targets and power levels. A synthetic practice example distinguishes statistical significance from business significance; no actual intervention was conducted.
- Ran the existing 181 automated tests in strict warning mode (10.69 seconds); raw and processed data hashes matched their reference values. No data changes or new model training.

The hypotheses are exploratory and rely on statistical assumptions that cannot all be verified, especially observation independence. Statistical association is not causation or model feature importance.

### Planned ML studies — Phase 7

| Study | Method | Notebook | Status |
|---|---|---|---|
| Cancellation risk | Classification | `03_cancellation_model.ipynb` | Planned |
| Historical ADR | Regression | `04_adr_regression.ipynb` | Planned |
| Weekly arrival-cohort booking demand | Time series | `05_demand_forecasting.ipynb` | Planned |
| Booking profile segmentation | Clustering | `06_booking_segmentation.ipynb` | Planned |

We will compare suitable preprocessing pipelines (unscaled, standard, robust, min-max, power and mixed transformations, with optional feature selection/PCA). Learned preprocessing and tuning use development folds only. Regression target transformations will be evaluated on the original ADR scale. Forecasts use chronological walk-forward validation and information available at each forecast origin. Clustering uses stability and interpretability checks rather than classification accuracy. We will compare models to simple baselines, report negative results and keep the final supervised test sets separate from selection.

ADR timing and historical booking visibility require a readiness review. Forecasts describe recorded bookings by arrival period, not total market demand or occupancy. There is no unique customer ID, so segments describe booking profiles. The planned expected booked-room value proxy uses a calibrated cancellation probability, eligible ADR and booked nights; it is not actual revenue or a promise of savings.

### Next steps — Phase 7

Define the research protocol, business decisions, task-specific prediction times, feature eligibility, label availability, chronological development folds, protected test sets and baseline/acceptance criteria before training. Compare preprocessing pipelines and eligible models only on development data. Review duplicate patterns, seasonal/temporal dependence, and ADR timing identified in Phase 6. No ML outputs are available yet.

---

## Folder structure

The following tree shows the planned project layout, including local-only files. Some folders and outputs will be created in later phases.

```
hotel booking demand/
├── data/
│   ├── hotel_bookings.csv          # raw data from Kaggle — we never change it
│   └── processed/
│       └── hotel_bookings_clean.csv # generated locally; not tracked
├── notebooks/
│   ├── 01_data_understanding_and_cleaning.ipynb
│   └── 02_hypothesis_testing.ipynb
├── sql/                            # 16 T-SQL scripts
├── scripts/
│   └── reconcile_sql.py             # CSV-to-SQL parity check
├── excel/                          # local-only Excel analysis workbook
├── powerbi/
│   ├── hotel_dashboard.pbix        # local only; not tracked
│   ├── hotel_theme.json            # reusable report theme
│   └── screenshots/                # eight report previews
├── docs/                           # local data dictionary, KPI dictionary, model card
├── models/                         # saved model files
├── src/                            # reusable Python code
│   ├── data_cleaning.py
│   ├── feature_engineering.py
│   ├── pipeline.py
│   ├── schema.py
│   ├── cleaning_audit.py
│   └── data_export.py
├── app/                            # FastAPI service and Streamlit app
├── tests/                          # pytest tests
├── reports/
│   └── figures/                    # saved charts and screenshots
├── notes/                          # local learning notes (in Turkish)
├── plan.md                         # local project plan
├── progress.md                     # local progress log
├── requirements.txt
└── README.md
```

**Golden rule:** We never touch the raw data (`data/hotel_bookings.csv`). All cleaning happens in code, and the result goes to `data/processed/`.
This supports reproducible analysis. Raw and processed datasets, the data-bearing Excel workbook and PBIX, local planning files and learning notes are not published to GitHub. Only the root README is published among Markdown files.

---

## Setup

This project uses its own conda environment, so its package versions do not affect other projects.

1. Open **Anaconda Prompt** and go to the project folder:
   ```
   cd "path\to\hotel booking demand"
   ```
2. Create the environment with Python 3.12 and activate it:
   ```
   conda create -n hotel-booking python=3.12 -y
   conda activate hotel-booking
   ```
3. Install the packages:
   ```
   python -m pip install -r requirements.txt
   ```
4. In VS Code, open the folder with **File → Open Folder** and install the **Python** and **Jupyter** extensions from Microsoft.
5. Download the dataset from the Kaggle link below and place `hotel_bookings.csv` in the local `data/` folder. The dataset is not included in this repository.
6. From the project root, generate the processed CSV once and run the automated validation suite:
   ```powershell
   python -m src.data_export
   python -m pytest -q -W error
   ```
   The full suite requires both the original and processed CSV files. The export command refuses to overwrite an existing file. If a new export is needed, review and archive the previous file first. Tests do not overwrite the persistent dataset. The original CSV must match the reference SHA-256 below for the fixed-data regression tests.
7. Open [Notebook 01](notebooks/01_data_understanding_and_cleaning.ipynb) in VS Code, click **Select Kernel → Python Environments** (top right) and choose `hotel-booking`.

### SQL Server setup (local Windows environment)

Use SQL Server 2022 Developer Edition, SSMS and an installed ODBC Driver 17 for SQL Server (the driver is separate from `pyodbc`). The demonstrated connection uses `localhost`, database `HotelBookingDemand`, and Windows authentication. For a **new, empty project database only**, run `sql/01_create_database.sql` and `sql/02_create_staging_table.sql` in order. Do not recreate or reload existing populated tables. The SQL Server service must have read access to the CSV path. The import script uses a SQLCMD variable for a portable local path:

```powershell
$csvPath = (Resolve-Path "data/processed/hotel_bookings_clean.csv").Path
sqlcmd -S localhost -E -d HotelBookingDemand -b -i "sql/03_import_staging_data.sql" -v "CleanCsvPath=$csvPath"
```

The initial load and parity were verified; the parameterized path was edited afterward and has not been re-executed. Run validation `04`, create/load the typed table with `05`–`06`, and validate with `07`. From the project root run `python scripts/reconcile_sql.py`. Scripts `08`–`15` contain business analyses; `16` creates and reconciles the BI views. The local Excel workbook connects to these views and is not distributed with the repository. Avoid exposing SQL credentials, datasets or local workbooks.

Not using conda? Create a virtual environment with `python -m venv .venv`, activate it, and run `pip install -r requirements.txt`.

---

## Results

### Phase 1 — Dataset overview

| Metric | Result |
|---|---:|
| Booking records | 119,390 |
| Original variables | 32 |
| Hotels | 2 |
| Arrival date range | 2015-07-01 to 2017-08-31 |
| Non-canceled records | 75,166 (62.96%) |
| Canceled records | 44,224 (37.04%) |
| Mean lead time | 104.01 days |
| Mean ADR | 101.83 |
| Proposed cleaning decisions | 17 |

Phase 1 results in the following subsections are based on the original dataset, before cleaning. ADR means average daily rate. Its currency is not confirmed in this analysis.

### Cancellation patterns

| Group | Records | Cancellation rate |
|---|---:|---:|
| Overall | 119,390 | 37.04% |
| City Hotel | 79,330 | 41.73% |
| Resort Hotel | 40,060 | 27.76% |
| Groups (market segment) | 19,811 | 61.06% |
| Online TA (market segment) | 56,477 | 36.72% |
| Direct (market segment) | 12,606 | 15.34% |
| Non Refund (deposit type) | 14,587 | 99.36% |
| No Deposit (deposit type) | 104,641 | 28.38% |

Canceled bookings had an average lead time of 144.85 days, compared with 79.98 days for non-canceled bookings.

| Lead time | Records | Overall cancellation rate | City Hotel | Resort Hotel |
|---|---:|---:|---:|---:|
| 0–7 days | 19,746 | 9.63% | 12.20% | 6.52% |
| 8–30 days | 18,960 | 27.86% | 30.91% | 21.90% |
| 31–90 days | 29,553 | 37.70% | 39.91% | 32.45% |
| 91–180 days | 26,439 | 44.71% | 47.99% | 37.43% |
| 181+ days | 24,692 | 57.01% | 64.06% | 41.58% |

Cancellation rates increase across lead time groups in both hotel types. These are descriptive associations, not evidence of causality. The unusually high cancellation rate in the Non Refund category also requires a review of business rules and feature availability.

### Data quality findings and proposed actions

| Issue | Affected records | Proposed action |
|---|---:|---|
| Missing company | 112,593 (94.31%) | Special missing category; review business meaning |
| Missing agent | 16,340 (13.69%) | Special missing category |
| Missing country | 488 | Evaluate an Unknown category |
| Missing children | 4 | Review before imputation or removal |
| Excess exact duplicate rows | 31,994 | Retain by default; compare a deduplicated scenario |
| Zero total guests | 180 | Evaluate row removal |
| Zero total nights | 715 | Retain and review |
| Zero ADR | 1,959 | Retain by default; review business context |
| Negative ADR / maximum ADR of 5,400 | 1 each | Investigate separately |
| ISO week number mismatch | 64,054 | Derive a standardized week number |

Counts may overlap. These are historical Phase 1 proposals. The final Phase 2 policies below supersede them.

There is no unique booking ID. Simulated exact duplicate removal reduces the dataset to 87,396 records and changes the cancellation rate from 37.04% to 27.49%. Identical rows may represent different bookings, so automatic deletion could change important business metrics and group distributions.

### Validation and reproducibility

- **187/187 recorded Phase 1 checks passed**, including exploratory, structural and technical checks.
- The final eight checks passed, including exact DataFrame equality with a fresh CSV read, schema validation and count reconciliation.
- SHA-256 hashes matched before and after the final rerun procedure, confirming that the raw CSV was unchanged during that interval.
- Phase 1 was committed and pushed as `dd3b835`; local and remote branches matched at closure.
- These checks are not pytest test results. The formal pytest suite was implemented separately in Phase 2. A separate clean-kernel Run All confirmation was not recorded, and the remaining optional visual reviews were skipped.

### Phase 2 — Prepared dataset and validation

| Metric | Result |
|---|---:|
| Raw / prepared records | 119,390 / 119,390 |
| Prepared columns | 55 (32 original + 23 new) |
| Removed records | 0 |
| Missing cells in prepared data | 128,944 |
| Canceled bookings | 44,224 (37.04%) |
| Booked value calculation coverage | 119,389 / 119,390 |
| Booked value proxy | 42,723,561.33 |
| Canceled value proxy | 16,727,237.12 |
| Stayed value proxy | 25,996,324.21 |
| Canceled value share | 39.15% |
| Processed CSV size | 28,532,830 bytes (27.21 MiB) |

The booked value proxy is analytical ADR × booked nights. The cancellation share is calculated from known values and is not the same as the booking cancellation rate. Currency is not confirmed. These are not actual revenue or financial losses. One negative ADR is kept in the original column and excluded from analytical value calculations; zero values are retained. Duplicate patterns, unusual records and original calendar values are preserved. Standard ISO calendar fields are added separately.

The separate audit has 119,390 rows and 17 flags plus the technical ID. It contains 244,672 flag occurrences; flags overlap and do not imply incorrect bookings.

| Automated test group | Passing |
|---|---:|
| Environment | 1 |
| Cleaning | 33 |
| Feature engineering | 85 |
| Pipeline integration | 7 |
| Real-data schema, regression, row audit and integrity | 35 |
| CSV export | 8 |
| Round-trip validation | 12 |
| **Total** | **181** |

Final recorded run: `python -m pytest -q -W error` — 181 passed in 6.96 seconds, with zero warnings (after whitespace corrections). File fingerprints matched the following local reference files:

- Raw CSV SHA-256: `7C2AE42A7353905EA136E5C2287F17C92C5435826598BFBB8491C6F0C7B1FC06`
- Processed CSV SHA-256: `61AA7AD4B10919491EEBCAD696896092911B7A8D9B84BD1063417E541C00509A`

CSV round-trip checks compare non-floating-point values exactly after schema normalization, floating-point values with absolute tolerance 1e-8, and missing-value positions exactly. Fingerprints refer to the recorded files and environment, not guaranteed byte-identical output across all platforms. The original data and generated CSV are not distributed here. Phase 2 notebook Restart Kernel & Run All/save was confirmed by the learner. Phase 1 separate clean-kernel evidence remains unverified.

### Phase 3 — SQL and Excel results

| Validation / metric | Observed result |
|---|---:|
| CSV–SQL compared rows / cells | 119,390 / 6,566,450 |
| Cell mismatches | 0 |
| Booking detail / monthly / weekly view rows | 119,390 / 52 / 228 |
| Partial hotel-week rows | 4 |
| Total bookings / cancellations in each view | 119,390 / 44,224 |
| Booked / canceled / stayed value proxy | 42,723,561.33 / 16,727,237.12 / 25,996,324.21 |
| Excel global control checks | 9 matching results |
| May 2017 City / Resort booking-count checks | 4,556 / 1,757 (both PASS) |
| Phase 3 regression suite | 181 passed in 10.73s, zero warnings |

Cancellation risk increased across lead-time bands from 9.63% to 57.01%. The 181+ day group had 5.92 times the observed risk of the 0–7 day group. Online TA, Groups and Offline TA/TO account for 94.49% of the City Hotel and 89.62% of the Resort Hotel canceled value proxy. Resort Hotel has a wider ADR distribution (IQR 75.00 vs 46.80), with higher summer ADR. An IQR boundary precision issue was corrected with decimal comparisons, without changing source data. The extreme ADR of 5,400 remains flagged. Near-100% cancellation in several Non Refund groups requires a point-in-time feature review. These are descriptive associations, not causal estimates.

The date range is July 2015–August 2017, with 26 observed months per hotel. The derived booking-date series is restricted by the arrival-date coverage and is not a complete historical booking-creation series. Weekly partial-period flags describe calendar coverage, not guaranteed collection completeness. Rates and mean ADR are calculated using their appropriate denominators rather than averaging precomputed group rates. Excel month-level values were displayed rounded to whole units; cents-level month reconciliation was not independently observed.

### Phase 4 — Power BI results

| Metric / validation | Observed result |
|---|---:|
| Fact rows / unique technical IDs | 119,390 / 119,390 |
| Relationship key checks | 9; zero unmatched keys |
| Implemented DAX measures | 39 |
| Booked nights / average booked nights | 409,257 / 3.43 |
| Average ADR / booked-night-weighted ADR | 101.83 / 104.40 |
| ADR coverage | 119,389 / 119,390 (99.99916%) |
| Comparable Jan–Aug 2016 / 2017 bookings | 36,796 / 40,687 (+10.57%) |
| Monthly time-intelligence reconciliation | 26 months |
| Scenario validation | 7 global and 6 hotel cases |
| Multi-dimensional KPI reconciliation | 13/13 matched SQL |
| Regression suite | 181 passed in 8.27s |

The Groups segment has a cancellation rate 1.65 times the overall benchmark. The benchmark adapts to other filters. Small segments require caution. A 10% relative cancellation-reduction scenario gives a 33.34% cancellation rate and a recovered value proxy of 1,672,723.71 under proportional value and fixed-volume assumptions. It is not a forecast, causal impact or realized revenue. Monthly comparisons exclude incomplete calendar coverage; the 2015 YTD is blank because the first six months are outside the dataset. Booking-date cohorts remain arrival-selected.

### Phase 5 — Dashboard and acceptance results

| Metric / validation | Observed result |
|---|---:|
| Report pages | 8 (5 main, 3 hidden helpers) |
| DAX measures (total) | 54 |
| Main-page KPI cards / analytical visuals | 21 / 18 |
| Final BI regression | 7/7 passed (manual acceptance) |
| Python regression suite | 181 passed in 19.16s |
| Portfolio screenshots | 8 |
| Groups cancellation rate / segment risk index | 61.06% / 1.65 |
| Online TA bookings / canceled value proxy | 56,477 / 10.23 M |
| Portugal bookings / cancellation rate | 48,590 / 56.64% |
| 10% relative reduction: scenario rate / avoided cancellations | 33.34% / 4,422.4 |

BI validation covered filter interactions, context transfer, benchmark behavior, reset and scenario limits, synchronized slicers and save/reopen. The Python tests are separate from manual Power BI acceptance. The existing Python suite passed; the recorded 19.16s run used the standard quiet mode. Cancellation risk and value patterns are descriptive. Country and segment comparisons do not establish causality, especially in small groups.

### Phase 6 — Statistical results

| Primary test | Method | Effect or observed difference |
|---|---|---|
| Hotel type × cancellation | Pearson chi-square | Cramér's V 0.1365 |
| Market segment × cancellation | Pearson chi-square | Cramér's V 0.2667 |
| Deposit type × cancellation | Pearson chi-square | Cramér's V 0.4815 |
| Lead time group × cancellation | Pearson chi-square | Cramér's V 0.3162 |
| Lead time by cancellation | Welch t-test | 64.86 days; Cohen's d 0.6349 |
| Analytical ADR by hotel | Welch t-test | 10.35; Cohen's d 0.2058 |

All six primary hypotheses were rejected after Holm and Benjamini–Hochberg correction under the statistical assumptions. The small Undefined market segment (2 records) was excluded from the primary market-segment test; the dataset itself was not changed. The expected frequency conditions were satisfied in all four primary categorical tests. Complementary Mann–Whitney U analyses supported the direction of the mean comparisons (rank-biserial 0.3785 for lead time and 0.2607 for ADR). Many p-values underflowed numerically; they are not mathematically zero.

| Additional finding | Result |
|---|---:|
| City vs Resort cancellation difference | 13.96 pp (unadjusted 95% CI: 13.41–14.52 pp) |
| Lead-time mean difference 95% CI | 63.58–66.15 days |
| ADR mean difference 95% CI | 9.68–11.02 |
| Common-segment crude / standardized hotel gap | 14.02 / 11.69 pp |
| Deduplicated pattern sensitivity — booking count | 87,396 (vs 119,390) |
| Deduplicated pattern sensitivity — cancellation rate | 27.49% (vs 37.04%) |
| Deduplicated pattern sensitivity — hotel gap | 6.56 pp (vs 13.96 pp) |
| ADR gap with ADR 5,400 excluded | 10.28 (vs 10.35) |
| Arrival months where City cancellation rate is higher | 24 of 26 |
| Lag-1 autocorrelation of monthly hotel risk gap | 0.5234 (descriptive) |
| Regression suite | 181 passed in 10.69s, strict mode |

The direct standardization uses 119,151 records in six comparable segments. Duplicate-looking records have no verified original unique booking ID; removing them for sensitivity materially changed the results, but all records remain in the primary dataset. Including the two Undefined segment rows changes the descriptive effect very little but violates a common expected-frequency condition. The monthly diagnostic suggests potential temporal dependence; there are only two hotels and 26 observed months. Hypothesis selection was based on earlier exploration. Neither confidence intervals nor significance establish independence, causality, or point-in-time predictor availability.

#### Hypothetical A/B experiment planning

For an illustrative historical baseline of 37.04% cancellation and equal random allocation, two-sided 5% significance and 80% power:

| Relative cancellation reduction | Target rate (%) | Required records per group | Total |
|---|---:|---:|---:|
| 5% | 35.19 | 10,557 | 21,114 |
| 10% | 33.34 | 2,608 | 5,216 |
| 15% | 31.49 | 1,144 | 2,288 |

At 90% power, the respective total sample sizes are 28,266, 6,982 and 3,062. These are planning estimates under the independent-observation assumption, not actual experiment results. A synthetic example (2,608 observations per group) produced a statistically significant reduction (p=0.0299), but the observed 7.81% relative reduction did not meet a hypothetical 10% business target. Actual pilot population baseline, randomization unit, clustering and outcome maturity must be reviewed before running an experiment.

### Modeling considerations

The majority-class accuracy baseline is 62.96%, with a class imbalance ratio of approximately 1.70:1. No model has been trained yet.

For cancellation prediction, the planned prediction time is booking creation. `reservation_status` directly reveals the target, and `reservation_status_date` contains outcome-related information. Both will be excluded from model inputs. Outcome-dependent value proxies and the checkout discrepancy flag will also be excluded; the technical ID is for tracking, not prediction. Other fields, including ADR, deposit type, room assignment, booking changes and parking requests, require a feature-availability review. ADR regression must also exclude ADR-derived predictors. Forecasting and clustering have separate grain, feature and evaluation contracts. Future model evaluation will use leakage-aware validation and metrics beyond accuracy.

**Business limitations:** Booked room value is not actual revenue or confirmed revenue loss. Occupancy and RevPAR cannot be calculated reliably without room capacity data.

---

## Data source

- Kaggle: [Hotel Booking Demand](https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand)
- Original paper: Antonio, N., de Almeida, A., & Nunes, L. (2019). *Hotel booking demand datasets.* Data in Brief, 22, 41–49.
- Column descriptions: see the original paper and the variable inventory in [Notebook 01](notebooks/01_data_understanding_and_cleaning.ipynb). The separate data dictionary is maintained locally.
