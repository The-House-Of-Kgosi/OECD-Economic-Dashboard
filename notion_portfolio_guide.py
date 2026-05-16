# NOTION PORTFOLIO SETUP GUIDE
# ═══════════════════════════════════════════════════════════════
# Free platform: notion.so — sign up, create a public page,
# paste the template below for each project.
# Your portfolio URL becomes: notion.so/your-name
# ═══════════════════════════════════════════════════════════════


NOTION_PORTFOLIO_STRUCTURE = """
YOUR NOTION PORTFOLIO — PAGE HIERARCHY
───────────────────────────────────────
📂 KM Mokoena — Data & Policy Analyst   ← Public workspace root
  ├── 🏠 About Me
  ├── 📊 Project Portfolio
  │   ├── 01. OECD Economic Dashboard        ← this project
  │   ├── 02. NEXUS Chokepoint Engine
  │   ├── 03. Commodity Shock Propagation
  │   └── 04. [next project]
  ├── 🛠 Technical Skills
  └── 📬 Contact
"""

ABOUT_ME_PAGE = """
# KM Mokoena
## Data Analyst | Policy Research | Economic Intelligence

SQL Analyst at the Department of Trade, Industry and Competition (DTIC), South Africa.
Building analytical tools at the intersection of economics, data engineering, and policy.

**Core stack:** SQL · Python · Power BI · Excel · dbt · FastAPI · React · D3.js

**Focus areas:** Fiscal sustainability · Labour markets · Trade economics · 
                  Systemic risk · Critical infrastructure

📍 Johannesburg, South Africa
🔗 github.com/The-House-Of-Kgosi
📧 [your email]
🎓 PPE — UNISA (Expected 2027)

---

> "I build systems that answer questions that don't have dashboards yet."
"""

PROJECT_PAGE_TEMPLATE = """
# [PROJECT NAME]
### [One-line description]

[2-3 sentence summary of what the project does and why it matters.]

---

## 📌 Quick Facts

| Item | Detail |
|------|--------|
| **Status** | Complete / Active |
| **Stack** | Python · SQL · Excel · Power BI |
| **Data** | [Source] · [N] countries · [Years] |
| **GitHub** | [link] |
| **Live Demo** | [link if applicable] |

---

## 🎯 The Problem

[What gap does this fill? What question doesn't have a model yet?
1–2 paragraphs. Be specific about why this is hard.]

---

## 🏗 Architecture

[Diagram or description of the pipeline/stack]

```
[Data Source] → Python ETL → SQLite/PostgreSQL → SQL Transforms → Excel + Power BI
```

**Key components:**
- **ETL Pipeline** — [description]
- **SQL Library** — [N queries, what they do]
- **Excel Workbook** — [N sheets, techniques used]
- **Power BI Report** — [N pages, N DAX measures]

---

## 📊 Key Findings

[3–5 bullet points of actual analytical results from the data.
This is what separates a portfolio project from a tutorial project.]

- **[Finding 1]:** [Specific quantitative insight]
- **[Finding 2]:** [Specific quantitative insight]
- **[Finding 3]:** [Specific quantitative insight]

---

## 🧠 Technical Highlights

[What's technically impressive about this project?
Pick 3 things and explain them briefly.]

**1. [Technique]**
[1 sentence on what it is and why it matters]

**2. [Technique]**
[1 sentence]

**3. [Technique]**
[1 sentence]

---

## 📸 Screenshots

[Embed screenshots of your Excel workbook and Power BI report here.
Notion lets you paste images directly. Take screenshots of:
 - Scorecard sheet with conditional formatting
 - A chart from the Time Series sheet
 - Power BI executive overview page]

---

## 🔗 Links

- **GitHub Repository:** [URL]
- **Excel Workbook:** [attach file or Google Drive link]
- **Power BI Report:** [Power BI Service URL after publishing]
- **SQL Library:** [GitHub link to .sql file]

---

*Built by KM Mokoena · [Month Year]*
"""


# ═══════════════════════════════════════════════════════════════
# FILLED TEMPLATE — OECD ECONOMIC DASHBOARD
# Copy this into Notion for project 01
# ═══════════════════════════════════════════════════════════════

