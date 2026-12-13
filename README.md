# Hotel Booking Demand — Machine Learning & Revenue Intelligence

An end-to-end data project with booking data from two hotels in Portugal (a city hotel in Lisbon and a resort hotel in the Algarve), 2015–2017.

The project has four goals:

1. **Data analysis:** Where, when and in which channels do cancellations happen?
2. **Business intelligence:** Define the KPIs that hotel managers need every day and build a Power BI dashboard.
3. **Data science:** Study cancellation risk, historical ADR prediction, weekly booking demand and booking profile segmentation with leakage-aware evaluation and multiple preprocessing pipelines.
4. **Model deployment:** Package accepted models for batch predictions, SQL Server, Power BI, FastAPI and Streamlit.

> **Project status (2026-12-13):** Phases 0 and 1 are complete at the technical level. Phase 2 implementation, data export, validation and Git closure are complete; the next technical phase is SQL Server and Excel analytics. The exploratory and preparation analysis is available in [Notebook 01](notebooks/01_data_understanding_and_cleaning.ipynb). Model training, BI development and deployment are planned, not completed.

**Technical implementation progress:** 3 of 11 phases (27.27%); Phase 2 closed at commit `8b7cc9d`. Four ML studies are planned; none has been trained. This percentage counts phases, not work effort.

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
| 3 | Business analysis with SQL | Data analysis | SQL Server (T-SQL), Excel | Next |
| 4 | KPI design and Power BI data model | Business intelligence | Power BI (Power Query, DAX) | Planned |
| 5 | Power BI dashboard | Business intelligence | Power BI | Planned |
| 6 | Hypothesis testing | Data science | SciPy | Planned |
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

### Planned ML studies — Phase 7

| Study | Method | Notebook | Status |
|---|---|---|---|
| Cancellation risk | Classification | `03_cancellation_model.ipynb` | Planned |
| Historical ADR | Regression | `04_adr_regression.ipynb` | Planned |
| Weekly arrival-cohort booking demand | Time series | `05_demand_forecasting.ipynb` | Planned |
| Booking profile segmentation | Clustering | `06_booking_segmentation.ipynb` | Planned |

We will compare suitable preprocessing pipelines (unscaled, standard, robust, min-max, power and mixed transformations, with optional feature selection/PCA). Learned preprocessing and tuning use development folds only. Regression target transformations will be evaluated on the original ADR scale. Forecasts use chronological walk-forward validation and information available at each forecast origin. Clustering uses stability and interpretability checks rather than classification accuracy. We will compare models to simple baselines, report negative results and keep the final supervised test sets separate from selection.

ADR timing and historical booking visibility require a readiness review. Forecasts describe recorded bookings by arrival period, not total market demand or occupancy. There is no unique customer ID, so segments describe booking profiles. The planned expected booked-room value proxy uses a calibrated cancellation probability, eligible ADR and booked nights; it is not actual revenue or a promise of savings.

### Next steps — Phase 3

Load the prepared dataset into SQL Server using a staging and validation workflow, reconcile the typed table with Python results, answer business questions with T-SQL, build views for Power BI and check selected results in Excel. SQL/BI work has not yet been implemented.

---

## Folder structure

The following tree shows the planned project layout, including local-only files. Some folders and outputs will be created in later phases.

```
hotel booking demand/
├── data/
│   ├── hotel_bookings.csv          # raw data from Kaggle — we never change it
│   └── processed/
│       └── hotel_bookings_clean.csv # generated locally; not tracked
├── notebooks/                      # Python notebooks
├── sql/                            # T-SQL scripts
├── powerbi/                        # Power BI file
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
This supports reproducible analysis. Raw and processed datasets, local planning files and learning notes are not published to GitHub. Only the root README is published among Markdown files.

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

### Modeling considerations

The majority-class accuracy baseline is 62.96%, with a class imbalance ratio of approximately 1.70:1. No model has been trained yet.

For cancellation prediction, the planned prediction time is booking creation. `reservation_status` directly reveals the target, and `reservation_status_date` contains outcome-related information. Both will be excluded from model inputs. Outcome-dependent value proxies and the checkout discrepancy flag will also be excluded; the technical ID is for tracking, not prediction. Other fields, including ADR, deposit type, room assignment, booking changes and parking requests, require a feature-availability review. ADR regression must also exclude ADR-derived predictors. Forecasting and clustering have separate grain, feature and evaluation contracts. Future model evaluation will use leakage-aware validation and metrics beyond accuracy.

**Business limitations:** Booked room value is not actual revenue or confirmed revenue loss. Occupancy and RevPAR cannot be calculated reliably without room capacity data.

---

## Data source

- Kaggle: [Hotel Booking Demand](https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand)
- Original paper: Antonio, N., de Almeida, A., & Nunes, L. (2019). *Hotel booking demand datasets.* Data in Brief, 22, 41–49.
- Column descriptions: see the original paper and the variable inventory in [Notebook 01](notebooks/01_data_understanding_and_cleaning.ipynb). The separate data dictionary is maintained locally.
