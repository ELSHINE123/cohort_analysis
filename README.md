# ⚡ PulseFlow Analytics — SaaS Cohort Retention & Churn Early-Warning System

An SQL-centric analytical processing system and executive Streamlit control center for detecting **silent customer churn**, reconciling **Monthly Recurring Revenue (MRR) waterfalls**, and tracking **cohort retention & Net Dollar Retention (NDR)**.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    A["CSV / Parquet Uploads<br/>or Synthetic Simulator"] --> B["Edge Validation & Quarantine<br/>(Pydantic Schemas)"]
    B -->|"Valid DataFrames / Parquet"| C["DuckDB In-Process OLAP<br/>(Logical Views + SQL Models)"]
    B -->|"Invalid Rows"| Q["Quarantined Error CSV<br/>(Row Index + Diagnostics)"]
    C --> D["AnalyticsEngine Service Layer<br/>(src/engine/analytics.py)"]
    D --> E["Streamlit + Plotly Control Center<br/>(app.py)"]
```

### Key Engineering Features
* **Pure SQL Analytical Core (`sql/`):**
  * `01_cohort_retention.sql`: 4-step CTE pipeline calculating Logo Retention % and Net Dollar Retention (NDR %) across lifecycle months ($M_0 \dots M_{11}$).
  * `02_mrr_waterfall.sql`: `LAG()` window-function revenue bridge decomposing New, Expansion, Contraction, and Churn MRR ($\text{Ending MRR}_t = \text{Ending MRR}_{t-1} + \text{Net Change}_t$).
  * `03_health_scoring.sql`: 100-point composite Health Index combining **Usage Velocity Decay** (14d vs. 45d rolling window, 40 pts), **Support SLA Friction** (30 pts), and **Billing Risk** (30 pts).
* **Pluggable Ingestion & Quarantine (`src/adapters/file_loader.py`):** Validates uploaded `.csv` / `.parquet` files at the edge against strict Pydantic contracts (`src/schemas.py`), isolating malformed rows into downloadable error reports without crashing the dashboard.
* **Session-Isolated DuckDB Execution (`src/engine/analytics.py`):** Queries logical views (`subscriptions`, `product_events`, `support_tickets`), enabling live in-memory swaps between sample Parquet fixtures and user-uploaded datasets.
* **Executive Control Center (`app.py`):**
  * Equal-height 6-metric KPI ribbon (ARR, Ending MRR, ARPU, Active Accounts, Revenue at Risk, Portfolio Health).
  * Interactive Plotly triangular cohort heatmap & retention decay curves.
  * Dual-axis MRR waterfall + full 12-month financial reconciliation table with `FY 2025 TOTAL`.
  * Exploded risk distribution donut, Palette B grouped exposure bars, and zero-scroll 7-column CRM table with automated root-cause diagnostics.

---

## 📋 Prerequisites

* **Python:** `3.11+` (tested on Python `3.13`)
* **Core Libraries** (pinned in `requirements.txt`):
  * `duckdb >= 1.1.3`, `pyarrow >= 18.1.0`, `pandas >= 2.2.0`, `numpy >= 2.1.0`
  * `pydantic >= 2.10.0`, `faker >= 33.1.0`
  * `streamlit >= 1.40.0`, `plotly >= 5.24.0`
  * `pytest >= 8.3.0`, `python-dotenv >= 1.0.1`

---

## 🚀 Quick Start (Local)

```bash
# 1. Navigate into the project directory
cd cohort_analysis

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Launch the dashboard
streamlit run app.py
```

*(Optional)* Regenerate the synthetic 500-account benchmark datasets:
```bash
python -m src.generator
```

---

## 🧪 Running Automated Tests

Run the 16-test `pytest` suite covering Pydantic edge validation, quarantine ingestion, and DuckDB financial invariants:

```bash
pytest -v
```

---

## ☁️ Deployment Guide (Streamlit Community Cloud)

This project is architected for **$0 stateless deployment** on **Streamlit Community Cloud** (no Docker or external database server required):

1. Push the `cohort_analysis` repository to GitHub (synthetic benchmark fixtures in `data/sample/*.parquet` are tracked so the app boots immediately).
2. Sign in to [share.streamlit.io](https://share.streamlit.io/) and click **New app**.
3. Select your GitHub repository and branch (`master` / `main`).
4. Set **Main file path** to `app.py` (or `cohort_analysis/app.py` if deploying from a parent monorepo).
5. Click **Deploy!** — Streamlit Cloud installs `requirements.txt` and launches the DuckDB + Plotly dashboard automatically.

---

## 📁 Project Structure

```text
cohort_analysis/
├── .streamlit/config.toml        # Slate & Indigo dark theme tokens
├── app.py                        # Executive Streamlit Control Center
├── sql/                          # Version-controlled DuckDB SQL models
│   ├── 01_cohort_retention.sql
│   ├── 02_mrr_waterfall.sql
│   └── 03_health_scoring.sql
├── src/
│   ├── schemas.py                # Canonical Pydantic 2.x data contracts
│   ├── generator.py              # Multi-persona synthetic SaaS simulator
│   ├── adapters/file_loader.py   # CSV/Parquet edge validator & quarantine loader
│   └── engine/analytics.py       # Decoupled DuckDB Service Layer
├── data/sample/                  # Synthetic Snappy Parquet benchmark tables
├── tests/                        # Pytest suite (schemas, ingestion, SQL invariants)
├── docs/PROJECT_LEARNING_GUIDE.md
└── requirements.txt
```
