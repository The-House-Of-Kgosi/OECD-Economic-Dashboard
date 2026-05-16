"""
OECD Economic Dashboard — Master Pipeline Runner
Run this once to rebuild everything from scratch.

Usage:
    python run_pipeline.py              # use cached data
    python run_pipeline.py --refresh    # re-fetch from World Bank API
    python run_pipeline.py --excel-only # rebuild Excel workbook only
"""

import sys
import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).parent


def banner(msg):
    print(f"\n{'━'*55}")
    print(f"  {msg}")
    print(f"{'━'*55}")


def step_data(force_refresh=False):
    banner("STEP 1 — DATA EXTRACTION")
    raw_path = ROOT / "pipeline" / "data" / "raw" / "wb_wide.csv"

    if raw_path.exists() and not force_refresh:
        print(f"✓ Cached data found at {raw_path}")
        print("  (pass --refresh to re-fetch from World Bank API)")
        return

    # Try World Bank API first
    try:
        from pipeline.extractors.wb_extractor import extract_all, build_wide_table
        raw = extract_all(force_refresh=True)
        if not raw.empty:
            wide = build_wide_table(raw)
            wide.to_csv(raw_path, index=False)
            raw.to_csv(ROOT / "pipeline" / "data" / "raw" / "wb_raw_all.csv", index=False)
            print(f"✓ World Bank API: {len(raw):,} records extracted")
            return
    except Exception as e:
        print(f"  World Bank API unavailable ({e}) — using synthetic data")

    # Fall back to synthetic
    from pipeline.extractors.synthetic_data import generate_all
    (ROOT / "pipeline" / "data" / "raw").mkdir(parents=True, exist_ok=True)
    wide, long = generate_all()
    wide.to_csv(raw_path, index=False)
    long.to_csv(ROOT / "pipeline" / "data" / "raw" / "wb_raw_all.csv", index=False)
    print(f"✓ Synthetic data: {len(wide):,} rows, {wide['country_iso3'].nunique()} countries")


