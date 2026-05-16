"""
OECD Dashboard — Synthetic Data Generator
Generates analytically realistic economic data for all 19 countries, 1990–2024.
Based on actual historical patterns, economic relationships, and structural differences.
Used when World Bank API is unavailable. Schema is identical — swap in real data via wb_extractor.py.
"""

import numpy as np
import pandas as pd
from pathlib import Path

np.random.seed(42)

COUNTRIES = {
    "USA": {"group": "G7",             "income": "high",      "region": "Americas"},
    "GBR": {"group": "G7",             "income": "high",      "region": "Europe"},
    "DEU": {"group": "G7",             "income": "high",      "region": "Europe"},
    "FRA": {"group": "G7",             "income": "high",      "region": "Europe"},
    "JPN": {"group": "G7",             "income": "high",      "region": "Asia"},
    "CAN": {"group": "G7",             "income": "high",      "region": "Americas"},
    "ITA": {"group": "G7",             "income": "high",      "region": "Europe"},
    "BRA": {"group": "BRICS-OECD",     "income": "upper-mid", "region": "Americas"},
    "MEX": {"group": "BRICS-OECD",     "income": "upper-mid", "region": "Americas"},
    "ZAF": {"group": "BRICS-OECD+SA",  "income": "upper-mid", "region": "Africa"},
    "TUR": {"group": "BRICS-OECD",     "income": "upper-mid", "region": "Europe"},
    "CHL": {"group": "BRICS-OECD",     "income": "high",      "region": "Americas"},
    "COL": {"group": "BRICS-OECD",     "income": "upper-mid", "region": "Americas"},
    "ZWE": {"group": "Southern Africa", "income": "low",       "region": "Africa"},
    "ZMB": {"group": "Southern Africa", "income": "low-mid",   "region": "Africa"},
    "BWA": {"group": "Southern Africa", "income": "upper-mid", "region": "Africa"},
    "MOZ": {"group": "Southern Africa", "income": "low",       "region": "Africa"},
    "NAM": {"group": "Southern Africa", "income": "upper-mid", "region": "Africa"},
    "LSO": {"group": "Southern Africa", "income": "low-mid",   "region": "Africa"},
}

COUNTRY_NAMES = {
    "USA":"United States","GBR":"United Kingdom","DEU":"Germany","FRA":"France",
    "JPN":"Japan","CAN":"Canada","ITA":"Italy","BRA":"Brazil","MEX":"Mexico",
    "ZAF":"South Africa","TUR":"Turkey","CHL":"Chile","COL":"Colombia",
    "ZWE":"Zimbabwe","ZMB":"Zambia","BWA":"Botswana","MOZ":"Mozambique",
    "NAM":"Namibia","LSO":"Lesotho",
}

# Country-specific baseline parameters — calibrated to real historical averages
PARAMS = {
    # iso: (gdp_pc_2000, gdp_growth_mean, gdp_growth_std, inflation_mean, inflation_std,
    #        debt_pct_2000, fiscal_bal_mean, unemp_mean, youth_unemp_mean,
    #        lfp_rate, exports_gdp, ca_balance, ext_debt_gni)
    "USA": (36000, 2.4, 1.8, 2.5, 1.2, 55,  -3.5, 5.5, 11.5, 72, 12, -3.0, 95),
    "GBR": (28000, 1.9, 2.0, 2.3, 1.5, 42,  -3.2, 5.8, 13.2, 74, 28, -2.5, 350),
    "DEU": (26000, 1.5, 2.2, 1.8, 1.0, 60,  -1.0, 7.2, 11.0, 72, 40,  3.0, 150),
    "FRA": (25000, 1.6, 1.8, 1.7, 0.9, 58,  -3.8, 9.2, 22.0, 68, 27, -1.0, 200),
    "JPN": (38000, 1.0, 2.5, 0.5, 1.5, 140, -5.5, 4.5,  8.2, 72, 14,  3.5, 55),
    "CAN": (30000, 2.2, 1.9, 2.0, 1.1, 82,  -1.5, 7.0, 13.5, 74, 38, -1.5, 90),
    "ITA": (22000, 0.5, 2.2, 2.0, 1.2, 108, -3.5, 9.5, 28.0, 58, 27, -0.5, 110),
    "BRA": (4200,  2.8, 3.5, 7.5, 4.0, 68,  -4.0, 10.2, 22.0, 70, 12, -2.5, 45),
    "MEX": (6000,  2.5, 2.8, 8.0, 4.5, 45,  -2.5, 4.2, 9.5, 60, 30, -2.0, 38),
    "ZAF": (3200,  2.0, 2.5, 6.5, 2.5, 38,  -3.5, 26.0, 52.0, 56, 28, -3.5, 38),
    "TUR": (4500,  4.5, 4.5, 18.0, 12.0,52, -4.0, 10.0, 22.0, 54, 22, -4.0, 55),
    "CHL": (5500,  3.8, 3.5, 3.5, 2.0, 12,  0.5,  8.2, 18.0, 62, 35, -2.5, 65),
    "COL": (2800,  3.5, 3.0, 7.0, 4.0, 38,  -3.5, 11.5, 22.0, 65, 18, -4.0, 42),
    "ZWE": (600,   2.0, 8.0, 150.0,200.0,80,-8.0, 20.0, 38.0, 58, 22, -5.0, 110),
    "ZMB": (900,   4.0, 5.0, 12.0, 8.0, 60, -5.0, 12.0, 22.0, 72, 42, -6.0, 80),
    "BWA": (5500,  4.5, 4.5, 8.0,  3.5, 18, 2.0,  18.0, 38.0, 72, 52, 2.0, 22),
    "MOZ": (400,   5.5, 5.0, 8.5,  5.0, 72, -8.0, 18.0, 32.0, 82, 38, -18.0, 120),
    "NAM": (3800,  3.5, 4.0, 7.0,  3.0, 28, -3.5, 22.0, 42.0, 62, 45, -6.0, 48),
    "LSO": (900,   3.5, 4.5, 7.5,  4.0, 42, -4.0, 24.0, 45.0, 58, 55, -8.0, 55),
}

