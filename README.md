# Hotel Booking Demand — Machine Learning & Revenue Intelligence

An end-to-end data project with booking data from two hotels in Portugal (a city hotel in Lisbon and a resort hotel in the Algarve), 2015–2017.

The project has four goals:

1. **Data analysis:** Where, when and in which channels do cancellations happen?
2. **Business intelligence:** Define the KPIs that hotel managers need every day and build a Power BI dashboard.
3. **Data science:** Study cancellation risk, historical ADR prediction, weekly booking demand and booking profile segmentation with leakage-aware evaluation and multiple preprocessing pipelines.
4. **Local model delivery:** Package accepted models for batch scoring and SQL Server, specify optional Power BI score pages, and provide FastAPI and Streamlit demos.

> **Project status:** The local portfolio is complete through Phase 10. Cancellation classification and historical ADR regression are available through verified local packages, SQL Server batch scoring, FastAPI, and Streamlit. Weekly demand forecasting and booking profile segmentation remain research-only.

The project evaluates historical booking data and has no live deployment approval.

## Reproduce the local demo

Use the tested `hotel-booking` Python 3.12 environment. Supply the original Kaggle CSV at `data/hotel_bookings.csv` and the matching Phase 7 research files under `data/processed/ml_research/`. This repository includes the research notebooks and source. The ten frozen research files are local inputs to packaging and must be present for the exact parity check.

```powershell
python -m pip install -r requirements.txt
python -m src.data_export
python -m src.frozen_snapshot
python -m src.package_models
python -m src.batch_scores
python -m streamlit run app/streamlit_app.py
```

