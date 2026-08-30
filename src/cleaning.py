"""
Reusable cleaning / recoding functions for the TDHS 2022 IR (women's) file.
Column mapping follows data_dictionary.md — keep the two in sync.

Usage in a notebook:
    from src.cleaning import load_ir, recode_missing, build_derived_variables
    df = load_ir(IR_RAW_FILE)
    df = recode_missing(df)
    df = build_derived_variables(df)
"""
import pandas as pd
import numpy as np

# V024 region code -> name, confirmed against TZIR82FL.MAP (TDHS 2022)
REGION_LABELS = {
    1: "Dodoma", 2: "Arusha", 3: "Kilimanjaro", 4: "Tanga", 5: "Morogoro",
    6: "Pwani", 7: "Dar es Salaam", 8: "Lindi", 9: "Mtwara", 10: "Ruvuma",
    11: "Iringa", 12: "Mbeya", 13: "Singida", 14: "Tabora", 15: "Rukwa",
    16: "Kigoma", 17: "Shinyanga", 18: "Kagera", 19: "Mwanza", 20: "Mara",
    21: "Manyara", 22: "Njombe", 23: "Katavi", 24: "Simiyu", 25: "Geita",
    26: "Songwe", 51: "Kaskazini Unguja", 52: "Kusini Unguja",
    53: "Mjini Magharibi", 54: "Kaskazini Pemba", 55: "Kusini Pemba",
}

# this project's column name -> DHS variable code
IR_COLUMN_MAP = {
    "v024": "region",
    "v025": "residence",
    "v106": "education",
    "v190": "wealth_quintile",
    "v012": "age",
    "v481": "insurance",
    "v394": "distance_problem",
    "m14_1": "anc_visits",
    "m15_1": "delivery_place",
}

# DHS "don't know" / missing codes, per variable (see data_dictionary.md)
MISSING_CODE_MAP = {
    "insurance": [9],
    "distance_problem": [9],
    "delivery_place": [99],
}


def load_ir(path) -> pd.DataFrame:
    """Load the raw IR .DTA file and keep only the columns this project needs."""
    df = pd.read_stata(path, convert_categoricals=False)
    keep_cols = [c for c in IR_COLUMN_MAP if c in df.columns]
    missing = set(IR_COLUMN_MAP) - set(keep_cols)
    if missing:
        print(f"⚠️  Columns not found in file (check DHS variable names for this "
              f"survey round): {missing}")
    df = df[keep_cols].rename(columns=IR_COLUMN_MAP)
    return df


def recode_missing(df: pd.DataFrame) -> pd.DataFrame:
    """Replace DHS 'don't know'/missing codes with NaN, per data_dictionary.md."""
    df = df.copy()
    for col, codes in MISSING_CODE_MAP.items():
        if col in df.columns:
            n_before = df[col].isin(codes).sum()
            df.loc[df[col].isin(codes), col] = np.nan
            if n_before:
                print(f"{col}: recoded {n_before} missing-code values to NaN")

    if "anc_visits" in df.columns:
        n_outliers = (df["anc_visits"] > 20).sum()
        df.loc[df["anc_visits"] > 20, "anc_visits"] = np.nan
        if n_outliers:
            print(f"anc_visits: recoded {n_outliers} values >20 to NaN (invalid)")

    return df


def build_derived_variables(df: pd.DataFrame) -> pd.DataFrame:
    """Create anc_4plus and facility_delivery per data_dictionary.md.

    NOTE: confirm the exact category codes for `delivery_place` (m15_1)
    against the recode manual for this survey round before trusting
    `facility_delivery` — codes differ slightly between DHS phases.
    """
    df = df.copy()

    if "anc_visits" in df.columns:
        # BUGFIX: `(df["anc_visits"] >= 4)` on a float column evaluates NaN
        # comparisons as False (not NaN) — silently coding "unknown ANC
        # visits" as "did NOT complete 4+ visits". Here anc_visits is
        # missing for women with no birth in the recall period (m14_1 only
        # applies to women with a recent birth), so this previously
        # inflated the denominator with ~9,440 irrelevant rows and biased
        # anc_4plus_pct downward. Must explicitly re-null after casting,
        # exactly as facility_delivery already does below.
        df["anc_4plus"] = (df["anc_visits"] >= 4).astype("Int64")
        df.loc[df["anc_visits"].isna(), "anc_4plus"] = pd.NA

    if "delivery_place" in df.columns:
        # CONFIRMED against TZIR82FL.MAP (TDHS 2022, Phase 8):
        #   10-14 = home (11 respondent's home, 12 other home, 13 TBA
        #           premises, 14 on the way to hospital) -> NOT facility
        #   20-27 = public sector, 30-36 = private medical,
        #   40-47 = religious/voluntary -> facility
        #   96 = other (ambiguous, excluded from facility_delivery)
        #   99 = missing (already recoded to NaN in recode_missing)
        df["facility_delivery"] = (
            df["delivery_place"].between(20, 47)
        ).astype("Int64")
        df.loc[df["delivery_place"].isna(), "facility_delivery"] = pd.NA

    return df


def missingness_report(df: pd.DataFrame) -> pd.DataFrame:
    """% missing per column — paste this into data_dictionary.md as you clean."""
    return (
        df.isna().mean().mul(100).round(1)
        .rename("pct_missing").sort_values(ascending=False).to_frame()
    )


def region_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate to region level — this is the ONLY table safe to publish
    (data/processed/region_summary.csv), per DHS Terms of Use.
    """
    agg = df.groupby("region").agg(
        n=("region", "size"),
        anc_4plus_pct=("anc_4plus", lambda s: round(s.mean() * 100, 1)),
        facility_delivery_pct=("facility_delivery", lambda s: round(s.mean() * 100, 1)),
    ).reset_index()
    agg["region_name"] = agg["region"].map(REGION_LABELS)
    agg = agg[["region", "region_name", "n", "anc_4plus_pct", "facility_delivery_pct"]]
    return agg.sort_values("region_name")
