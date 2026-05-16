# OECD Economic Dashboard — Power BI Schema & DAX Library
# ═══════════════════════════════════════════════════════════════
# This file documents the complete Power BI data model, all DAX
# measures, and the step-by-step setup guide.
# ═══════════════════════════════════════════════════════════════


# ─────────────────────────────────────────────────────────────
# 1. DATA MODEL — Table and Relationship Structure
# ─────────────────────────────────────────────────────────────

DATA_MODEL = """
TABLES (load from pipeline/data/processed/):
  fct_wide          ← wide.csv         (fact table: country × year × all indicators)
  dim_country       ← countries_meta.csv
  dim_indicator     ← indicators_meta.csv
  dim_year          ← generated in Power Query

RELATIONSHIPS:
  fct_wide[country_iso3]  → dim_country[country_iso3]   (Many:1, Active)
  fct_wide[year]          → dim_year[year]               (Many:1, Active)

MARK AS DATE TABLE: dim_year (year column as integer key)
"""

# ─────────────────────────────────────────────────────────────
# 2. POWER QUERY M — Data Loading & Transformation
# ─────────────────────────────────────────────────────────────

POWER_QUERY_WIDE = """
// fct_wide — Master fact table
let
    Source = Csv.Document(
        File.Contents("pipeline/data/processed/wide.csv"),
        [Delimiter=",", Columns=39, Encoding=65001, QuoteStyle=QuoteStyle.None]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(Promoted, {
        {"country_iso3",                  type text},
        {"country_name",                  type text},
        {"country_group",                 type text},
        {"region",                        type text},
        {"income_level",                  type text},
        {"is_g7",                         Int64.Type},
        {"is_brics_oecd",                 Int64.Type},
        {"is_southern_africa",            Int64.Type},
        {"year",                          Int64.Type},
        {"decade",                        Int64.Type},
        {"period",                        type text},
        {"is_crisis_year",                Int64.Type},
        {"fiscal_balance_pct_gdp",        type number},
        {"govt_debt_pct_gdp",             type number},
        {"govt_expenditure_pct_gdp",      type number},
        {"govt_revenue_pct_gdp",          type number},
        {"interest_pct_revenue",          type number},
        {"gdp_per_capita_usd",            type number},
        {"gdp_growth_pct",                type number},
        {"inflation_cpi_pct",             type number},
        {"unemployment_rate_pct",         type number},
        {"youth_unemployment_pct",        type number},
        {"labour_force_participation_pct",type number},
        {"female_labour_participation_pct",type number},
        {"labour_productivity_usd",       type number},
        {"vulnerable_employment_pct",     type number},
        {"current_account_pct_gdp",       type number},
        {"trade_balance_pct_gdp",         type number},
        {"exports_pct_gdp",               type number},
        {"imports_pct_gdp",               type number},
        {"trade_openness_pct_gdp",        type number},
        {"fdi_inflows_pct_gdp",           type number},
        {"external_debt_pct_gni",         type number},
        {"remittances_pct_gdp",           type number},
        {"fiscal_stress_index",           type number},
        {"labour_health_score",           type number},
        {"external_vulnerability_index",  type number},
        {"youth_unemp_premium",           type number},
        {"gender_participation_gap",      type number}
    })
in
    TypedTable
"""

POWER_QUERY_DIM_YEAR = """
// dim_year — Date dimension
let
    YearList   = {1990..2024},
    YearTable  = Table.FromList(YearList, Splitter.SplitByNothing()),
    Renamed    = Table.RenameColumns(YearTable, {{"Column1", "year"}}),
    Typed      = Table.TransformColumnTypes(Renamed, {{"year", Int64.Type}}),
    AddDecade  = Table.AddColumn(Typed, "decade",
                    each Number.IntegerDivide([year], 10) * 10, Int64.Type),
    AddPeriod  = Table.AddColumn(AddDecade, "period", each
                    if [year] < 2000 then "pre-2000"
                    else if [year] < 2007 then "pre-GFC"
                    else if [year] <= 2009 then "GFC"
                    else if [year] < 2020 then "recovery"
                    else if [year] <= 2021 then "pandemic"
                    else "post-pandemic", type text),
    AddCrisis  = Table.AddColumn(AddPeriod, "is_crisis_year", each
                    if List.Contains({2001,2002,2008,2009,2020,2021}, [year])
                    then 1 else 0, Int64.Type)
in
    AddCrisis
"""

