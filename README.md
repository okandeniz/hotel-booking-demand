# Hotel Booking Cancellations: Analysis, BI and Prediction

An end-to-end data project with booking data from two hotels in Portugal (a city hotel in Lisbon and a resort hotel in the Algarve), 2015–2017.

The project has four goals:

1. **Data analysis:** Where, when and in which channels do cancellations happen?
2. **Business intelligence:** Define the KPIs that hotel managers need every day and build a Power BI dashboard.
3. **Data science:** Predict whether a booking will be cancelled, using only the information we have at booking time.
4. **Model deployment:** Take the model out of the notebook and make it usable (API, simple app, batch predictions).

> This project is in progress. See [`plan.md`](plan.md) for the full plan and [`progress.md`](progress.md) for the current status.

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

In the last step the loop closes: the model writes a cancellation risk score for each booking to SQL Server,
and Power BI shows these scores on a "Risky Bookings" page. This way, the data science output is used in the BI layer.

---

## Business questions

- What is the overall cancellation rate? How does it change by hotel type and over time?
- Which market segments, distribution channels and countries cancel more?
- How do the daily rate (ADR) and demand change during the year? How much revenue is lost because of cancellations?
- Which booking features increase the risk of cancellation? Are these differences statistically significant?
- Can the hotel find high-risk bookings early and take action?

---

## Phases

| # | Phase | Area | Tools |
|---|---|---|---|
| 0 | Project setup | — | conda, VS Code, Git |
| 1 | Data understanding | Data analysis | Python (pandas) |
| 2 | Data cleaning and new features | Data analysis | Python (pandas) |
| 3 | Business analysis with SQL | Data analysis | SQL Server (T-SQL), Excel |
| 4 | KPI design and Power BI data model | Business intelligence | Power BI (Power Query, DAX) |
| 5 | Power BI dashboard | Business intelligence | Power BI |
| 6 | Hypothesis testing | Data science | Python (scipy) |
| 7 | Cancellation prediction model | Data science | Python (scikit-learn) |
| 8 | Model packaging and batch predictions | Data science | joblib, SQL Server, Power BI |
| 9 | Model API and demo app | Data science | FastAPI, pytest, Streamlit, (Docker) |
| 10 | Findings and publishing | All | Markdown, GitHub |

Details of each phase (steps, topics, outputs) are in [`plan.md`](plan.md).

---

## Folder structure

```
hotel booking demand/
├── data/
│   ├── hotel_bookings.csv          # raw data from Kaggle — we never change it
│   └── processed/                  # clean data and prediction outputs
├── notebooks/                      # Python notebooks
├── sql/                            # T-SQL scripts
├── powerbi/                        # Power BI file
├── docs/                           # data dictionary, KPI dictionary, model card
├── models/                         # saved model files
├── src/                            # reusable Python code
├── app/                            # FastAPI service and Streamlit app
├── tests/                          # pytest tests
├── reports/
│   └── figures/                    # saved charts and screenshots
├── notes/                          # learning notes (in Turkish)
├── plan.md                         # project plan
├── progress.md                     # current status
├── requirements.txt
└── README.md
```

**Golden rule:** We never touch the raw data (`data/hotel_bookings.csv`). All cleaning happens in code, and the result goes to `data/processed/`.
This makes every step reproducible.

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
   pip install -r requirements.txt
   ```
4. In VS Code, open the folder with **File → Open Folder** and install the **Python** and **Jupyter** extensions from Microsoft.
5. Open a notebook in `notebooks/`, click **Select Kernel → Python Environments** (top right) and choose `hotel-booking`.

Not using conda? Create a virtual environment with `python -m venv .venv`, activate it, and run `pip install -r requirements.txt`.

---

## Results

*We will fill this section as the project moves forward.*

---

## Data source

- Kaggle: [Hotel Booking Demand](https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand)
- Original paper: Antonio, N., de Almeida, A., & Nunes, L. (2019). *Hotel booking demand datasets.* Data in Brief, 22, 41–49.
- Column descriptions: [`docs/data_dictionary.md`](docs/data_dictionary.md)
