-- ═══════════════════════════════════════════════════════════════════════
-- OECD ECONOMIC DASHBOARD — SQL ANALYTICAL LIBRARY
-- dbt-style layered architecture: staging → intermediate → marts
-- Database: SQLite (compatible with PostgreSQL with minor syntax adjustments)
-- Countries: G7 + BRICS-OECD + Southern Africa | Period: 1990–2024
-- ═══════════════════════════════════════════════════════════════════════


-- ────────────────────────────────────────────────────────────────────────
-- LAYER 1: STAGING — Raw data quality checks and normalisation
-- ────────────────────────────────────────────────────────────────────────

-- stg_01: Data completeness audit by country and domain
SELECT
    country_iso3,
    country_name,
    group_name,
    COUNT(year) AS years_present,
    MIN(year)   AS earliest_year,
    MAX(year)   AS latest_year,
    -- Fiscal completeness
    ROUND(100.0 * SUM(CASE WHEN general_govt_balance_pct_gdp IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*), 1) AS fiscal_balance_coverage_pct,
    ROUND(100.0 * SUM(CASE WHEN govt_debt_pct_gdp            IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*), 1) AS debt_coverage_pct,
    ROUND(100.0 * SUM(CASE WHEN unemployment_rate_pct        IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*), 1) AS unemp_coverage_pct,
    ROUND(100.0 * SUM(CASE WHEN current_account_pct_gdp      IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*), 1) AS ca_coverage_pct
FROM v_wide
GROUP BY country_iso3, country_name, country_group
ORDER BY country_group, country_name;


-- ────────────────────────────────────────────────────────────────────────
-- LAYER 2: INTERMEDIATE — Analytical transformations
-- ────────────────────────────────────────────────────────────────────────

