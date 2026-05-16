"""
OECD Dashboard — SQLite Database Loader
Loads extracted data into a structured SQLite database.
Schema mirrors a dbt-style layered architecture:
  raw → staging → intermediate → marts
"""

import sqlite3
import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from pipeline.config import COUNTRIES, INDICATORS, ALL_WB_CODES, GROUP_COLORS

DB_PATH    = Path(__file__).parent.parent / "data" / "oecd_dashboard.db"
RAW_DIR    = Path(__file__).parent.parent / "data" / "raw"
PROC_DIR   = Path(__file__).parent.parent / "data" / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create all tables in the database."""
    conn.executescript("""
    -- ── DIMENSION TABLES ───────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS dim_country (
        country_iso3    TEXT PRIMARY KEY,
        country_name    TEXT NOT NULL,
        country_group   TEXT NOT NULL,
        region          TEXT NOT NULL,
        income_level    TEXT NOT NULL,
        is_oecd         INTEGER DEFAULT 0,
        is_g7           INTEGER DEFAULT 0,
        is_brics_oecd   INTEGER DEFAULT 0,
        is_southern_africa INTEGER DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS dim_indicator (
        indicator_id    TEXT PRIMARY KEY,
        label           TEXT NOT NULL,
        wb_code         TEXT NOT NULL,
        domain          TEXT NOT NULL,
        unit            TEXT NOT NULL,
        direction       TEXT NOT NULL,   -- higher_better / lower_better / neutral
        description     TEXT
    );

    CREATE TABLE IF NOT EXISTS dim_year (
        year            INTEGER PRIMARY KEY,
        decade          INTEGER,
        period          TEXT,            -- "pre-GFC", "GFC", "recovery", "pandemic", "post-pandemic"
        is_crisis_year  INTEGER DEFAULT 0
    );

    -- ── FACT TABLE ─────────────────────────────────────────────────
    CREATE TABLE IF NOT EXISTS fact_indicators (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        country_iso3    TEXT NOT NULL REFERENCES dim_country(country_iso3),
        year            INTEGER NOT NULL REFERENCES dim_year(year),
        indicator_id    TEXT NOT NULL REFERENCES dim_indicator(indicator_id),
        value           REAL,
        UNIQUE(country_iso3, year, indicator_id)
    );

    -- ── STAGING TABLE (raw landing) ────────────────────────────────
    CREATE TABLE IF NOT EXISTS stg_raw_indicators (
        country_iso3    TEXT,
        country_name    TEXT,
        year            INTEGER,
        indicator_id    TEXT,
        indicator_code  TEXT,
        value           REAL,
        loaded_at       TEXT DEFAULT (datetime('now'))
    );
    """)
    conn.commit()
    print("✓ Schema created")


def load_dimensions(conn: sqlite3.Connection):
    """Populate dimension tables."""
    # dim_country
    country_rows = [
        (
            iso, meta["name"], meta["group"], meta["region"], meta["income"],
            1 if meta["group"] in ("G7", "BRICS-OECD", "BRICS-OECD+SA") else 0,
            1 if meta["group"] == "G7" else 0,
            1 if "BRICS" in meta["group"] else 0,
            1 if meta["group"] in ("Southern Africa", "BRICS-OECD+SA") else 0,
        )
        for iso, meta in COUNTRIES.items()
    ]
    conn.executemany("""
        INSERT OR REPLACE INTO dim_country
        (country_iso3, country_name, country_group, region, income_level,
         is_oecd, is_g7, is_brics_oecd, is_southern_africa)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, country_rows)

    # dim_indicator
    indicator_rows = []
    for domain, indicators in INDICATORS.items():
        for ind_id, meta in indicators.items():
            indicator_rows.append((
                ind_id, meta["label"], meta["wb_code"], domain,
                meta["unit"], meta["direction"], meta["description"]
            ))
    conn.executemany("""
        INSERT OR REPLACE INTO dim_indicator
        (indicator_id, label, wb_code, domain, unit, direction, description)
        VALUES (?,?,?,?,?,?,?)
    """, indicator_rows)

    # dim_year
    def classify_period(y):
        if y < 2000: return "pre-2000"
        if y < 2007: return "pre-GFC"
        if y <= 2009: return "GFC"
        if y < 2020: return "recovery"
        if y <= 2021: return "pandemic"
        return "post-pandemic"

    crisis_years = {2001, 2002, 2008, 2009, 2020, 2021}
    year_rows = [
        (y, (y // 10) * 10, classify_period(y), 1 if y in crisis_years else 0)
        for y in range(1990, 2025)
    ]
    conn.executemany("""
        INSERT OR REPLACE INTO dim_year (year, decade, period, is_crisis_year)
        VALUES (?,?,?,?)
    """, year_rows)

    conn.commit()
    print("✓ Dimensions loaded")


def load_facts(conn: sqlite3.Connection, raw_df: pd.DataFrame):
    """Load fact table from raw dataframe."""
    if raw_df.empty:
        print("⚠ No data to load into facts")
        return

    # Stage first
    raw_df.to_sql("stg_raw_indicators", conn, if_exists="replace", index=False)
    print(f"✓ Staged {len(raw_df):,} records")

    # Load facts from staging
    conn.execute("DELETE FROM fact_indicators")
    conn.execute("""
        INSERT OR IGNORE INTO fact_indicators (country_iso3, year, indicator_id, value)
        SELECT
            s.country_iso3,
            s.year,
            s.indicator_id,
            s.value
        FROM stg_raw_indicators s
        WHERE s.country_iso3 IN (SELECT country_iso3 FROM dim_country)
          AND s.year BETWEEN 1990 AND 2024
          AND s.indicator_id IN (SELECT indicator_id FROM dim_indicator)
          AND s.value IS NOT NULL
    """)
    conn.commit()

    count = conn.execute("SELECT COUNT(*) FROM fact_indicators").fetchone()[0]
    print(f"✓ Facts loaded: {count:,} records")


def build_processed_views(conn: sqlite3.Connection):
    """Create analytical views."""
    conn.executescript("""

    -- ── WIDE VIEW: one row per country-year ────────────────────────
    DROP VIEW IF EXISTS v_wide;
    CREATE VIEW v_wide AS
    SELECT
        f.country_iso3,
        c.country_name,
        c.country_group,
        c.region,
        c.income_level,
        c.is_g7,
        c.is_brics_oecd,
        c.is_southern_africa,
        f.year,
        dy.decade,
        dy.period,
        dy.is_crisis_year,
        MAX(CASE WHEN f.indicator_id = 'general_govt_balance_pct_gdp'      THEN f.value END) AS fiscal_balance_pct_gdp,
        MAX(CASE WHEN f.indicator_id = 'govt_debt_pct_gdp'                 THEN f.value END) AS govt_debt_pct_gdp,
        MAX(CASE WHEN f.indicator_id = 'govt_expenditure_pct_gdp'          THEN f.value END) AS govt_expenditure_pct_gdp,
        MAX(CASE WHEN f.indicator_id = 'govt_revenue_pct_gdp'              THEN f.value END) AS govt_revenue_pct_gdp,
        MAX(CASE WHEN f.indicator_id = 'interest_payments_pct_revenue'     THEN f.value END) AS interest_pct_revenue,
        MAX(CASE WHEN f.indicator_id = 'gdp_per_capita_usd'                THEN f.value END) AS gdp_per_capita_usd,
        MAX(CASE WHEN f.indicator_id = 'gdp_growth_pct'                    THEN f.value END) AS gdp_growth_pct,
        MAX(CASE WHEN f.indicator_id = 'inflation_cpi_pct'                 THEN f.value END) AS inflation_cpi_pct,
        MAX(CASE WHEN f.indicator_id = 'unemployment_rate_pct'             THEN f.value END) AS unemployment_rate_pct,
        MAX(CASE WHEN f.indicator_id = 'youth_unemployment_pct'            THEN f.value END) AS youth_unemployment_pct,
        MAX(CASE WHEN f.indicator_id = 'labour_force_participation_pct'    THEN f.value END) AS labour_force_participation_pct,
        MAX(CASE WHEN f.indicator_id = 'female_labour_participation_pct'   THEN f.value END) AS female_labour_participation_pct,
        MAX(CASE WHEN f.indicator_id = 'gdp_per_person_employed_usd'       THEN f.value END) AS labour_productivity_usd,
        MAX(CASE WHEN f.indicator_id = 'vulnerable_employment_pct'         THEN f.value END) AS vulnerable_employment_pct,
        MAX(CASE WHEN f.indicator_id = 'current_account_pct_gdp'           THEN f.value END) AS current_account_pct_gdp,
        MAX(CASE WHEN f.indicator_id = 'trade_balance_pct_gdp'             THEN f.value END) AS trade_balance_pct_gdp,
        MAX(CASE WHEN f.indicator_id = 'exports_pct_gdp'                   THEN f.value END) AS exports_pct_gdp,
        MAX(CASE WHEN f.indicator_id = 'imports_pct_gdp'                   THEN f.value END) AS imports_pct_gdp,
        MAX(CASE WHEN f.indicator_id = 'trade_openness_pct_gdp'            THEN f.value END) AS trade_openness_pct_gdp,
        MAX(CASE WHEN f.indicator_id = 'fdi_inflows_pct_gdp'               THEN f.value END) AS fdi_inflows_pct_gdp,
        MAX(CASE WHEN f.indicator_id = 'external_debt_pct_gni'             THEN f.value END) AS external_debt_pct_gni,
        MAX(CASE WHEN f.indicator_id = 'remittances_pct_gdp'               THEN f.value END) AS remittances_pct_gdp
    FROM fact_indicators f
    JOIN dim_country c  ON f.country_iso3 = c.country_iso3
    JOIN dim_year    dy ON f.year         = dy.year
    GROUP BY f.country_iso3, f.year;

    -- ── FISCAL STRESS INDEX VIEW ───────────────────────────────────
    DROP VIEW IF EXISTS v_fiscal_stress;
    CREATE VIEW v_fiscal_stress AS
    SELECT
        country_iso3, country_name, country_group, year,
        fiscal_balance_pct_gdp,
        govt_debt_pct_gdp,
        interest_pct_revenue,
        gdp_growth_pct,
        inflation_cpi_pct,
        -- Fiscal stress composite (normalised components)
        ROUND(
            (CASE WHEN govt_debt_pct_gdp      IS NULL THEN 0
                  WHEN govt_debt_pct_gdp > 150 THEN 1.0
                  ELSE govt_debt_pct_gdp / 150.0 END * 0.40) +
            (CASE WHEN fiscal_balance_pct_gdp  IS NULL THEN 0
                  WHEN fiscal_balance_pct_gdp < -10 THEN 1.0
                  ELSE ABS(MIN(fiscal_balance_pct_gdp, 0)) / 10.0 END * 0.35) +
            (CASE WHEN interest_pct_revenue    IS NULL THEN 0
                  WHEN interest_pct_revenue > 25 THEN 1.0
                  ELSE interest_pct_revenue / 25.0 END * 0.25)
        , 3) AS fiscal_stress_index
    FROM v_wide
    WHERE fiscal_balance_pct_gdp IS NOT NULL
       OR govt_debt_pct_gdp      IS NOT NULL;

    -- ── LABOUR MARKET HEALTH VIEW ──────────────────────────────────
    DROP VIEW IF EXISTS v_labour_health;
    CREATE VIEW v_labour_health AS
    SELECT
        country_iso3, country_name, country_group, year,
        unemployment_rate_pct,
        youth_unemployment_pct,
        labour_force_participation_pct,
        female_labour_participation_pct,
        labour_productivity_usd,
        vulnerable_employment_pct,
        -- Youth premium: ratio of youth to total unemployment
        ROUND(CASE WHEN unemployment_rate_pct > 0
                   THEN youth_unemployment_pct / unemployment_rate_pct
                   ELSE NULL END, 2) AS youth_unemp_premium,
        -- Gender gap in participation
        ROUND(labour_force_participation_pct - female_labour_participation_pct, 2) AS gender_participation_gap,
        -- Labour market composite score (0=worst, 1=best)
        ROUND(
            (CASE WHEN unemployment_rate_pct IS NULL THEN 0.5
                  WHEN unemployment_rate_pct > 25 THEN 0
                  ELSE 1 - (unemployment_rate_pct / 25.0) END * 0.30) +
            (CASE WHEN labour_force_participation_pct IS NULL THEN 0.5
                  ELSE labour_force_participation_pct / 100.0 END * 0.25) +
            (CASE WHEN vulnerable_employment_pct IS NULL THEN 0.5
                  WHEN vulnerable_employment_pct > 80 THEN 0
                  ELSE 1 - (vulnerable_employment_pct / 80.0) END * 0.25) +
            (CASE WHEN youth_unemployment_pct IS NULL THEN 0.5
                  WHEN youth_unemployment_pct > 50 THEN 0
                  ELSE 1 - (youth_unemployment_pct / 50.0) END * 0.20)
        , 3) AS labour_health_score
    FROM v_wide
    WHERE unemployment_rate_pct IS NOT NULL;

    -- ── TRADE EXPOSURE VIEW ────────────────────────────────────────
    DROP VIEW IF EXISTS v_trade_exposure;
    CREATE VIEW v_trade_exposure AS
    SELECT
        country_iso3, country_name, country_group, region, year,
        current_account_pct_gdp,
        trade_balance_pct_gdp,
        exports_pct_gdp,
        imports_pct_gdp,
        trade_openness_pct_gdp,
        fdi_inflows_pct_gdp,
        external_debt_pct_gni,
        remittances_pct_gdp,
        -- Import cover: how much does export cover imports?
        ROUND(CASE WHEN imports_pct_gdp > 0
                   THEN exports_pct_gdp / imports_pct_gdp
                   ELSE NULL END, 3) AS export_import_ratio,
        -- External vulnerability index
        ROUND(
            (CASE WHEN current_account_pct_gdp IS NULL THEN 0.5
                  WHEN current_account_pct_gdp < -10 THEN 1
                  ELSE ABS(MIN(current_account_pct_gdp, 0)) / 10.0 END * 0.40) +
            (CASE WHEN external_debt_pct_gni IS NULL THEN 0.5
                  WHEN external_debt_pct_gni > 200 THEN 1
                  ELSE external_debt_pct_gni / 200.0 END * 0.35) +
            (CASE WHEN fdi_inflows_pct_gdp IS NULL THEN 0.5
                  WHEN fdi_inflows_pct_gdp > 0 THEN 0
                  ELSE 0.25 END * 0.25)
        , 3) AS external_vulnerability_index
    FROM v_wide
    WHERE current_account_pct_gdp IS NOT NULL
       OR external_debt_pct_gni   IS NOT NULL;
    """)
    conn.commit()
    print("✓ Analytical views built")


def export_processed_csvs(conn: sqlite3.Connection):
    """Export all views to CSV for Excel/Power BI consumption."""
    exports = {
        "wide":           "SELECT * FROM v_wide",
        "fiscal_stress":  "SELECT * FROM v_fiscal_stress",
        "labour_health":  "SELECT * FROM v_labour_health",
        "trade_exposure": "SELECT * FROM v_trade_exposure",
        "indicators_meta":"SELECT * FROM dim_indicator",
        "countries_meta": "SELECT * FROM dim_country",
    }
    for name, query in exports.items():
        df = pd.read_sql(query, conn)
        path = PROC_DIR / f"{name}.csv"
        df.to_csv(path, index=False)
        print(f"  ✓ {name}.csv — {len(df):,} rows")

    print(f"✓ Processed CSVs → {PROC_DIR}")


def run_pipeline(force_refresh: bool = False):
    """Full ETL pipeline."""
    print("\n━━━ OECD DASHBOARD PIPELINE ━━━━━━━━━━━━━━━━━━━━━━━━")

    # Extract
    sys.path.insert(0, str(Path(__file__).parent))
    from pipeline.extractors.wb_extractor import extract_all, build_wide_table
    raw_df = extract_all(force_refresh=force_refresh)

    # Load
    conn = get_connection()
    create_schema(conn)
    load_dimensions(conn)
    load_facts(conn, raw_df)
    build_processed_views(conn)
    export_processed_csvs(conn)

    conn.close()
    print(f"\n✓ Pipeline complete → {DB_PATH}")
    return DB_PATH


if __name__ == "__main__":
    run_pipeline(force_refresh="--refresh" in sys.argv)