# ─────────────────────────────────────────────────────────────
# 3. DAX MEASURES — Complete Library
# ─────────────────────────────────────────────────────────────

DAX_MEASURES = {

    # ── CORE KPI MEASURES ─────────────────────────────────────

    "Avg GDP Growth %": """
CALCULATE(
    AVERAGEX(
        FILTER(fct_wide, NOT ISBLANK(fct_wide[gdp_growth_pct])),
        fct_wide[gdp_growth_pct]
    )
)""",

    "Avg Unemployment %": """
CALCULATE(
    AVERAGEX(
        FILTER(fct_wide, NOT ISBLANK(fct_wide[unemployment_rate_pct])),
        fct_wide[unemployment_rate_pct]
    )
)""",

    "Avg Govt Debt % GDP": """
CALCULATE(
    AVERAGEX(
        FILTER(fct_wide, NOT ISBLANK(fct_wide[govt_debt_pct_gdp])),
        fct_wide[govt_debt_pct_gdp]
    )
)""",

    "Avg Fiscal Balance % GDP": """
CALCULATE(
    AVERAGEX(
        FILTER(fct_wide, NOT ISBLANK(fct_wide[fiscal_balance_pct_gdp])),
        fct_wide[fiscal_balance_pct_gdp]
    )
)""",

    "Avg Trade Openness % GDP": """
CALCULATE(
    AVERAGEX(
        FILTER(fct_wide, NOT ISBLANK(fct_wide[trade_openness_pct_gdp])),
        fct_wide[trade_openness_pct_gdp]
    )
)""",

    "Avg Current Account % GDP": """
CALCULATE(
    AVERAGEX(
        FILTER(fct_wide, NOT ISBLANK(fct_wide[current_account_pct_gdp])),
        fct_wide[current_account_pct_gdp]
    )
)""",

    # ── COMPOSITE INDEX MEASURES ───────────────────────────────

    "Avg Fiscal Stress Index": """
CALCULATE(
    AVERAGEX(
        FILTER(fct_wide, NOT ISBLANK(fct_wide[fiscal_stress_index])),
        fct_wide[fiscal_stress_index]
    )
)""",

    "Avg Labour Health Score": """
CALCULATE(
    AVERAGEX(
        FILTER(fct_wide, NOT ISBLANK(fct_wide[labour_health_score])),
        fct_wide[labour_health_score]
    )
)""",

    "Avg External Vulnerability": """
CALCULATE(
    AVERAGEX(
        FILTER(fct_wide, NOT ISBLANK(fct_wide[external_vulnerability_index])),
        fct_wide[external_vulnerability_index]
    )
)""",

    # ── TIME INTELLIGENCE ──────────────────────────────────────

    "GDP Growth YoY Change pp": """
VAR CurrentYear =
    CALCULATE([Avg GDP Growth %])
VAR PriorYear =
    CALCULATE(
        [Avg GDP Growth %],
        FILTER(ALL(dim_year), dim_year[year] = MAX(dim_year[year]) - 1)
    )
RETURN
    IF(NOT ISBLANK(PriorYear), CurrentYear - PriorYear, BLANK())
""",

    "Debt Change vs Prior Year pp": """
VAR CurrentDebt =
    CALCULATE([Avg Govt Debt % GDP])
VAR PriorDebt =
    CALCULATE(
        [Avg Govt Debt % GDP],
        FILTER(ALL(dim_year), dim_year[year] = MAX(dim_year[year]) - 1)
    )
RETURN
    IF(NOT ISBLANK(PriorDebt), CurrentDebt - PriorDebt, BLANK())
""",

    "Unemployment 3Y Rolling Avg": """
AVERAGEX(
    FILTER(
        ALL(dim_year),
        dim_year[year] >= MAX(dim_year[year]) - 2
        && dim_year[year] <= MAX(dim_year[year])
    ),
    CALCULATE([Avg Unemployment %])
)
""",

    "GDP Growth 5Y Rolling Avg": """
AVERAGEX(
    FILTER(
        ALL(dim_year),
        dim_year[year] >= MAX(dim_year[year]) - 4
        && dim_year[year] <= MAX(dim_year[year])
    ),
    CALCULATE([Avg GDP Growth %])
)
""",

    # ── RANKING MEASURES ──────────────────────────────────────

    "Fiscal Stress Rank (Global)": """
RANKX(
    ALL(dim_country[country_name]),
    CALCULATE([Avg Fiscal Stress Index]),
    ,
    DESC,
    DENSE
)
""",

    "Labour Health Rank (Global)": """
RANKX(
    ALL(dim_country[country_name]),
    CALCULATE([Avg Labour Health Score]),
    ,
    ASC,
    DENSE
)
""",

    "Unemployment Rank (Group)": """
RANKX(
    ALLSELECTED(dim_country[country_name]),
    CALCULATE([Avg Unemployment %]),
    ,
    DESC,
    DENSE
)
""",

    # ── BENCHMARK COMPARISONS ─────────────────────────────────

    "G7 Avg Unemployment": """
CALCULATE(
    [Avg Unemployment %],
    FILTER(ALL(dim_country), dim_country[is_g7] = 1)
)
""",

    "G7 Avg Debt % GDP": """
CALCULATE(
    [Avg Govt Debt % GDP],
    FILTER(ALL(dim_country), dim_country[is_g7] = 1)
)
""",

    "Unemployment Gap vs G7": """
[Avg Unemployment %] - [G7 Avg Unemployment]
""",

    "Debt Gap vs G7 Avg": """
[Avg Govt Debt % GDP] - [G7 Avg Debt % GDP]
""",

    "SA Avg Unemployment": """
CALCULATE(
    [Avg Unemployment %],
    FILTER(ALL(dim_country), dim_country[is_southern_africa] = 1)
)
""",

    # ── CONDITIONAL / CLASSIFICATION ─────────────────────────

    "Fiscal Rating": """
VAR FSI = [Avg Fiscal Stress Index]
RETURN
    SWITCH(
        TRUE(),
        ISBLANK(FSI),           "No Data",
        FSI < 0.20,             "✅ Sustainable",
        FSI < 0.40,             "🟡 Moderate",
        FSI < 0.65,             "🟠 Elevated",
        "🔴 Critical"
    )
""",

    "Labour Market Rating": """
VAR LHS = [Avg Labour Health Score]
RETURN
    SWITCH(
        TRUE(),
        ISBLANK(LHS),           "No Data",
        LHS > 0.75,             "✅ Strong",
        LHS > 0.55,             "🟡 Moderate",
        LHS > 0.35,             "🟠 Weak",
        "🔴 Distressed"
    )
""",

    "External Risk Rating": """
VAR EVI = [Avg External Vulnerability]
RETURN
    SWITCH(
        TRUE(),
        ISBLANK(EVI),           "No Data",
        EVI < 0.20,             "✅ Low Risk",
        EVI < 0.40,             "🟡 Moderate",
        EVI < 0.65,             "🟠 High Risk",
        "🔴 Very High"
    )
""",

    "Domains Under Stress": """
VAR FiscalStressed   = IF([Avg Fiscal Stress Index]          > 0.5,  1, 0)
VAR LabourDistressed = IF([Avg Labour Health Score]          < 0.45, 1, 0)
VAR ExternalExposed  = IF([Avg External Vulnerability]       > 0.5,  1, 0)
RETURN
    FiscalStressed + LabourDistressed + ExternalExposed
""",

    "Vulnerability Alert": """
VAR N = [Domains Under Stress]
RETURN
    SWITCH(
        N,
        3, "🔴 TRIPLE STRESS",
        2, "🟡 DUAL STRESS",
        1, "🟢 SINGLE DOMAIN",
        "✅ RESILIENT"
    )
""",

    # ── CRISIS ANALYSIS ───────────────────────────────────────

    "Countries in Fiscal Stress": """
CALCULATE(
    DISTINCTCOUNT(fct_wide[country_iso3]),
    FILTER(fct_wide, fct_wide[fiscal_stress_index] > 0.5)
)
""",

    "GFC Impact — GDP Growth Drop": """
VAR PreGFC =
    CALCULATE(
        [Avg GDP Growth %],
        FILTER(ALL(dim_year), dim_year[year] >= 2003 && dim_year[year] <= 2007)
    )
VAR GFCTrough =
    CALCULATE(
        [Avg GDP Growth %],
        FILTER(ALL(dim_year), dim_year[year] = 2009)
    )
RETURN
    IF(NOT ISBLANK(PreGFC) && NOT ISBLANK(GFCTrough),
       GFCTrough - PreGFC,
       BLANK()
    )
""",

    "COVID Fiscal Hit pp": """
VAR Pre2019 =
    CALCULATE(
        [Avg Fiscal Balance % GDP],
        FILTER(ALL(dim_year), dim_year[year] = 2019)
    )
VAR During2020 =
    CALCULATE(
        [Avg Fiscal Balance % GDP],
        FILTER(ALL(dim_year), dim_year[year] = 2020)
    )
RETURN
    IF(NOT ISBLANK(Pre2019) && NOT ISBLANK(During2020),
       During2020 - Pre2019,
       BLANK()
    )
""",

    # ── DYNAMIC TITLE MEASURE ─────────────────────────────────

    "Dashboard Title": """
"OECD Economic Dashboard | "
    & MIN(dim_year[year]) & "–" & MAX(dim_year[year])
    & " | " & COUNTROWS(VALUES(dim_country[country_name])) & " Countries"
""",

}