def step_database():
    banner("STEP 2 — DATABASE BUILD")

    DB   = ROOT / "pipeline" / "data" / "oecd_dashboard.db"
    PROC = ROOT / "pipeline" / "data" / "processed"
    PROC.mkdir(parents=True, exist_ok=True)

    from pipeline.extractors.synthetic_data import generate_all, COUNTRIES
    from pipeline.loaders.db_loader import get_connection, create_schema, load_dimensions, build_processed_views

    wide, _ = generate_all()

    conn = get_connection()
    create_schema(conn)
    load_dimensions(conn)

    # Load facts
    conn.execute("DELETE FROM fact_indicators")
    indicators = [
        "gdp_per_capita_usd","gdp_growth_pct","inflation_cpi_pct",
        "general_govt_balance_pct_gdp","govt_debt_pct_gdp",
        "govt_revenue_pct_gdp","govt_expenditure_pct_gdp",
        "interest_payments_pct_revenue","unemployment_rate_pct",
        "youth_unemployment_pct","labour_force_participation_pct",
        "female_labour_participation_pct","gdp_per_person_employed_usd",
        "vulnerable_employment_pct","wage_salary_workers_pct",
        "current_account_pct_gdp","trade_balance_pct_gdp",
        "exports_pct_gdp","imports_pct_gdp","trade_openness_pct_gdp",
        "fdi_inflows_pct_gdp","external_debt_pct_gni","remittances_pct_gdp",
    ]
    for _, row in wide.iterrows():
        for ind_id in indicators:
            val = row.get(ind_id)
            if pd.notna(val):
                conn.execute(
                    "INSERT OR IGNORE INTO fact_indicators (country_iso3, year, indicator_id, value) VALUES (?,?,?,?)",
                    (row["country_iso3"], int(row["year"]), ind_id, float(val))
                )
    conn.commit()

    # Rebuild v_wide with composite indices
    conn.executescript("""
    DROP VIEW IF EXISTS v_wide;
    CREATE VIEW v_wide AS
    SELECT
        f.country_iso3, c.country_name, c.country_group, c.region, c.income_level,
        c.is_g7, c.is_brics_oecd, c.is_southern_africa,
        f.year, dy.decade, dy.period, dy.is_crisis_year,
        MAX(CASE WHEN f.indicator_id='general_govt_balance_pct_gdp'      THEN f.value END) AS fiscal_balance_pct_gdp,
        MAX(CASE WHEN f.indicator_id='govt_debt_pct_gdp'                 THEN f.value END) AS govt_debt_pct_gdp,
        MAX(CASE WHEN f.indicator_id='govt_expenditure_pct_gdp'          THEN f.value END) AS govt_expenditure_pct_gdp,
        MAX(CASE WHEN f.indicator_id='govt_revenue_pct_gdp'              THEN f.value END) AS govt_revenue_pct_gdp,
        MAX(CASE WHEN f.indicator_id='interest_payments_pct_revenue'     THEN f.value END) AS interest_pct_revenue,
        MAX(CASE WHEN f.indicator_id='gdp_per_capita_usd'                THEN f.value END) AS gdp_per_capita_usd,
        MAX(CASE WHEN f.indicator_id='gdp_growth_pct'                    THEN f.value END) AS gdp_growth_pct,
        MAX(CASE WHEN f.indicator_id='inflation_cpi_pct'                 THEN f.value END) AS inflation_cpi_pct,
        MAX(CASE WHEN f.indicator_id='unemployment_rate_pct'             THEN f.value END) AS unemployment_rate_pct,
        MAX(CASE WHEN f.indicator_id='youth_unemployment_pct'            THEN f.value END) AS youth_unemployment_pct,
        MAX(CASE WHEN f.indicator_id='labour_force_participation_pct'    THEN f.value END) AS labour_force_participation_pct,
        MAX(CASE WHEN f.indicator_id='female_labour_participation_pct'   THEN f.value END) AS female_labour_participation_pct,
        MAX(CASE WHEN f.indicator_id='gdp_per_person_employed_usd'       THEN f.value END) AS labour_productivity_usd,
        MAX(CASE WHEN f.indicator_id='vulnerable_employment_pct'         THEN f.value END) AS vulnerable_employment_pct,
        MAX(CASE WHEN f.indicator_id='current_account_pct_gdp'           THEN f.value END) AS current_account_pct_gdp,
        MAX(CASE WHEN f.indicator_id='trade_balance_pct_gdp'             THEN f.value END) AS trade_balance_pct_gdp,
        MAX(CASE WHEN f.indicator_id='exports_pct_gdp'                   THEN f.value END) AS exports_pct_gdp,
        MAX(CASE WHEN f.indicator_id='imports_pct_gdp'                   THEN f.value END) AS imports_pct_gdp,
        MAX(CASE WHEN f.indicator_id='trade_openness_pct_gdp'            THEN f.value END) AS trade_openness_pct_gdp,
        MAX(CASE WHEN f.indicator_id='fdi_inflows_pct_gdp'               THEN f.value END) AS fdi_inflows_pct_gdp,
        MAX(CASE WHEN f.indicator_id='external_debt_pct_gni'             THEN f.value END) AS external_debt_pct_gni,
        MAX(CASE WHEN f.indicator_id='remittances_pct_gdp'               THEN f.value END) AS remittances_pct_gdp,
        ROUND(
            (CASE WHEN MAX(CASE WHEN f.indicator_id='govt_debt_pct_gdp' THEN f.value END) IS NULL THEN 0
                  WHEN MAX(CASE WHEN f.indicator_id='govt_debt_pct_gdp' THEN f.value END)>150 THEN 1.0
                  ELSE MAX(CASE WHEN f.indicator_id='govt_debt_pct_gdp' THEN f.value END)/150.0 END*0.40)+
            (CASE WHEN MAX(CASE WHEN f.indicator_id='general_govt_balance_pct_gdp' THEN f.value END) IS NULL THEN 0
                  WHEN MAX(CASE WHEN f.indicator_id='general_govt_balance_pct_gdp' THEN f.value END)<-10 THEN 1.0
                  ELSE ABS(MIN(MAX(CASE WHEN f.indicator_id='general_govt_balance_pct_gdp' THEN f.value END),0))/10.0 END*0.35)+
            (CASE WHEN MAX(CASE WHEN f.indicator_id='interest_payments_pct_revenue' THEN f.value END) IS NULL THEN 0
                  WHEN MAX(CASE WHEN f.indicator_id='interest_payments_pct_revenue' THEN f.value END)>25 THEN 1.0
                  ELSE MAX(CASE WHEN f.indicator_id='interest_payments_pct_revenue' THEN f.value END)/25.0 END*0.25)
        ,3) AS fiscal_stress_index,
        ROUND(
            (CASE WHEN MAX(CASE WHEN f.indicator_id='unemployment_rate_pct' THEN f.value END) IS NULL THEN 0.5
                  WHEN MAX(CASE WHEN f.indicator_id='unemployment_rate_pct' THEN f.value END)>25 THEN 0
                  ELSE 1-MAX(CASE WHEN f.indicator_id='unemployment_rate_pct' THEN f.value END)/25.0 END*0.30)+
            (CASE WHEN MAX(CASE WHEN f.indicator_id='labour_force_participation_pct' THEN f.value END) IS NULL THEN 0.5
                  ELSE MAX(CASE WHEN f.indicator_id='labour_force_participation_pct' THEN f.value END)/100.0 END*0.25)+
            (CASE WHEN MAX(CASE WHEN f.indicator_id='vulnerable_employment_pct' THEN f.value END) IS NULL THEN 0.5
                  WHEN MAX(CASE WHEN f.indicator_id='vulnerable_employment_pct' THEN f.value END)>80 THEN 0
                  ELSE 1-MAX(CASE WHEN f.indicator_id='vulnerable_employment_pct' THEN f.value END)/80.0 END*0.25)+
            (CASE WHEN MAX(CASE WHEN f.indicator_id='youth_unemployment_pct' THEN f.value END) IS NULL THEN 0.5
                  WHEN MAX(CASE WHEN f.indicator_id='youth_unemployment_pct' THEN f.value END)>50 THEN 0
                  ELSE 1-MAX(CASE WHEN f.indicator_id='youth_unemployment_pct' THEN f.value END)/50.0 END*0.20)
        ,3) AS labour_health_score,
        ROUND(
            (CASE WHEN MAX(CASE WHEN f.indicator_id='current_account_pct_gdp' THEN f.value END) IS NULL THEN 0.5
                  WHEN MAX(CASE WHEN f.indicator_id='current_account_pct_gdp' THEN f.value END)<-10 THEN 1
                  ELSE ABS(MIN(MAX(CASE WHEN f.indicator_id='current_account_pct_gdp' THEN f.value END),0))/10.0 END*0.40)+
            (CASE WHEN MAX(CASE WHEN f.indicator_id='external_debt_pct_gni' THEN f.value END) IS NULL THEN 0.5
                  WHEN MAX(CASE WHEN f.indicator_id='external_debt_pct_gni' THEN f.value END)>200 THEN 1
                  ELSE MAX(CASE WHEN f.indicator_id='external_debt_pct_gni' THEN f.value END)/200.0 END*0.35)+
            (CASE WHEN MAX(CASE WHEN f.indicator_id='fdi_inflows_pct_gdp' THEN f.value END) IS NULL THEN 0.25
                  WHEN MAX(CASE WHEN f.indicator_id='fdi_inflows_pct_gdp' THEN f.value END)<0 THEN 0.25
                  ELSE 0 END*0.25)
        ,3) AS external_vulnerability_index,
        ROUND(CASE WHEN MAX(CASE WHEN f.indicator_id='unemployment_rate_pct' THEN f.value END)>0
               THEN MAX(CASE WHEN f.indicator_id='youth_unemployment_pct' THEN f.value END)/
                    MAX(CASE WHEN f.indicator_id='unemployment_rate_pct' THEN f.value END)
               ELSE NULL END,2) AS youth_unemp_premium,
        ROUND(MAX(CASE WHEN f.indicator_id='labour_force_participation_pct' THEN f.value END)-
              MAX(CASE WHEN f.indicator_id='female_labour_participation_pct' THEN f.value END),2) AS gender_participation_gap
    FROM fact_indicators f
    JOIN dim_country c ON f.country_iso3=c.country_iso3
    JOIN dim_year dy ON f.year=dy.year
    GROUP BY f.country_iso3, f.year;
    """)
    conn.commit()

    # Export CSVs
    for name, q in {
        "wide":           "SELECT * FROM v_wide ORDER BY country_iso3, year",
        "fiscal_stress":  "SELECT * FROM v_fiscal_stress ORDER BY year DESC, fiscal_stress_index DESC",
        "labour_health":  "SELECT * FROM v_labour_health ORDER BY year DESC, labour_health_score DESC",
        "trade_exposure": "SELECT * FROM v_trade_exposure ORDER BY year DESC",
        "countries_meta": "SELECT * FROM dim_country",
        "indicators_meta":"SELECT * FROM dim_indicator",
    }.items():
        try:
            df = pd.read_sql(q, conn)
            df.to_csv(PROC / f"{name}.csv", index=False)
            print(f"  ✓ {name}.csv — {len(df):,} rows")
        except Exception as e:
            print(f"  ⚠ {name}: {e}")

    cnt = conn.execute("SELECT COUNT(*) FROM fact_indicators").fetchone()[0]
    print(f"✓ Database: {cnt:,} fact records")
    conn.close()