YEARS = list(range(1990, 2025))

# Crisis shocks by year: (gdp_shock, fiscal_shock, unemp_shock)
GLOBAL_SHOCKS = {
    1998: (-1.0,  -1.0,  0.5),   # Asian/Russian crisis
    2001: (-0.8,  -1.2,  0.8),   # Dot-com bust
    2008: (-3.5,  -3.0,  2.5),   # Global financial crisis
    2009: (-4.5,  -4.5,  3.0),   # GFC trough
    2015: (-0.5,  -0.5,  0.3),   # Commodity crash
    2020: (-5.5,  -7.0,  3.5),   # COVID-19
    2021: ( 4.5,  -2.0, -1.0),   # Recovery
    2022: (-0.8,  -1.0,  0.0),   # Inflation shock
}


def _apply_shock(iso: str, year: int, base: float, field: str) -> float:
    shock = GLOBAL_SHOCKS.get(year, (0, 0, 0))
    shock_map = {"gdp": 0, "fiscal": 1, "unemp": 2}
    idx = shock_map.get(field, 0)
    magnitude = {"ZWE": 2.5, "MOZ": 2.0, "ZMB": 1.8, "ZAF": 1.5}.get(iso, 1.0)
    return base + shock[idx] * magnitude


def generate_country(iso: str) -> pd.DataFrame:
    p = PARAMS[iso]
    (gdp_pc_2000, gdp_mean, gdp_std, inf_mean, inf_std,
     debt_2000, fbal_mean, unemp_mean, youth_mean,
     lfp, exp_gdp, ca_bal, ext_debt) = p

    rng = np.random.RandomState(sum(ord(c) for c in iso))
    rows = []

    # State variables
    gdp_pc = gdp_pc_2000 * (0.6 + rng.uniform(0, 0.4))  # start ~1990
    debt = max(5, debt_2000 * (0.6 + rng.uniform(0, 0.5)))
    unemp = max(1, unemp_mean + rng.normal(0, 2))

    for year in YEARS:
        yr_idx = year - 1990

        # GDP growth
        base_growth = gdp_mean + rng.normal(0, gdp_std * 0.4)
        base_growth = _apply_shock(iso, year, base_growth, "gdp")
        gdp_growth = round(np.clip(base_growth, -20, 15), 2)
        gdp_pc = gdp_pc * (1 + gdp_growth / 100)

        # Inflation — structural trend down post-1990s
        inf_trend = max(0.5, inf_mean - yr_idx * (inf_mean * 0.015))
        if year == 2022: inf_trend *= 2.5
        if year == 2023: inf_trend *= 1.8
        inflation = round(max(-2, inf_trend + rng.normal(0, inf_std * 0.5)), 1)

        # Fiscal balance
        base_fbal = fbal_mean + rng.normal(0, 1.5)
        base_fbal = _apply_shock(iso, year, base_fbal, "fiscal")
        # Consolidation trend post-2010
        if year > 2010: base_fbal += 0.1
        fiscal_bal = round(np.clip(base_fbal, -20, 8), 2)

        # Debt: integrate fiscal balance
        debt = debt - fiscal_bal * 0.6 + rng.normal(0, 3)
        debt = round(np.clip(debt, 5, 300), 1)

        # Government revenue & expenditure
        rev = round(max(10, (30 if COUNTRIES[iso]["income"] == "high" else 18) + rng.normal(0, 3)), 1)
        exp = round(rev - fiscal_bal + rng.normal(0, 1), 1)

        # Interest payments as % revenue (function of debt and global rates)
        base_rate = max(0.5, 5.5 - yr_idx * 0.1)
        if year > 2015: base_rate = max(0.5, base_rate - 1.5)
        if year > 2022: base_rate += 2.0
        interest_rev = round(np.clip((debt * base_rate / 100) / max(rev, 1) * 100, 0, 40), 1)

        # Unemployment
        base_unemp = _apply_shock(iso, year, unemp_mean, "unemp") + rng.normal(0, 1.5)
        unemp = round(np.clip(base_unemp, 0.5, 60), 1)
        youth_unemp = round(np.clip(youth_mean * (unemp / unemp_mean) + rng.normal(0, 3), 2, 80), 1)

        # LFP — slight upward trend
        lfp_val = round(np.clip(lfp + yr_idx * 0.08 + rng.normal(0, 1), 30, 90), 1)
        female_lfp = round(np.clip(lfp_val - 10 + yr_idx * 0.12 + rng.normal(0, 1.5), 15, 88), 1)

        # Labour productivity (grows with GDP)
        base_prod = 20000 if COUNTRIES[iso]["income"] == "high" else 8000
        lab_prod = round(base_prod * (1 + gdp_growth / 100) ** yr_idx * (1 + rng.normal(0, 0.02)), 0)

        # Vulnerable employment (higher in low-income)
        vuln_base = {"high": 10, "upper-mid": 35, "low-mid": 55, "low": 72}[COUNTRIES[iso]["income"]]
        vuln = round(np.clip(vuln_base - yr_idx * 0.2 + rng.normal(0, 3), 2, 90), 1)
        wage_workers = round(np.clip(100 - vuln + rng.normal(0, 2), 10, 98), 1)

        # Trade
        exp_gdp_val = round(np.clip(exp_gdp + yr_idx * 0.2 + rng.normal(0, 3), 5, 90), 1)
        imp_gdp_val = round(np.clip(exp_gdp_val - ca_bal + rng.normal(0, 2), 5, 90), 1)
        trade_openness = round(exp_gdp_val + imp_gdp_val, 1)
        trade_bal = round(exp_gdp_val - imp_gdp_val, 2)

        # Current account
        ca = round(np.clip(ca_bal + rng.normal(0, 1.5), -20, 15), 2)

        # FDI
        fdi = round(np.clip(2.5 + rng.normal(0, 2), -3, 20), 2)
        if year in (2008, 2009, 2020): fdi *= 0.3

        # External debt
        ext = round(np.clip(ext_debt + rng.normal(0, 8) - yr_idx * 0.3, 5, 250), 1)

        # Remittances (higher for Southern Africa)
        rem_base = 15 if COUNTRIES[iso]["region"] == "Africa" else 2
        remit = round(max(0, rem_base + rng.normal(0, 3)), 2)
        if iso == "LSO": remit = round(max(10, 20 + rng.normal(0, 4)), 2)  # Lesotho historically high

        rows.append({
            "country_iso3":                  iso,
            "country_name":                  COUNTRY_NAMES[iso],
            "year":                          year,
            "indicator_id":                  None,  # filled below
            "gdp_per_capita_usd":            round(gdp_pc, 0),
            "gdp_growth_pct":                gdp_growth,
            "inflation_cpi_pct":             inflation,
            "general_govt_balance_pct_gdp":  fiscal_bal,
            "govt_debt_pct_gdp":             debt,
            "govt_revenue_pct_gdp":          rev,
            "govt_expenditure_pct_gdp":      exp,
            "interest_payments_pct_revenue": interest_rev,
            "unemployment_rate_pct":         unemp,
            "youth_unemployment_pct":        youth_unemp,
            "labour_force_participation_pct":lfp_val,
            "female_labour_participation_pct":female_lfp,
            "gdp_per_person_employed_usd":   lab_prod,
            "vulnerable_employment_pct":     vuln,
            "wage_salary_workers_pct":       wage_workers,
            "current_account_pct_gdp":       ca,
            "trade_balance_pct_gdp":         trade_bal,
            "exports_pct_gdp":               exp_gdp_val,
            "imports_pct_gdp":               imp_gdp_val,
            "trade_openness_pct_gdp":        trade_openness,
            "fdi_inflows_pct_gdp":           fdi,
            "external_debt_pct_gni":         ext,
            "remittances_pct_gdp":           remit,
        })

    return pd.DataFrame(rows)