# ─────────────────────────────────────────────────────────────
# 4. REPORT PAGES — Recommended Layout
# ─────────────────────────────────────────────────────────────

REPORT_PAGES = """
PAGE 1 — Executive Overview
  Visuals:
    - KPI cards: Avg GDP Growth | Avg Unemployment | Avg Debt/GDP | Avg Fiscal Stress
    - Slicer: Year (slider), Country Group, Region
    - Bar chart: Fiscal Stress Index by Country (sorted DESC)
    - Treemap: Unemployment by Country, sized by GDP/capita
    - Line chart: GDP Growth over time by Group (G7 / BRICS-OECD / SA)
    - Map: Countries coloured by Vulnerability Alert status

PAGE 2 — Fiscal Sustainability
  Visuals:
    - Scatter: Debt/GDP (x) vs Fiscal Balance (y) — colour by Group, size by GDP/capita
    - Line: Govt Debt % GDP over time — top 5 most stressed countries
    - Bar: Interest Burden (% Revenue) — all countries, latest year
    - KPI: Countries in Fiscal Stress | Average Interest Burden
    - Table: Fiscal Scorecard with Fiscal Rating column (conditional formatting)
    - Waterfall: COVID Fiscal Hit (2019 → 2020 → 2022) by Country

PAGE 3 — Labour Markets
  Visuals:
    - Scatter: Unemployment (x) vs Labour Health Score (y) — colour by Group
    - Bar: Youth Unemployment Premium — all countries
    - Line: Unemployment Rate by Group over time
    - Clustered bar: Female LFP vs Overall LFP (gender gap visible)
    - KPI: Avg Youth Unemployment | Avg Gender Gap | Avg Labour Health
    - Table: Labour Market Rating by country

PAGE 4 — Trade & External Position
  Visuals:
    - Bar: Current Account Balance by country — latest year (surplus/deficit waterfall)
    - Line: Trade Openness trend by Group
    - Scatter: External Debt (x) vs FDI Inflows (y)
    - KPI: Avg Current Account | Avg Trade Openness | Avg External Vulnerability
    - Map: External Risk Rating by country
    - Table: External position with Export/Import ratio

PAGE 5 — South Africa Deep Dive
  Visuals:
    - Line: All three composite indices over time (SA vs G7 avg)
    - KPI cards: SA vs G7 avg for each key indicator
    - Bar: SA unemployment vs regional peers (Southern Africa group)
    - Line: SA debt trajectory vs peer average
    - Radar chart: SA performance across 6 dimensions

PAGE 6 — Crisis Comparison
  Visuals:
    - Grouped bar: GFC growth impact by Country Group
    - Line: Debt trajectory before/during/after GFC and COVID
    - Waterfall: COVID fiscal deterioration 2019→2020→2022
    - Scatter: Crisis resilience — GFC shock (x) vs recovery speed (y)
"""