def step_excel():
    banner("STEP 3 — EXCEL WORKBOOK")
    sys.path.insert(0, str(ROOT))
    from excel.build_workbook import build_workbook
    path = build_workbook()
    size = Path(path).stat().st_size / 1024
    print(f"✓ Excel: {path.name} ({size:.0f} KB)")


def step_powerbi():
    banner("STEP 4 — POWER BI SCHEMA")
    from powerbi.powerbi_schema_and_dax import DAX_MEASURES, REPORT_PAGES
    print(f"✓ DAX measures: {len(DAX_MEASURES)}")
    print(f"✓ Schema file: powerbi/powerbi_schema_and_dax.py")
    print("  Open Power BI Desktop → follow SETUP_GUIDE in that file")


def step_portfolio():
    banner("STEP 5 — PORTFOLIO GUIDE")
    print("✓ Notion template: docs/notion_portfolio_guide.py")
    print("  → notion.so (free) — paste OECD_NOTION_PAGE and NEXUS_NOTION_PAGE")
    print("  → Add screenshots of Excel + Power BI outputs")
    print("  → Share URL goes on your CV")


def main():
    force_refresh = "--refresh" in sys.argv
    excel_only    = "--excel-only" in sys.argv

    print("\n" + "═"*55)
    print("  OECD ECONOMIC DASHBOARD — MASTER PIPELINE")
    print("  G7 + BRICS-OECD + Southern Africa | 1990–2024")
    print("═"*55)

    if excel_only:
        step_excel()
    else:
        step_data(force_refresh)
        step_database()
        step_excel()
        step_powerbi()
        step_portfolio()

    print("\n" + "═"*55)
    print("  ALL STEPS COMPLETE")
    print("  Excel:   excel/OECD_Economic_Dashboard.xlsx")
    print("  DB:      pipeline/data/oecd_dashboard.db")
    print("  CSVs:    pipeline/data/processed/")
    print("  SQL:     sql/oecd_analytical_library.sql")
    print("  PBI:     powerbi/powerbi_schema_and_dax.py")
    print("  Portfolio: docs/notion_portfolio_guide.py")
    print("═"*55)


if __name__ == "__main__":
    main()