def generate_all() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate wide and long format datasets for all countries."""
    frames = []
    for iso in COUNTRIES:
        frames.append(generate_country(iso))

    wide = pd.concat(frames, ignore_index=True)

    # Add metadata
    wide["group"]  = wide["country_iso3"].map(lambda x: COUNTRIES[x]["group"])
    wide["region"] = wide["country_iso3"].map(lambda x: COUNTRIES[x]["region"])
    wide["income"] = wide["country_iso3"].map(lambda x: COUNTRIES[x]["income"])
    wide["is_g7"]  = (wide["group"] == "G7").astype(int)
    wide["is_brics_oecd"] = wide["group"].str.contains("BRICS").astype(int)
    wide["is_southern_africa"] = wide["group"].str.contains("Southern").astype(int)

    # Add derived indicators
    wide["fiscal_stress_index"] = (
        wide["govt_debt_pct_gdp"].clip(0, 150) / 150 * 0.40 +
        wide["general_govt_balance_pct_gdp"].clip(-10, 0).abs() / 10 * 0.35 +
        wide["interest_payments_pct_revenue"].clip(0, 25) / 25 * 0.25
    ).round(3)

    wide["labour_health_score"] = (
        (1 - wide["unemployment_rate_pct"].clip(0, 25) / 25) * 0.30 +
        wide["labour_force_participation_pct"].clip(0, 100) / 100 * 0.25 +
        (1 - wide["vulnerable_employment_pct"].clip(0, 80) / 80) * 0.25 +
        (1 - wide["youth_unemployment_pct"].clip(0, 50) / 50) * 0.20
    ).round(3)

    wide["external_vulnerability_index"] = (
        wide["current_account_pct_gdp"].clip(-10, 0).abs() / 10 * 0.40 +
        wide["external_debt_pct_gni"].clip(0, 200) / 200 * 0.35 +
        (wide["fdi_inflows_pct_gdp"] < 0).astype(float) * 0.25
    ).round(3)

    wide["youth_unemp_premium"] = (
        wide["youth_unemployment_pct"] / wide["unemployment_rate_pct"].replace(0, np.nan)
    ).round(2)

    wide["gender_participation_gap"] = (
        wide["labour_force_participation_pct"] - wide["female_labour_participation_pct"]
    ).round(2)

    wide["decade"] = (wide["year"] // 10) * 10

    def period(y):
        if y < 2000: return "pre-2000"
        if y < 2007: return "pre-GFC"
        if y <= 2009: return "GFC"
        if y < 2020: return "recovery"
        if y <= 2021: return "pandemic"
        return "post-pandemic"

    wide["period"] = wide["year"].map(period)

    # Long format
    id_vars = ["country_iso3", "country_name", "year", "group", "region", "income",
               "is_g7", "is_brics_oecd", "is_southern_africa", "decade", "period"]
    value_vars = [c for c in wide.columns if c not in id_vars]
    long = wide.melt(id_vars=id_vars, value_vars=value_vars,
                     var_name="indicator_id", value_name="value")
    long = long.dropna(subset=["value"])

    return wide, long


if __name__ == "__main__":
    RAW_DIR = Path(__file__).parent.parent / "data" / "raw"
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    wide, long = generate_all()
    wide.to_csv(RAW_DIR / "wb_wide.csv", index=False)
    long.to_csv(RAW_DIR / "wb_raw_all.csv", index=False)
    print(f"✓ Wide: {wide.shape[0]:,} rows × {wide.shape[1]} cols")
    print(f"✓ Long: {len(long):,} records")
    print(f"✓ Countries: {wide['country_iso3'].nunique()}, Years: {wide['year'].min()}–{wide['year'].max()}")
    print(f"✓ Saved to {RAW_DIR}")