# ─────────────────────────────────────────────────────────────
# 5. SETUP GUIDE
# ─────────────────────────────────────────────────────────────

SETUP_GUIDE = """
POWER BI SETUP — STEP BY STEP
══════════════════════════════

STEP 1: Connect Data
  1. Open Power BI Desktop
  2. Get Data → Text/CSV
  3. Navigate to: pipeline/data/processed/wide.csv
  4. Load → Transform Data
  5. Apply the M code from POWER_QUERY_WIDE above
  6. Repeat for countries_meta.csv → rename table to dim_country
  7. Create dim_year table using POWER_QUERY_DIM_YEAR M code

STEP 2: Create Relationships (Model View)
  fct_wide[country_iso3] → dim_country[country_iso3]  (Many:1)
  fct_wide[year]         → dim_year[year]              (Many:1)

STEP 3: Create Measures
  1. Select fct_wide table
  2. New Measure for each DAX measure above
  3. Organise measures into folders:
     - [KPI] — core averages
     - [Time Intelligence] — YoY, rolling
     - [Rankings] — rank measures
     - [Benchmarks] — G7/SA comparisons
     - [Classifications] — rating labels
     - [Crisis] — GFC/COVID measures

STEP 4: Build Report Pages (see REPORT_PAGES above)

STEP 5: Formatting
  Theme colours:
    Primary:   #1B2A4A (Navy)
    Accent:    #C9A84C (Gold)
    G7:        #2B6CB0 (Blue)
    BRICS:     #DD6B20 (Amber)
    S.Africa:  #276749 (Green)
    Alert:     #E53E3E (Red)

STEP 6: Publish (optional)
  File → Publish → Power BI Service
  Share link for portfolio / resume
"""

if __name__ == "__main__":
    print("OECD Dashboard — Power BI Schema & DAX Library")
    print(f"DAX Measures defined: {len(DAX_MEASURES)}")
    print(f"Report pages:         6")
    print()
    print("Measures by category:")
    cats = {
        "KPI":              [k for k in DAX_MEASURES if "Avg" in k],
        "Time Intelligence":[k for k in DAX_MEASURES if any(x in k for x in ["YoY","Rolling","5Y","3Y"])],
        "Rankings":         [k for k in DAX_MEASURES if "Rank" in k],
        "Benchmarks":       [k for k in DAX_MEASURES if any(x in k for x in ["G7","SA","Gap"])],
        "Classifications":  [k for k in DAX_MEASURES if any(x in k for x in ["Rating","Stress","Alert","Domains"])],
        "Crisis":           [k for k in DAX_MEASURES if any(x in k for x in ["GFC","COVID","Crisis"])],
    }
    for cat, measures in cats.items():
        print(f"  {cat:20} {len(measures):2} measures")