OECD_NOTION_PAGE = """
# OECD Economic Dashboard
### Multi-domain economic intelligence across 19 countries, 1990–2024

A complete analytical pipeline from World Bank data through to publication-ready 
dashboards — covering fiscal sustainability, labour markets, and trade exposure 
across the G7, BRICS-OECD members, and Southern African economies.

---

## 📌 Quick Facts

| Item | Detail |
|------|--------|
| **Status** | Complete |
| **Stack** | Python · SQLite · SQL · Excel (openpyxl) · Power BI |
| **Data** | World Bank WDI · 19 countries · 1990–2024 · 23 indicators |
| **Records** | 665 country-year observations · 18,620 indicator records |
| **GitHub** | github.com/The-House-Of-Kgosi/oecd-dashboard |

---

## 🎯 The Problem

Existing economic dashboards treat fiscal, labour, and trade indicators in isolation.
A country can look fiscally stable while its labour market is collapsing — or show 
strong trade numbers while its external debt is unsustainable. No single tool 
synthesises all three domains into a unified vulnerability picture.

This dashboard builds that synthesis: three composite indices (Fiscal Stress, Labour 
Health, External Vulnerability) that can be read together to identify countries under 
simultaneous multi-domain stress.

---

## 🏗 Architecture

```
World Bank API → Python ETL → SQLite (star schema)
                                    ↓
                          SQL transforms (15+ queries)
                                    ↓
                    ┌──────────────────────────────┐
                    │  Excel Workbook (8 sheets)   │
                    │  Power BI Report (6 pages)   │
                    └──────────────────────────────┘
```

**Pipeline layers (dbt-style):**
- **Staging** — raw landing, quality audit
- **Intermediate** — YoY changes, rolling averages, group benchmarks
- **Marts** — fiscal scorecard, labour dashboard, trade exposure
- **Advanced** — triple-domain matrix, GFC/COVID crisis analysis, productivity convergence

---

## 📊 Key Findings

- **Mozambique and Zimbabwe** score CRITICAL on the Fiscal Stress Index (0.91/1.0), 
  with interest payments consuming >30% of government revenue.

- **South Africa** carries simultaneous stress in two domains: Fiscal (FSI=0.69) 
  and Labour (LHS=0.33) — youth unemployment at 52%, 4× the G7 average.

- **G7 debt burden has doubled** since the GFC: average G7 debt/GDP rose from 72% 
  pre-2008 to 143% post-pandemic — the highest sustained level since WWII.

- **BRICS-OECD trade openness** grew faster than G7 in every post-GFC decade, 
  driven by Chile (exports 35% GDP) and Mexico (USMCA integration).

- **Lesotho** shows the highest remittance dependency in the dataset at >20% GDP — 
  a structural vulnerability invisible in standard fiscal or trade metrics.

---

## 🧠 Technical Highlights

**1. Triple-Domain Vulnerability Matrix (SQL)**
A single query that flags countries simultaneously stressed across fiscal, labour, 
and external domains using inline CASE WHEN logic across three composite indices — 
directly actionable for policy teams without additional processing.

**2. Composite Indices Built in SQLite Views**
All three indices are computed inline within the v_wide SQL view, meaning any 
downstream tool (Excel, Power BI, Python) gets pre-calculated composites without 
needing any additional transformation layer.

**3. 30 DAX Measures across 6 categories**
Power BI model includes time intelligence (3Y/5Y rolling averages), RANKX within 
and across groups, benchmark gap calculations vs G7 averages, and emoji-labelled 
classification measures for executive-ready display.

---

## 📸 Screenshots

[Add screenshots here in Notion — paste directly from clipboard]
Recommended shots:
  1. Scorecard sheet with G7/BRICS/SA colour-coded rows and conditional formatting
  2. Time Series sheet showing GDP Growth lines by group
  3. Power BI executive overview (once published)

---

## 🔗 Links

- **GitHub:** github.com/The-House-Of-Kgosi/oecd-dashboard
- **Excel Workbook:** [attach OECD_Economic_Dashboard.xlsx]
- **SQL Library:** [link to oecd_analytical_library.sql]
- **Power BI:** [publish and add link]

---

*KM Mokoena · DTIC SQL Analyst · 2025*
"""