-- int_01: Year-on-year changes for all key indicators
SELECT
    w.country_iso3,
    w.country_name,
    w.country_group,
    w.year,
    w.period,
    -- Debt dynamics
    w.govt_debt_pct_gdp,
    w.govt_debt_pct_gdp - LAG(w.govt_debt_pct_gdp, 1) OVER (PARTITION BY w.country_iso3 ORDER BY w.year) AS debt_yoy_change,
    -- Fiscal balance trend
    w.fiscal_balance_pct_gdp,
    w.fiscal_balance_pct_gdp - LAG(w.fiscal_balance_pct_gdp, 1) OVER (PARTITION BY w.country_iso3 ORDER BY w.year) AS fiscal_bal_yoy_change,
    -- Unemployment dynamics
    w.unemployment_rate_pct,
    w.unemployment_rate_pct - LAG(w.unemployment_rate_pct, 1) OVER (PARTITION BY w.country_iso3 ORDER BY w.year) AS unemp_yoy_change,
    -- GDP per capita growth
    w.gdp_per_capita_usd,
    ROUND(100.0 * (w.gdp_per_capita_usd - LAG(w.gdp_per_capita_usd, 1) OVER (PARTITION BY w.country_iso3 ORDER BY w.year))
          / NULLIF(LAG(w.gdp_per_capita_usd, 1) OVER (PARTITION BY w.country_iso3 ORDER BY w.year), 0), 2) AS gdp_pc_growth_pct,
    -- Trade openness trend
    w.trade_openness_pct_gdp,
    w.trade_openness_pct_gdp - LAG(w.trade_openness_pct_gdp, 1) OVER (PARTITION BY w.country_iso3 ORDER BY w.year) AS openness_yoy_change,
    -- 3-year rolling averages for smoothing
    AVG(w.gdp_growth_pct)           OVER (PARTITION BY w.country_iso3 ORDER BY w.year ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS gdp_growth_3yr_avg,
    AVG(w.unemployment_rate_pct)    OVER (PARTITION BY w.country_iso3 ORDER BY w.year ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS unemp_3yr_avg,
    AVG(w.fiscal_balance_pct_gdp)   OVER (PARTITION BY w.country_iso3 ORDER BY w.year ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS fiscal_bal_3yr_avg
FROM v_wide w
ORDER BY w.country_iso3, w.year;


-- int_02: Group averages by economic era — G7 vs BRICS-OECD vs Southern Africa
SELECT
    country_group,
    period,
    COUNT(DISTINCT country_iso3) AS n_countries,
    -- Growth & inflation
    ROUND(AVG(gdp_growth_pct), 2)            AS avg_gdp_growth,
    ROUND(AVG(inflation_cpi_pct), 1)          AS avg_inflation,
    -- Fiscal
    ROUND(AVG(fiscal_balance_pct_gdp), 2)    AS avg_fiscal_balance,
    ROUND(AVG(govt_debt_pct_gdp), 1)         AS avg_debt_gdp,
    ROUND(AVG(interest_pct_revenue), 1)      AS avg_interest_burden,
    -- Labour
    ROUND(AVG(unemployment_rate_pct), 1)     AS avg_unemployment,
    ROUND(AVG(youth_unemployment_pct), 1)    AS avg_youth_unemployment,
    ROUND(AVG(female_labour_participation_pct), 1) AS avg_female_lfp,
    -- Trade
    ROUND(AVG(current_account_pct_gdp), 2)  AS avg_current_account,
    ROUND(AVG(trade_openness_pct_gdp), 1)   AS avg_trade_openness,
    ROUND(AVG(fdi_inflows_pct_gdp), 2)      AS avg_fdi_inflows,
    -- Composite scores
    ROUND(AVG(fiscal_stress_index), 3)       AS avg_fiscal_stress,
    ROUND(AVG(labour_health_score), 3)       AS avg_labour_health,
    ROUND(AVG(external_vulnerability_index), 3) AS avg_ext_vulnerability
FROM v_wide
GROUP BY country_group, period
ORDER BY country_group,
    CASE period
        WHEN 'pre-2000'      THEN 1
        WHEN 'pre-GFC'       THEN 2
        WHEN 'GFC'           THEN 3
        WHEN 'recovery'      THEN 4
        WHEN 'pandemic'      THEN 5
        WHEN 'post-pandemic' THEN 6
    END;


-- ────────────────────────────────────────────────────────────────────────
-- LAYER 3: MARTS — Decision-ready analytical outputs
-- ────────────────────────────────────────────────────────────────────────

-- mart_fiscal_01: Fiscal Sustainability Scorecard — latest year
SELECT
    country_iso3,
    country_name,
    country_group,
    year,
    fiscal_balance_pct_gdp,
    govt_debt_pct_gdp,
    govt_revenue_pct_gdp,
    govt_expenditure_pct_gdp,
    interest_pct_revenue,
    gdp_growth_pct,
    inflation_cpi_pct,
    fiscal_stress_index,
    -- Fiscal sustainability rating
    CASE
        WHEN fiscal_stress_index < 0.20 THEN 'SUSTAINABLE'
        WHEN fiscal_stress_index < 0.40 THEN 'MODERATE'
        WHEN fiscal_stress_index < 0.65 THEN 'ELEVATED'
        ELSE                                  'CRITICAL'
    END AS fiscal_rating,
    -- Debt trajectory flag
    CASE
        WHEN govt_debt_pct_gdp > 100 AND fiscal_balance_pct_gdp < -3 THEN 'DEBT SPIRAL RISK'
        WHEN govt_debt_pct_gdp > 60  AND fiscal_balance_pct_gdp < 0  THEN 'DEBT ACCUMULATING'
        WHEN fiscal_balance_pct_gdp >= 0                              THEN 'SURPLUS / STABILISING'
        ELSE                                                                'CONSOLIDATING'
    END AS debt_trajectory,
    -- Rank within group
    RANK() OVER (
        PARTITION BY country_group
        ORDER BY fiscal_stress_index ASC
    ) AS fiscal_rank_in_group
FROM v_wide
WHERE year = (SELECT MAX(year) FROM v_wide WHERE fiscal_stress_index IS NOT NULL)
ORDER BY fiscal_stress_index ASC;


-- mart_fiscal_02: Debt crisis early warning — sustained high stress
WITH stress_streaks AS (
    SELECT
        country_iso3,
        country_name,
        country_group,
        year,
        fiscal_stress_index,
        SUM(CASE WHEN fiscal_stress_index > 0.5 THEN 1 ELSE 0 END)
            OVER (PARTITION BY country_iso3 ORDER BY year ROWS BETWEEN 4 PRECEDING AND CURRENT ROW)
            AS high_stress_years_in_5yr
    FROM v_wide
    WHERE fiscal_stress_index IS NOT NULL
)
SELECT *,
    CASE WHEN high_stress_years_in_5yr >= 4 THEN '⚠ PERSISTENT STRESS'
         WHEN high_stress_years_in_5yr >= 2 THEN '⚡ INTERMITTENT STRESS'
         ELSE '✓ LOW STRESS' END AS stress_classification
FROM stress_streaks
WHERE year >= 2010
ORDER BY high_stress_years_in_5yr DESC, country_iso3, year;


-- mart_labour_01: Labour market dashboard — all countries, latest available
SELECT
    country_iso3,
    country_name,
    country_group,
    region,
    year,
    unemployment_rate_pct,
    youth_unemployment_pct,
    youth_unemp_premium,
    labour_force_participation_pct,
    female_labour_participation_pct,
    gender_participation_gap,
    labour_productivity_usd,
    vulnerable_employment_pct,
    labour_health_score,
    -- Classification
    CASE
        WHEN labour_health_score > 0.75 THEN 'STRONG'
        WHEN labour_health_score > 0.55 THEN 'MODERATE'
        WHEN labour_health_score > 0.35 THEN 'WEAK'
        ELSE                                  'DISTRESSED'
    END AS labour_market_rating,
    -- Structural unemployment flag (persistent high)
    CASE
        WHEN unemployment_rate_pct > 20 THEN 'STRUCTURAL (>20%)'
        WHEN unemployment_rate_pct > 10 THEN 'ELEVATED (>10%)'
        WHEN unemployment_rate_pct > 6  THEN 'MODERATE (6-10%)'
        ELSE                                  'LOW (<6%)'
    END AS unemployment_category,
    -- Gender gap rating
    CASE
        WHEN gender_participation_gap < 5  THEN 'NEAR PARITY'
        WHEN gender_participation_gap < 15 THEN 'MODERATE GAP'
        ELSE                                    'SIGNIFICANT GAP'
    END AS gender_gap_category,
    RANK() OVER (ORDER BY labour_health_score DESC) AS global_labour_rank
FROM v_wide
WHERE year = (SELECT MAX(year) FROM v_wide WHERE labour_health_score IS NOT NULL)
ORDER BY labour_health_score DESC;


-- mart_labour_02: Youth unemployment crisis tracker — 5-year rolling
SELECT
    country_iso3,
    country_name,
    country_group,
    year,
    youth_unemployment_pct,
    unemployment_rate_pct,
    youth_unemp_premium,
    AVG(youth_unemployment_pct) OVER (PARTITION BY country_iso3 ORDER BY year ROWS BETWEEN 4 PRECEDING AND CURRENT ROW) AS youth_unemp_5yr_avg,
    MAX(youth_unemployment_pct) OVER (PARTITION BY country_iso3) AS historical_peak_youth_unemp,
    MIN(youth_unemployment_pct) OVER (PARTITION BY country_iso3) AS historical_low_youth_unemp,
    -- Is youth unemployment improving or worsening?
    CASE
        WHEN youth_unemployment_pct > LAG(youth_unemployment_pct, 3) OVER (PARTITION BY country_iso3 ORDER BY year) THEN 'WORSENING'
        WHEN youth_unemployment_pct < LAG(youth_unemployment_pct, 3) OVER (PARTITION BY country_iso3 ORDER BY year) THEN 'IMPROVING'
        ELSE 'STABLE'
    END AS trend_3yr
FROM v_wide
WHERE youth_unemployment_pct IS NOT NULL
ORDER BY year DESC, youth_unemployment_pct DESC;


-- mart_trade_01: External position dashboard
SELECT
    country_iso3,
    country_name,
    country_group,
    region,
    year,
    current_account_pct_gdp,
    trade_balance_pct_gdp,
    exports_pct_gdp,
    imports_pct_gdp,
    trade_openness_pct_gdp,
    fdi_inflows_pct_gdp,
    external_debt_pct_gni,
    remittances_pct_gdp,
    external_vulnerability_index,
    -- External position classification
    CASE
        WHEN current_account_pct_gdp >  3 THEN 'STRONG SURPLUS'
        WHEN current_account_pct_gdp >  0 THEN 'MODEST SURPLUS'
        WHEN current_account_pct_gdp > -3 THEN 'MODEST DEFICIT'
        WHEN current_account_pct_gdp > -6 THEN 'SIGNIFICANT DEFICIT'
        ELSE                                    'SEVERE DEFICIT'
    END AS ca_position,
    -- Vulnerability rating
    CASE
        WHEN external_vulnerability_index < 0.20 THEN 'LOW RISK'
        WHEN external_vulnerability_index < 0.40 THEN 'MODERATE RISK'
        WHEN external_vulnerability_index < 0.65 THEN 'HIGH RISK'
        ELSE                                          'VERY HIGH RISK'
    END AS external_risk_rating,
    -- Remittance dependency flag
    CASE WHEN remittances_pct_gdp > 10 THEN 'REMITTANCE DEPENDENT' ELSE 'STANDARD' END AS remittance_flag,
    RANK() OVER (ORDER BY external_vulnerability_index ASC) AS external_stability_rank
FROM v_wide
WHERE year = (SELECT MAX(year) FROM v_wide WHERE external_vulnerability_index IS NOT NULL)
ORDER BY external_vulnerability_index ASC;


-- mart_trade_02: Trade integration evolution — G7 vs emerging over time
SELECT
    country_group,
    year,
    ROUND(AVG(exports_pct_gdp), 1)          AS avg_exports_gdp,
    ROUND(AVG(imports_pct_gdp), 1)          AS avg_imports_gdp,
    ROUND(AVG(trade_openness_pct_gdp), 1)   AS avg_openness,
    ROUND(AVG(current_account_pct_gdp), 2)  AS avg_ca_balance,
    ROUND(AVG(fdi_inflows_pct_gdp), 2)      AS avg_fdi,
    ROUND(AVG(external_debt_pct_gni), 1)    AS avg_ext_debt,
    COUNT(DISTINCT country_iso3)             AS n_countries
FROM v_wide
WHERE year >= 2000
GROUP BY country_group, year
ORDER BY country_group, year;


-- ────────────────────────────────────────────────────────────────────────
-- ADVANCED ANALYTICS — Cross-domain composite queries
-- ────────────────────────────────────────────────────────────────────────

-- adv_01: Triple-domain vulnerability matrix — latest year
-- Identifies countries simultaneously stressed across fiscal, labour, and external
SELECT
    country_iso3,
    country_name,
    country_group,
    region,
    year,
    fiscal_stress_index,
    labour_health_score,
    external_vulnerability_index,
    -- Combined vulnerability (equal-weighted)
    ROUND((fiscal_stress_index + (1 - labour_health_score) + external_vulnerability_index) / 3, 3) AS combined_vulnerability,
    -- Domain-specific ratings
    CASE WHEN fiscal_stress_index > 0.5          THEN 1 ELSE 0 END AS fiscal_stressed,
    CASE WHEN labour_health_score < 0.45         THEN 1 ELSE 0 END AS labour_distressed,
    CASE WHEN external_vulnerability_index > 0.5 THEN 1 ELSE 0 END AS externally_exposed,
    -- Number of stressed domains
    (CASE WHEN fiscal_stress_index > 0.5          THEN 1 ELSE 0 END +
     CASE WHEN labour_health_score < 0.45         THEN 1 ELSE 0 END +
     CASE WHEN external_vulnerability_index > 0.5 THEN 1 ELSE 0 END) AS domains_under_stress,
    -- Alert flag
    CASE
        WHEN (CASE WHEN fiscal_stress_index > 0.5          THEN 1 ELSE 0 END +
              CASE WHEN labour_health_score < 0.45         THEN 1 ELSE 0 END +
              CASE WHEN external_vulnerability_index > 0.5 THEN 1 ELSE 0 END) = 3
        THEN '🔴 TRIPLE STRESS'
        WHEN (CASE WHEN fiscal_stress_index > 0.5          THEN 1 ELSE 0 END +
              CASE WHEN labour_health_score < 0.45         THEN 1 ELSE 0 END +
              CASE WHEN external_vulnerability_index > 0.5 THEN 1 ELSE 0 END) = 2
        THEN '🟡 DUAL STRESS'
        WHEN (CASE WHEN fiscal_stress_index > 0.5          THEN 1 ELSE 0 END +
              CASE WHEN labour_health_score < 0.45         THEN 1 ELSE 0 END +
              CASE WHEN external_vulnerability_index > 0.5 THEN 1 ELSE 0 END) = 1
        THEN '🟢 SINGLE DOMAIN'
        ELSE '✅ RESILIENT'
    END AS vulnerability_alert
FROM v_wide
WHERE year = (SELECT MAX(year) FROM v_wide)
  AND (fiscal_stress_index IS NOT NULL
    OR labour_health_score IS NOT NULL
    OR external_vulnerability_index IS NOT NULL)
ORDER BY combined_vulnerability DESC;


-- adv_02: South Africa deep-dive — all indicators time series
SELECT
    year,
    period,
    -- Fiscal
    fiscal_balance_pct_gdp,
    govt_debt_pct_gdp,
    interest_pct_revenue,
    gdp_growth_pct,
    inflation_cpi_pct,
    fiscal_stress_index,
    -- Labour
    unemployment_rate_pct,
    youth_unemployment_pct,
    youth_unemp_premium,
    female_labour_participation_pct,
    gender_participation_gap,
    labour_health_score,
    -- Trade
    current_account_pct_gdp,
    trade_openness_pct_gdp,
    fdi_inflows_pct_gdp,
    external_debt_pct_gni,
    external_vulnerability_index,
    -- Position vs G7 average that year
    (SELECT ROUND(AVG(v2.unemployment_rate_pct), 1)
     FROM v_wide v2 WHERE v2.year = v_wide.year AND v2.country_group = 'G7') AS g7_avg_unemployment,
    (SELECT ROUND(AVG(v2.govt_debt_pct_gdp), 1)
     FROM v_wide v2 WHERE v2.year = v_wide.year AND v2.country_group = 'G7') AS g7_avg_debt
FROM v_wide
WHERE country_iso3 = 'ZAF'
ORDER BY year;


-- adv_03: GFC impact severity and recovery speed by country group
WITH gfc_baseline AS (
    SELECT country_iso3, country_group,
           AVG(gdp_growth_pct) AS avg_growth_pre_gfc
    FROM v_wide WHERE year BETWEEN 2003 AND 2007
    GROUP BY country_iso3, country_group
),
gfc_trough AS (
    SELECT country_iso3, MIN(gdp_growth_pct) AS gfc_trough_growth, MIN(year) AS trough_year
    FROM v_wide WHERE year IN (2008, 2009)
    GROUP BY country_iso3
),
gfc_recovery AS (
    SELECT country_iso3,
           MAX(year) AS recovery_year,
           MAX(gdp_growth_pct) AS recovery_peak_growth
    FROM v_wide WHERE year BETWEEN 2010 AND 2013 AND gdp_growth_pct > 0
    GROUP BY country_iso3
)
SELECT
    b.country_group,
    b.country_iso3,
    ROUND(b.avg_growth_pre_gfc, 2)                               AS pre_gfc_avg_growth,
    ROUND(t.gfc_trough_growth, 2)                                AS gfc_trough_growth,
    ROUND(b.avg_growth_pre_gfc - t.gfc_trough_growth, 2)         AS gfc_growth_shock,
    r.recovery_year,
    ROUND(r.recovery_peak_growth, 2)                              AS recovery_peak,
    r.recovery_year - t.trough_year                               AS years_to_recover
FROM gfc_baseline b
JOIN gfc_trough t   ON b.country_iso3 = t.country_iso3
JOIN gfc_recovery r ON b.country_iso3 = r.country_iso3
ORDER BY b.country_group, gfc_growth_shock DESC;


-- adv_04: COVID-19 fiscal response — fiscal deterioration 2019→2021
WITH pre_covid AS (
    SELECT country_iso3, country_name, country_group,
           fiscal_balance_pct_gdp   AS fbal_2019,
           govt_debt_pct_gdp        AS debt_2019,
           gdp_growth_pct           AS growth_2019
    FROM v_wide WHERE year = 2019
),
covid_trough AS (
    SELECT country_iso3,
           fiscal_balance_pct_gdp  AS fbal_2020,
           govt_debt_pct_gdp       AS debt_2020,
           gdp_growth_pct          AS growth_2020
    FROM v_wide WHERE year = 2020
),
post_covid AS (
    SELECT country_iso3,
           fiscal_balance_pct_gdp  AS fbal_2022,
           govt_debt_pct_gdp       AS debt_2022
    FROM v_wide WHERE year = 2022
)
SELECT
    p.country_iso3,
    p.country_name,
    p.country_group,
    ROUND(p.fbal_2019, 2)                               AS fiscal_balance_2019,
    ROUND(c.fbal_2020, 2)                               AS fiscal_balance_2020,
    ROUND(c.fbal_2020 - p.fbal_2019, 2)                 AS fiscal_deterioration,
    ROUND(p.debt_2019, 1)                               AS debt_2019,
    ROUND(c.debt_2020, 1)                               AS debt_2020,
    ROUND(c.debt_2020 - p.debt_2019, 1)                 AS debt_increase,
    ROUND(c.growth_2020, 2)                             AS gdp_growth_2020,
    ROUND(pc.debt_2022, 1)                              AS debt_2022,
    ROUND(pc.debt_2022 - p.debt_2019, 1)                AS net_debt_change_3yr,
    -- Fiscal response scale
    CASE
        WHEN ABS(c.fbal_2020 - p.fbal_2019) > 8  THEN 'LARGE STIMULUS'
        WHEN ABS(c.fbal_2020 - p.fbal_2019) > 4  THEN 'MODERATE STIMULUS'
        WHEN ABS(c.fbal_2020 - p.fbal_2019) > 1  THEN 'LIMITED RESPONSE'
        ELSE 'MINIMAL CHANGE'
    END AS fiscal_response_scale
FROM pre_covid p
JOIN covid_trough c  ON p.country_iso3 = c.country_iso3
JOIN post_covid pc   ON p.country_iso3 = pc.country_iso3
ORDER BY fiscal_deterioration ASC;


-- adv_05: Labour productivity gap — emerging vs G7
WITH g7_productivity AS (
    SELECT year,
           AVG(labour_productivity_usd) AS g7_avg_productivity
    FROM v_wide
    WHERE country_group = 'G7' AND labour_productivity_usd IS NOT NULL
    GROUP BY year
)
SELECT
    w.country_iso3,
    w.country_name,
    w.country_group,
    w.year,
    ROUND(w.labour_productivity_usd, 0)                          AS labour_productivity_usd,
    ROUND(g.g7_avg_productivity, 0)                              AS g7_avg_productivity,
    ROUND(w.labour_productivity_usd / NULLIF(g.g7_avg_productivity, 0) * 100, 1) AS pct_of_g7_productivity,
    ROUND(g.g7_avg_productivity - w.labour_productivity_usd, 0)  AS productivity_gap_usd,
    -- Convergence/divergence vs prior decade
    ROUND(
        (w.labour_productivity_usd / NULLIF(g.g7_avg_productivity, 0)) -
        (LAG(w.labour_productivity_usd, 10) OVER (PARTITION BY w.country_iso3 ORDER BY w.year) /
         NULLIF(LAG(g.g7_avg_productivity, 10) OVER (ORDER BY g.year), 0))
    , 3) AS convergence_change_10yr
FROM v_wide w
JOIN g7_productivity g ON w.year = g.year
WHERE w.country_group != 'G7'
  AND w.labour_productivity_usd IS NOT NULL
ORDER BY w.country_iso3, w.year;