On an existing workspace, reuse validated data, packages and batch files. The export and packaging commands protect existing output paths. Use a separate empty project copy to reproduce already generated files. The [API and Streamlit instructions](#phase-9--local-api-and-streamlit-demo) describe request fields, local ports and model availability.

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

The research workflow now uses separate booking-level scores and hotel-week forecasts. Only research-accepted models are candidates for packaging; no model is approved for live use. The expected booking value is a simplified proxy, not actual revenue.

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
| 7 | Multi-model ML development and integrated decision analytics | Data science | scikit-learn, statsmodels, Optuna, LightGBM, XGBoost, CatBoost | Complete (research; 2 GO, 2 NO-GO) |
| 8 | Model packaging and batch predictions | Data science | joblib, SQL Server, Power BI, pytest | Local packages and SQL batch verified. Power BI prediction page specification supplied |
| 9 | Model API and demo app | Data science | FastAPI, pytest, Streamlit | Local API and Streamlit demo verified |
| 10 | Findings and publication preparation | All | pytest, Markdown, Git | Local portfolio and isolated reproduction verified |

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

## Phase 7 — Multi-model ML research and integrated decision analytics

Four studies were implemented with task-specific feature contracts, chronological evaluation, train-only learned preprocessing, controlled experiment budgets and frozen model selection. The final evaluation did not drive model reselection.

| Study | Notebook | Frozen research model | Decision |
|---|---|---|---|
| Cancellation risk | [03 — Classification](notebooks/03_cancellation_model.ipynb) | OPT_CAT_17 (CatBoost) | GO — packaging review |
| Historical ADR | [04 — Regression](notebooks/04_adr_regression.ipynb) | OPT_HGB_11 (Histogram Gradient Boosting) | GO — packaging review |
| Weekly arrival-cohort booking demand | [05 — Forecasting](notebooks/05_demand_forecasting.ipynb) | ARIMA_100 | NO-GO |
| Booking profile segmentation | [06 — Clustering](notebooks/06_booking_segmentation.ipynb) | KMEANS_P01_NO_CHANNEL_K4 | NO-GO |
| Integrated decision analytics | [07 — Integration](notebooks/07_integrated_decision_analytics.ipynb) | Frozen research outputs | Retrospective only |

### Research design

- Preserved the frozen 119,390 × 55 analytical dataset and all original records. The derived booking-date cutoff for booking-level studies is 2017-04-01: 110,075 development profiles and 9,315 reserved final booking records.
- Supervised learning uses three primary chronological development folds, with a fourth sensitivity fold. Training labels must be observable before the training cutoff. Maturity-based selection disproportionately excludes longer-lead records.
- Compared task-appropriate preprocessing configurations: median imputation, standard/robust/min-max scaling, selective log1p, Yeo–Johnson, mixed transforms, PCA and standard/rare-grouped one-hot encoding. Incompatible Box–Cox configurations were skipped rather than shifting data arbitrarily.
- Used controlled Optuna searches for classification and regression. Compared original-scale regression metrics after inverse target transformation. Forecasting used expanding-origin backtesting; clustering used common-reference distances, perturbation stability, temporal and duplicate-pattern sensitivity.
- Preserved all existing tests and used focused new tests for leakage-sensitive splits, feature contracts, train-only transforms, forecasting windows and cluster-label alignment.

### Final research acceptance

The following metrics use protected final evaluation cohorts, with baselines chosen in development. Acceptance thresholds were established before final evaluation.

| Study | Frozen model vs baseline (final) | Additional gate results | Final decision |
|---|---|---|---|
| Cancellation | AP 0.415749 vs dummy prior 0.281589 (+47.64%) | Brier 0.185317 vs 0.217099; log loss 0.549275 vs 0.626624 | GO (3/3 gates) |
| ADR | MAE 32.7492 vs hotel-season median 52.4616 (37.58% reduction) | RMSE 41.5061 vs 67.4951; R² 0.5380 | GO (2/2 gates) |
| Forecast | Mean WAPE 12.6720% vs Naive 12.2003% (−3.87% relative improvement) | Complete 144-forecast grid; each hotel within maximum 10% deterioration; ≥5% overall lift failed | NO-GO (2/3 gates) |
| Segmentation | Common-reference silhouette 0.2596; assignment agreement ARI 0.9989 | 100% assignment coverage; minimum cluster share 0% vs required 3% | NO-GO (3/4 gates) |

#### Cancellation classification

- Compared 20 initial configurations and 40 completed Optuna trials. The selected CatBoost pipeline uses P00 median imputation and dense rare-grouped one-hot encoding (minimum frequency 0.005), with 13 approved booking feature inputs.
- Primary development mean AP 0.641865, ROC-AUC 0.723168, Brier 0.216407 and log loss 0.618930. Duplicate-pattern sensitivity materially reduced AP; keep the full original cohort.
- Sigmoid calibration worsened development probability losses, so raw probabilities were retained. A threshold of 0.23 was selected using hypothetical development-only error costs (FP=1, FN=5).
- Final training: 97,842 mature eligible records; final evaluation: 9,315 records (2,623 canceled). ROC-AUC 0.683230, precision 0.376093, recall 0.836066, F1 0.518808, and 5,831 flagged records (62.60%). The hypothetical cost is 5,788 versus 6,692 for flagging all bookings; this is not a measured intervention benefit.
- No original booking-time snapshots or perfect calibration have been established. The protected late cohort has no 181+ day lead-time records.

#### Historical ADR regression

- Compared 33 initial configurations and 40 completed Optuna trials. The selected HistGradientBoostingRegressor uses P00 median imputation, dense standard one-hot encoding, raw target and nonnegative clipped predictions; the 13 approved feature inputs exclude recorded prices and price-derived features.
- Primary development mean MAE 21.0051 versus 34.3784 for the strongest development baseline. Final training: 97,841 mature valid records; final evaluation: 9,315.
- Final mean recorded ADR 148.4903 vs estimated 123.4689; systematic prediction-minus-actual bias −25.0213. All five final booking months show negative bias; Complementary has especially limited performance.
- This is retrospective historical daily-rate estimation, not live price optimization, price elasticity estimation or a verified quote-time forecast.

#### Weekly arrival-cohort demand forecasting

- Target: the count of all recorded bookings by hotel and Monday-start planned arrival week, including canceled bookings. Partial boundary weeks were omitted; this is not occupancy, actual arrivals or unconstrained demand.
- Used 36 development and 18 final expanding weekly origins per hotel, horizons 1–4 (horizon 1 is the origin week). Compared eight candidate configurations against naive, moving-average and seasonal naive references. The selected per-hotel ARIMA(1,0,0) with constant had development mean WAPE 14.7710% versus Naive 16.7282%.
- On the final 144-forecast grid, ARIMA failed the relative WAPE improvement gate. Nominal 80% model-based prediction intervals covered 87.5% of final observations; overlapping horizons and limited support constrain interpretation.
- No accepted forecasting model or certified live fallback. Historical booking visibility is unverified; all forecast results are retrospective. Do not sum overlapping target weeks or join forecast records by booking ID.

#### Booking profile segmentation

- Compared 29 configurations spanning K-Means, Gaussian mixtures and sampled Ward hierarchical clustering; the chosen K-Means pipeline standardizes three numeric booking attributes, uses standard one-hot encoding for three categorical variables, and excludes distribution channel.
- Development common-reference silhouette 0.2141 and seed/resample median ARI 0.9964; distinct-pattern sensitivity ARI 0.7214. The frozen full-development model uses four stable profile labels.
- Final profile counts: Short-Stay 7,024; Long-Lead 0; Extended-Stay 763; Larger-Party 1,528. The bounded arrival window and late booking-date cutoff limit long-lead support (holdout maximum lead time 151 days, development 737).
- The missing Long-Lead cluster fails the predeclared minimum-share gate; no post-test cluster collapse or fallback was promoted. Profiles refer to booking rows, not unique customers, RFM or customer lifetime value. Outcome profiling is descriptive only.

### Integrated decision analytics

All three booking-level artifacts matched the frozen 9,315-record final cohort by technical source ID with 100% coverage, zero missing or duplicate keys, and matching cancellation and ADR targets. Forecast reconciliation matched all 144 composite-key forecasts against separate weekly recorded counts. The frozen dataset and configurations were read without retraining or rewriting research artifacts.

For eligible bookings with booked nights N, ADR A and raw estimated cancellation probability p:

- Booked value proxy = A × N
- Cancellation value exposure = p × A × N
- Expected booking value proxy = (1 − p) × A × N

| ADR scenario (same 9,315 records) | Booked value proxy | Cancellation exposure | Expected booking value |
|---|---:|---:|---:|
| Recorded ADR | 4,288,392.21 | 1,358,223.61 | 2,930,168.60 |
| Predicted ADR | 3,482,453.89 | 1,095,681.38 | 2,386,772.51 |

The observed cancellation rate is 28.16%, against mean predicted probability 28.46%. Expected cancellations total 2,650.76 vs 2,623 observed. Aggregate proximity is not proof of individual calibration. Predicted ADR produces a booked value proxy about 18.79% below the recorded ADR scenario. Both scenarios have full eligibility; zero ADR and zero nights are retained.

- At the frozen threshold, 62.60% of booking records are flagged, accounting for 87.58% of estimated recorded-ADR cancellation exposure and 90.04% of observed canceled value proxy.
- City Hotel accounts for 60.06% of estimated recorded-ADR exposure; Resort Hotel has greater exposure per booking (168.05 vs 134.01).
- Online TA accounts for 77.04% of estimated recorded-ADR exposure in the final cohort. Groups has a higher observed cancellation rate (40.51%), but only 1.52% of total estimated exposure.
- In explicitly retrospective profile analysis, Extended-Stay accounts for 8.19% of final booking profiles and 23.86% of estimated recorded-ADR exposure. The absent Long-Lead profile has undefined rates and values. The rejected segmentation model is not an accepted operational capability.

#### Equal-capacity prioritization example

A hypothetical 20% review capacity fixes the selection at 1,863 booking records. Both strategies rank frozen outputs without changing the classifier threshold or tuning on final outcomes.

| Ranking strategy | Selected records | Observed cancellations captured | Observed canceled value proxy | Value capture |
|---|---:|---:|---:|---:|
| Raw cancellation probability | 1,863 | 795 (30.31%) | 500,396.39 | 33.57% |
| Predicted ADR-based cancellation exposure | 1,863 | 807 (30.77%) | 898,512.60 | 60.27% |

The exposure-based ranking covers 398,116.21 more observed canceled value proxy (approximately 79.56% higher) at equal capacity. This is a retrospective concentration comparison, not a demonstrated reduction in cancellations, recovered revenue or an optimized live intervention policy.

A product of two separately estimated quantities does not generally estimate joint conditional revenue. Raw probabilities are not certified calibrated; ADR estimates are not conditional estimates of stayed-booking revenue, and availability at original booking time is unverified. Currency, realized revenue, fees, capacity and causal intervention benefits are not established.

### Phase 7 validation and reproducibility

- Final strict suite: `python -m pytest -q -W error` — **224 passed in 8.36 seconds**; `python -m pip check` reported no broken requirements. All 181 Phase 2 tests remain, plus 34 shared ML, five forecasting and four cluster alignment tests.
- Raw and processed CSV SHA-256 values matched the original reference. All ten local research artifact fingerprints matched the Phase 7.6 manifest at the final technical check.
- Saved notebooks 03–07 passed a static review for error outputs and identifiable temporary sharing cells before the final guided practice. A clean-kernel run/save of Notebook 07 was confirmed before that practice; earlier research notebooks were not rerun solely for reporting. Expensive research and complete clean-kernel reproducibility of Notebooks 03–06 remain separately unverified.
- Research artifacts are local and ignored. The original notebooks' exclusive-create artifact cells intentionally protect existing files. For a fresh research reproduction, use an isolated copy of the project, the matching dataset, an empty research output location and the same environment. Do not delete or overwrite frozen files in the original project. Notebook 07 reads the four completed research artifacts and cannot reconstruct them from a fresh clone without the earlier research outputs.
- No production binaries, live endpoints, price recommendations or operational forecasts are claimed.

## Phase 8 — Local model packages and batch scoring

| Model package | Mature training rows | Final rows matched by source ID | Maximum frozen score difference | Maximum reload difference |
|---|---:|---:|---:|---:|
| OPT_CAT_17 v1.0.0 | 97,842 | 9,315 | 0 | 0 |
| OPT_HGB_11 v1.0.0 | 97,841 | 9,315 | 0 | 0 |

The packaging command verifies the two data fingerprints and ten original research files. It fits each frozen configuration with the original training cutoff and saves a versioned joblib bundle only after parity checks pass. Frozen probability tolerance is 1e-12, ADR tolerance is 1e-8, and risk flags must agree exactly. The loader checks artifact metadata, the fitted feature order, the binary digest and dependency versions. Load packages built locally by this project. The two rejected research tracks have no scoring package.

Run from the project root in the `hotel-booking` environment with the matching original and prepared CSV and the ten frozen local research files in `data/processed/ml_research/`.

```powershell
python -m src.frozen_snapshot
python -m src.package_models
python -m src.batch_scores
```

Generated files are local. Packages go to `models/1.0.0/` and the batch goes to `data/processed/booking_scores_1.0.0.csv`. Version and batch output paths are protected from overwrite. Reuse verified outputs or reproduce in a separate workspace. The batch has 9,315 distinct technical source IDs, 5,831 risk flags and full coverage in both ADR proxy scenarios. The raw probability, flag and historical ADR estimate are separate from the recorded-ADR scenario. The score scope is retrospective, booked nights can be zero, and currency remains unconfirmed.

### SQL Server and Power BI score pages

After loading the matching SQL analytical fact table, use the existing local Windows-authenticated SQL Server connection. The default command creates the score schema and inserts the batch inside a transaction, checks it, then rolls the transaction back. The next command keeps a reconciled batch. Run the last command to check an existing version.

```powershell
python -m scripts.load_booking_scores
python -m scripts.load_booking_scores --commit
python -m scripts.load_booking_scores --verify-only
```

The new table keys rows by snapshot, model version and source ID. The existing historical booking fact remains separate. The local committed batch and independent readback matched all 9,315 scores with zero maximum row-level numeric difference. The largest aggregate absolute difference in readback was 1.54e-8. Phase 8 strict pytest passed 226 tests in 10.23 s.

In a local Power BI working copy, import `dbo.vw_booking_model_scores` as **Booking Scores** and use the [booking score DAX measures](powerbi/booking_score_measures.dax). For both optional pages, filter to one snapshot and one model version. Use the score table's hotel, arrival date and segment fields for filters. For **Cancellation Risk**, show scored and flagged bookings, mean cancellation probability and cancellation exposure by hotel and segment. For **Historical ADR**, show mean estimated ADR, recorded ADR proxy coverage and the estimated/recorded value proxies as separate measures. The unfiltered checks are 9,315 scored rows, 5,831 flag rows and 100% recorded ADR proxy coverage. Estimated booked value, exposure and expected value round to 3,482,453.89, 1,095,681.38 and 2,386,772.51. Add a research status callout for the forecast and segment NO-GO decisions. This page specification and DAX are supplied for manual Power BI integration. Native PBIX prediction page editing and acceptance are pending.

## Phase 9 — Local API and Streamlit demo

With the model packages from Phase 8 available, start either interface from the repository root. Both use the same scoring code. The Streamlit demo can run independently of the API.

```powershell
python -m uvicorn app.api:app --host 127.0.0.1 --port 8000
```

Open [Swagger UI](http://127.0.0.1:8000/docs) or use the [OpenAPI schema](http://127.0.0.1:8000/openapi.json).

| Endpoint | Result |
|---|---|
| `GET /health` | Process health and per-model readiness |
| `POST /predict/cancellation` (`/predict` alias) | Raw cancellation probability, flag at 0.23, model and scope metadata |
| `POST /predict/adr` | Nonnegative historical ADR estimate, model and scope metadata |
| `POST /predict/forecast` | HTTP 503 with the frozen forecast NO-GO reason |
| `POST /predict/segmentation` | HTTP 503 with the frozen segmentation NO-GO reason |

For both accepted endpoints, send the six nonnegative integer booking counts, five category strings, and an ISO `arrival_date`. The numeric fields are `lead_time`, `stays_in_weekend_nights`, `stays_in_week_nights`, `adults`, `children`, and `babies`. The categories are `hotel`, `meal`, `reserved_room_type`, `market_segment`, and `distribution_channel`. `children` may be null or omitted for the fitted numeric imputer. The service derives month and weekday from the date. The fitted encoders handle unseen categories. Invalid requests receive 422 and unavailable packages receive 503.

```powershell
python -m streamlit run app/streamlit_app.py
```

Open the [local demo](http://127.0.0.1:8501). Its theme uses white `#FFFFFF`, light gray `#F2F0F3`, red `#CD342E` and black `#000000`. **Random Fill** independently draws a uniformly selected feature row from the matching 9,315-record final cohort, so consecutive draws can repeat. Fields remain editable, **Predict** scores the current values, and **Reset** clears fields and scores. Edits clear the display of previous scores. Random Fill is unavailable if the matching prepared CSV is missing or fails verification. Entering a booking manually requires the local model packages for scoring.

The demo shows raw cancellation risk, the frozen risk flag, estimated historical ADR and simple booking value proxies computed from estimated ADR and booked nights. The forecast and segmentation views report frozen research status only. Browser checks exercised Random Fill, Predict and Reset. Local HTTP checks verified the Swagger route, health and 11 batch/API comparisons with exact probability, risk flag and ADR parity.

## Phase 10 — Final verification

| Check | Observed result |
|---|---|
| Isolated strict regression | 237 passed in 17.44 s. Dependency check clean |
| Rebuilt prepared dataset | 119,390 rows, 55 columns and exact reference SHA-256 |
| Protected fingerprints | All 12 files matched, including the ten frozen research files |
| Isolated model builds | 9,315 exact matches per model against frozen scores and after serializer reload |
| Batch reproduction | 9,315 unique records. Both value scenarios had full coverage. A repeat export refused to overwrite the batch |
| SQL Server readback | 9,315 matched rows, zero maximum row-level numeric difference, 1.30e-8 maximum aggregate difference |
| Streamlit layout | Random Fill, Predict and Reset verified at the desktop viewport and at 390 px |
| Saved notebooks | Seven inspected with zero saved error outputs and no marked temporary sharing cells |
| Isolated Notebook 07 | All 22 nonempty code cells ran in a fresh kernel with frozen research outputs |

The isolated check used a fresh tracked-source copy, the supplied raw CSV, the existing frozen research outputs and the tested Conda environment. Notebooks 01–06 received a saved-output review. Their clean-kernel runs were outside this verification, including the expensive Phase 7 searches. The Power BI score page recipe and DAX measures are included. Native acceptance of new PBIX prediction pages remains pending. Keep the raw and processed data, model packages and metadata, workbooks, and the data-bearing PBIX in the local workspace.

---

## Folder structure

The following tree shows the planned project layout, including local-only files. Some folders and outputs will be created in later phases.

```
hotel booking demand/
├── data/
│   ├── hotel_bookings.csv          # raw data from Kaggle — we never change it
│   └── processed/
│       ├── hotel_bookings_clean.csv # generated locally; not tracked
│       └── ml_research/             # local frozen configurations/scores/evaluations
├── notebooks/
│   ├── 01_data_understanding_and_cleaning.ipynb
│   ├── 02_hypothesis_testing.ipynb
│   ├── 03_cancellation_model.ipynb
│   ├── 04_adr_regression.ipynb
│   ├── 05_demand_forecasting.ipynb
│   ├── 06_booking_segmentation.ipynb
│   └── 07_integrated_decision_analytics.ipynb
├── sql/                            # 16 T-SQL scripts
├── scripts/
│   └── reconcile_sql.py             # CSV-to-SQL parity check
├── excel/                          # local-only Excel analysis workbook
├── powerbi/
│   ├── hotel_dashboard.pbix        # local only; not tracked
│   ├── hotel_theme.json            # reusable report theme
│   └── screenshots/                # eight report previews
├── docs/                           # local data dictionary, KPI dictionary, model card
├── models/                         # ignored local joblib packages and metadata
├── src/                            # reusable Python code
│   ├── data_cleaning.py
│   ├── feature_engineering.py
│   ├── pipeline.py
│   ├── schema.py
│   ├── cleaning_audit.py
│   ├── data_export.py
│   ├── ml_features.py
│   ├── ml_preprocessing.py
│   ├── ml_splits.py
│   ├── ml_forecasting.py
│   └── ml_segmentation.py
├── app/                            # FastAPI service, Streamlit app and shared validation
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

The full-dataset descriptive majority-class accuracy baseline is 62.96%; it is not the chronological final holdout baseline. The booking-time simulation excludes reservation status, status date as a predictor, technical IDs, outcome-dependent values, price-derived inputs, and uncertain-time fields such as room assignment, deposit, booking changes and requests. The 13 approved supervised inputs are plausible booking attributes, not verified original-time snapshots. Derived booking dates are arrival-selected, label maturity changes the training population, and whole-data descriptive analyses predated the protected ML holdout. Duplicate patterns and temporal dependence limit inference. Forecasting and clustering use separate grains and feature contracts. See Phase 7 above for the actual final baseline comparisons and limitations.

**Business limitations:** Booked room value is not actual revenue or confirmed revenue loss. Occupancy and RevPAR cannot be calculated reliably without room capacity data.

---

## Data source

- Kaggle: [Hotel Booking Demand](https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand)
- Original paper: Antonio, N., de Almeida, A., & Nunes, L. (2019). *Hotel booking demand datasets.* Data in Brief, 22, 41–49.
- Column descriptions: see the original paper and the variable inventory in [Notebook 01](notebooks/01_data_understanding_and_cleaning.ipynb). The separate data dictionary is maintained locally.
