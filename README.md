# OECD Economic Dashboard
### G7 + BRICS-OECD + Southern Africa | 1990–2024 | Fiscal · Labour · Trade

> A multi-domain economic intelligence platform covering 19 countries across three analytical domains — built end-to-end in Python, SQL, Excel, and Power BI.

[![Python](https://img.shields.io/badge/Python-3.11-blue?style=flat-square)](https://python.org)
[![SQLite](https://img.shields.io/badge/SQLite-3.x-lightgrey?style=flat-square)](https://sqlite.org)
[![Excel](https://img.shields.io/badge/Excel-Advanced-217346?style=flat-square)](https://microsoft.com/excel)
[![Power BI](https://img.shields.io/badge/Power_BI-DAX-F2C811?style=flat-square)](https://powerbi.microsoft.com)

---

## What This Is

A complete analytical pipeline from raw World Bank data through to publication-ready dashboards. Built to demonstrate the full analyst stack: ETL, SQL transformation, Excel modelling, and Power BI reporting — all on a single coherent economic dataset.

**Three analytical domains across 19 countries:**

| Group | Countries |
|-------|-----------|
| G7 | USA, GBR, DEU, FRA, JPN, CAN, ITA |
| BRICS-OECD | BRA, MEX, ZAF, TUR, CHL, COL |
| Southern Africa | ZWE, ZMB, BWA, MOZ, NAM, LSO |

---

## Four Deliverables

### 1. Python ETL Pipeline (`pipeline/`)
- **Extractor**: `wb_extractor.py` — pulls 23 indicators via World Bank API for all 19 countries, 1990–2024. Handles pagination, rate limits, and caching.
- **Synthetic fallback**: `synthetic_data.py` — generates analytically realistic data when API is unavailable. Same schema, swap-in ready.
- **Loader**: `db_loader.py` — loads into SQLite with dimensional schema (star schema), builds analytical views, exports CSVs for downstream tools.

### 2. SQL Analytical Library (`sql/`)
Full dbt-style layered architecture across 15+ queries:

| Layer | Queries |
|-------|---------|
| Staging | Data completeness audit, quality checks |
| Intermediate | YoY changes, rolling averages, group benchmarks |
| Marts | Fiscal scorecard, labour dashboard, trade exposure |
| Advanced | Triple-domain vulnerability matrix, GFC/COVID impact, productivity convergence |

Key advanced queries:
- **Fiscal Stress Streaks** — identifies countries with persistent stress using window functions
- **Triple-Domain Vulnerability Matrix** — flags countries simultaneously stressed in all three domains
- **GFC Impact Severity** — pre/trough/recovery analysis using CTEs
- **Labour Productivity Convergence** — emerging vs G7 gap over time with 10-year convergence metric
- **COVID Fiscal Response** — 2019→2020→2022 fiscal deterioration by country

### 3. Excel Workbook (`excel/OECD_Economic_Dashboard.xlsx`)
8-sheet professional workbook:

| Sheet | Contents |
|-------|----------|
| 📋 Cover | Project summary, key stats, sheet index |
| 📊 Scorecard | Country rankings with composite indices, conditional formatting |
| 📈 Fiscal | Fiscal balance, debt, revenue, expenditure — all years |
| 👷 Labour | Unemployment, participation, productivity, gender gap |
| 🌍 Trade | Current account, openness, FDI, external debt |
| 📉 Time Series | Group average trends with embedded line charts |
| 🔢 Data — Wide | Master dataset as Excel Table (Power Query source) |
| 📖 Methodology | Indicator definitions, index formulas, data sources |

**Excel techniques used:**
- Color-scale conditional formatting on all composite indices
- Data bars for labour health scores
- Excel Tables for Power Query compatibility
- Group-coded row fills (G7/BRICS-OECD/Southern Africa)
- Embedded line charts from pivot tables
- Professional typography (Arial) with industry-standard financial formatting

### 4. Power BI Report (`powerbi/`)
Complete schema, 30 DAX measures, 6 report pages:

**DAX measures by category:**
- 15 KPI measures (group averages, latest values)
- 3 time intelligence (YoY change, 3Y/5Y rolling averages)
- 3 ranking measures (global and within-group RANKX)
- 5 benchmark comparisons (G7 vs peers, gap calculations)
- 8 classification measures (rating labels with emoji indicators)
- 2 crisis impact measures (GFC, COVID)

**Report pages:**
1. Executive Overview — KPI cards, scatter, treemap, map
2. Fiscal Sustainability — debt scatter, waterfall, scorecard table
3. Labour Markets — participation gaps, youth premium, gender analysis
4. Trade & External — CA waterfall, openness trends, risk map
5. South Africa Deep Dive — all three indices vs G7 benchmark
6. Crisis Comparison — GFC/COVID impact and recovery analysis

---

## Composite Indices

Three original composite indices computed from raw indicators:

### Fiscal Stress Index (0 = safe, 1 = crisis)
```
FSI = (Debt/GDP ÷ 150) × 0.40
    + (|FiscalDeficit ÷ 10|) × 0.35
    + (Interest/Revenue ÷ 25) × 0.25
```
*Inspired by IMF Fiscal Monitor methodology.*

### Labour Health Score (0 = distressed, 1 = strong)
```
LHS = (1 − Unemployment/25) × 0.30
    + (LFP ÷ 100) × 0.25
    + (1 − VulnerableEmp/80) × 0.25
    + (1 − YouthUnemployment/50) × 0.20
```
*Based on ILO Decent Work indicators.*

### External Vulnerability Index (0 = resilient, 1 = exposed)
```
EVI = (|CA Balance ÷ 10|) × 0.40
    + (ExternalDebt ÷ 200) × 0.35
    + (FDI < 0 ? 1 : 0) × 0.25
```
*IMF External Sector Report methodology.*

---

## Quick Start

```bash
# 1. Install dependencies
pip install pandas openpyxl requests sqlalchemy

# 2. Generate data (uses synthetic fallback if WB API unavailable)
python -m pipeline.extractors.synthetic_data

# 3. Build database
python -m pipeline.loaders.db_loader

# 4. Build Excel workbook
python excel/build_workbook.py

# 5. Review Power BI schema
python powerbi/powerbi_schema_and_dax.py

# 6. Open in Power BI Desktop
# Connect to: pipeline/data/processed/wide.csv
# Follow: powerbi/powerbi_schema_and_dax.py → SETUP_GUIDE
```

---

## Key Analytical Findings

**Fiscal:** Japan and Italy carry the highest G7 debt burdens (>130% GDP). Southern African nations face the steepest interest-to-revenue ratios, constraining fiscal space for development spending.

**Labour:** South Africa's unemployment rate (~26%) is 4× the G7 average. Youth unemployment premiums are highest in Southern Europe and Southern Africa — structural, not cyclical.

**Trade:** Southern African economies show growing remittance dependency (Lesotho >20% GDP). BRICS-OECD members have increased trade openness faster than G7 over the post-GFC decade.

**Triple Stress:** Countries simultaneously stressed across all three domains include Zimbabwe, Mozambique, and (in crisis years) Pakistan and Argentina — none currently in this dataset but the framework is designed to flag them.

---

## Data Sources

| Source | Coverage | Access |
|--------|----------|--------|
| World Bank WDI | All indicators | data.worldbank.org/indicator |
| IMF World Economic Outlook | Fiscal/macro | imf.org/en/Publications/WEO |
| ILO ILOSTAT | Labour | ilostat.ilo.org |
| OECD.Stat | OECD members | stats.oecd.org |

---

## File Structure

```
oecd-dashboard/
├── pipeline/
│   ├── config.py                    # Country and indicator definitions
│   ├── extractors/
│   │   ├── wb_extractor.py          # World Bank API pull
│   │   └── synthetic_data.py        # Fallback data generator
│   ├── loaders/
│   │   └── db_loader.py             # SQLite schema and ETL
│   └── data/
│       ├── raw/                     # Extracted CSVs
│       ├── processed/               # Analytical CSVs for Excel/PBI
│       └── oecd_dashboard.db        # SQLite database
├── sql/
│   └── oecd_analytical_library.sql  # 15+ analytical queries
├── excel/
│   ├── build_workbook.py            # Excel builder script
│   └── OECD_Economic_Dashboard.xlsx # Output workbook
├── powerbi/
│   └── powerbi_schema_and_dax.py   # DAX library + setup guide
└── README.md
```

---

*KM Mokoena — DTIC SQL Analyst | github.com/The-House-Of-Kgosi*
