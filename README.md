# Hotel Booking Cancellations: Analysis, BI and Prediction

An end-to-end data project with booking data from two hotels in Portugal (a city hotel in Lisbon and a resort hotel in the Algarve), 2015–2017.

The project has four goals:

1. **Data analysis:** Where, when and in which channels do cancellations happen?
2. **Business intelligence:** Define the KPIs that hotel managers need every day and build a Power BI dashboard.
3. **Data science:** Predict whether a booking will be cancelled, using only the information we have at booking time.
4. **Model deployment:** Take the model out of the notebook and make it usable (API, simple app, batch predictions).

> **Project status (2026-12-11):** Phases 0 and 1 are complete at the technical level. Phase 2 — Data cleaning and new features — is next. The exploratory analysis is available in [Notebook 01](notebooks/01_data_understanding_and_cleaning.ipynb). Model training, BI development and deployment are planned, not completed.

**Technical progress:** 2 of 11 phases (18.18%).

---

## Project flow

```
                     ┌──► SQL Server ──► Power BI dashboard ◄──────────────┐
                     │    business        KPIs, DAX                        │
Raw CSV ──► Python ──► Clean   questions                                   │ risk scores
            cleaning   data ──► Hypothesis tests                           │
                       │                                                   │
                       └──► Cancellation model ──► Deployment ─────────────┘
                                                    ├─ FastAPI (real-time predictions)
                                                    ├─ Streamlit (demo app)
                                                    └─ Batch predictions → SQL Server
```

In the planned final workflow, the model will write a cancellation risk score for each booking to SQL Server, and Power BI will show these scores on a "Risky Bookings" page. This will connect the data science output to the BI layer.

---

## Business questions

- What is the overall cancellation rate? How does it change by hotel type and over time?
- Which market segments, distribution channels and countries cancel more?
- How do the daily rate (ADR) and demand change during the year? What is the potential booked room value associated with cancellations?
- Which booking features are associated with a higher risk of cancellation? Are these differences statistically significant?
- Can the hotel find high-risk bookings early and take action?

---

## Phases

| # | Phase | Area | Tools | Status |
|---|---|---|---|---|
| 0 | Project setup | — | conda, VS Code, Git | Complete (technical) |
| 1 | Data understanding | Data analysis | pandas, NumPy, matplotlib, seaborn, SciPy, statsmodels | Complete (technical) |
| 2 | Data cleaning and new features | Data analysis | pandas, pytest | Next |
| 3 | Business analysis with SQL | Data analysis | SQL Server (T-SQL), Excel | Planned |
| 4 | KPI design and Power BI data model | Business intelligence | Power BI (Power Query, DAX) | Planned |
| 5 | Power BI dashboard | Business intelligence | Power BI | Planned |
| 6 | Hypothesis testing | Data science | SciPy | Planned |
| 7 | Cancellation prediction model | Data science | scikit-learn, Optuna | Planned |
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

## Next steps — Phase 2

1. Check the environment and set up pytest.
2. Finalize the cleaning decisions using business context and the Phase 1 findings.
3. Build reusable cleaning and feature engineering functions in `src/`.
4. Create arrival and booking dates, guest counts, stay duration and clearly defined booked-value or revenue proxies.
5. Develop automated validation tests in `tests/` and compare the raw and cleaned data.
6. Export the cleaned dataset to `data/processed/hotel_bookings_clean.csv`.

From Phase 2 onward, automated validation will be implemented in pytest scripts. Notebooks will focus on analysis, tables, charts and interpretation. The cleaning policy and modeling features will be reviewed separately to avoid data leakage.

---

## Folder structure

The following tree shows the planned project layout, including local-only files. Some folders and outputs will be created in later phases.

```
hotel booking demand/
├── data/
│   ├── hotel_bookings.csv          # raw data from Kaggle — we never change it
│   └── processed/                  # clean data and prediction outputs
├── notebooks/                      # Python notebooks
├── sql/                            # T-SQL scripts
├── powerbi/                        # Power BI file
├── docs/                           # local data dictionary, KPI dictionary, model card
├── models/                         # saved model files
├── src/                            # reusable Python code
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
6. Open [Notebook 01](notebooks/01_data_understanding_and_cleaning.ipynb) in VS Code, click **Select Kernel → Python Environments** (top right) and choose `hotel-booking`.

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

All results below are based on the original dataset, before cleaning. ADR means average daily rate. Its currency is not confirmed in this analysis.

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

Counts may overlap. These are selected findings from the 17-item decision register, not applied cleaning operations.

There is no unique booking ID. Simulated exact duplicate removal reduces the dataset to 87,396 records and changes the cancellation rate from 37.04% to 27.49%. Identical rows may represent different bookings, so automatic deletion could change important business metrics and group distributions.

### Validation and reproducibility

- **187/187 recorded Phase 1 checks passed**, including exploratory, structural and technical checks.
- The final eight checks passed, including exact DataFrame equality with a fresh CSV read, schema validation and count reconciliation.
- SHA-256 hashes matched before and after the final rerun procedure, confirming that the raw CSV was unchanged during that interval.
- Phase 1 was committed and pushed as `dd3b835`; local and remote branches matched at closure.
- These checks are not pytest test results. The formal pytest suite is planned for Phase 2. A separate clean-kernel Run All confirmation was not recorded, and the remaining optional visual reviews were skipped.

### Modeling considerations

The majority-class accuracy baseline is 62.96%, with a class imbalance ratio of approximately 1.70:1. No model has been trained yet.

The planned prediction time is booking creation. `reservation_status` directly reveals the target, and `reservation_status_date` contains outcome-related information. Both will be excluded from model inputs. Other fields, including deposit type, room assignment, booking changes and parking requests, require a feature-availability review. Future model evaluation will use leakage-aware validation and metrics beyond accuracy.

**Business limitations:** Booked room value is not actual revenue or confirmed revenue loss. Occupancy and RevPAR cannot be calculated reliably without room capacity data.

---

## Data source

- Kaggle: [Hotel Booking Demand](https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand)
- Original paper: Antonio, N., de Almeida, A., & Nunes, L. (2019). *Hotel booking demand datasets.* Data in Brief, 22, 41–49.
- Column descriptions: see the original paper and the variable inventory in [Notebook 01](notebooks/01_data_understanding_and_cleaning.ipynb). The separate data dictionary is maintained locally.