NEXUS_NOTION_PAGE = """
# NEXUS — Critical Infrastructure Chokepoint Stress Engine
### First cross-domain cascade model: Physical × Digital × Financial × Biological

The first platform to model cascade failure propagation across all four global 
infrastructure domains simultaneously — validated against three historical events 
with mean F1=0.70.

---

## 📌 Quick Facts

| Item | Detail |
|------|--------|
| **Status** | Complete (v2.0) |
| **Stack** | Python · FastAPI · NetworkX · React · D3.js · TypeScript |
| **Coverage** | 44 chokepoints · 66 dependency edges · 4 domains |
| **Validated** | Suez 2021 · SWIFT 2022 · Red Sea 2024 · Mean F1=0.70 |
| **GitHub** | github.com/The-House-Of-Kgosi/nexus |

---

## 🎯 The Problem

Economists model trade routes. Security researchers model cyber infrastructure. 
Financial regulators model clearing houses. Nobody has modelled how a failure in 
one domain cascades into the others at civilisational scale.

NEXUS fills this gap: 44 chokepoints across Physical, Digital, Financial, and 
Biological infrastructure, connected by 66 empirically-calibrated dependency edges, 
with three analytical modes for three distinct audiences.

---

## 📊 Key Findings

- **SWIFT failure** cascades to $17.7T GDP at risk across 13 nodes — including 
  antibiotic supply chains (via payment system collapse) 540 days later.

- **Taiwan Semiconductor + Atlantic Cable dual failure** creates $32.5T at risk —
  $8.5T above the sum of individual failures (Watts resonance compounding).

- **GPS/GNSS** is the most underappreciated chokepoint: #3 globally by PageRank 
  centrality, underpinning financial timestamping, cold chain logistics, and 
  maritime routing simultaneously.

- **Optimal decay parameter = 0.40** (grid-searched against historical data). 
  Red Sea 2024 scenario: F1=0.89, recall=1.00.

---

## 🧠 Technical Highlights

**1. PageRank-Based Structural Ranking**
Ranking computed purely from network topology (PageRank + Betweenness + Eigenvector 
centrality) — no pre-assigned criticality scores. The network determines importance.

**2. Temporal Cascade with Domain Speed Matrix**
Financial failures propagate in minutes; biological cascades take weeks. A 16×16 
domain-speed matrix governs propagation delays and peak timing across all edges.

**3. Historical Validation with Auto-Calibration**
Three documented historical cascades (Suez 2021, SWIFT 2022, Red Sea 2024) used 
to grid-search the optimal decay parameter and produce precision/recall/F1 scores.

---

*KM Mokoena · DTIC SQL Analyst · 2025*
"""


SKILLS_PAGE = """
# Technical Skills

## Data Engineering
| Tool | Level | Evidence |
|------|-------|---------|
| SQL (PostgreSQL, SQLite) | Advanced | dbt-style pipelines, window functions, CTEs, analytical marts |
| Python | Advanced | FastAPI, pandas, NetworkX, openpyxl, ETL pipelines |
| dbt | Intermediate | Staging → intermediate → mart layer architecture |
| ETL Design | Advanced | World Bank API, REST extractors, star schema design |

## Analytics & Visualisation
| Tool | Level | Evidence |
|------|-------|---------|
| Power BI | Advanced | 30+ DAX measures, RANKX, time intelligence, 6-page reports |
| Excel | Advanced | Power Query M, conditional formatting, embedded charts, Tables |
| D3.js | Intermediate | Force graphs, choropleth maps, network visualisation |

## Software Development
| Tool | Level | Evidence |
|------|-------|---------|
| Python (FastAPI) | Intermediate | REST APIs, Pydantic models, CORS |
| React + TypeScript | Intermediate | Multi-view dashboards, D3 integration |
| Git / GitHub | Intermediate | Version control, portfolio projects |

## Domain Knowledge
- Fiscal & debt sustainability analysis
- Labour market economics (ILO indicators)
- Trade economics and external sector analysis
- Systemic risk and critical infrastructure
- South African economic policy context (DTIC)
"""


if __name__ == "__main__":
    print("NOTION PORTFOLIO GUIDE")
    print("======================")
    print()
    print("1. Go to notion.so and sign up for free")
    print("2. Create a new page: 'KM Mokoena — Portfolio'")
    print("3. Enable 'Share to web' (top right → Share → toggle on)")
    print("4. Use OECD_NOTION_PAGE text for the OECD project page")
    print("5. Use NEXUS_NOTION_PAGE text for NEXUS")
    print("6. Repeat TEMPLATE for each future project")
    print()
    print("Your portfolio URL will be: notion.so/your-workspace/km-mokoena")
    print("Paste this URL on your CV under 'Portfolio' or 'Projects'")
    print()
    print("Tips:")
    print("  - Take screenshots of your Excel and Power BI outputs and embed them")
    print("  - Add your GitHub link to every project page")
    print("  - Keep 'Key Findings' section updated — this is what recruiters read")
    print("  - Gamma.app can turn your Notion page into a slide deck in one click")
