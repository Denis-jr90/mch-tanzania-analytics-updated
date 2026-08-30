"""
Comparative / inferential statistics for MCH outcome indicators.

Every function here takes individual-level data as input but returns only
AGGREGATED results (group counts, rates, confidence intervals, test
statistics) — never row-level output. Safe to print, plot, or paste into
a report.

Usage:
    from src.comparative_analysis import (
        proportion_ci, compare_two_groups, chi2_association,
        wealth_trend_test, odds_ratios_from_model,
    )
"""
import numpy as np
import pandas as pd
from scipy import stats


def proportion_ci(count: int, n: int, confidence: float = 0.95) -> tuple:
    """Wilson score interval for a binomial proportion (robust for small n
    and proportions near 0/100%, which plain normal-approximation CIs handle
    poorly — common with some regional subgroups in DHS data)."""
    if n == 0:
        return (np.nan, np.nan)
    p = count / n
    z = stats.norm.ppf(1 - (1 - confidence) / 2)
    denom = 1 + z**2 / n
    centre = p + z**2 / (2 * n)
    adj = z * np.sqrt((p * (1 - p) + z**2 / (4 * n)) / n)
    low = (centre - adj) / denom
    high = (centre + adj) / denom
    return (max(0, low) * 100, min(1, high) * 100)


def compare_two_groups(df: pd.DataFrame, group_col: str, outcome_col: str) -> pd.DataFrame:
    """Rate + 95% CI per group, plus a chi-square test of association
    between group_col and outcome_col. Returns a summary DataFrame; prints
    the test result.
    """
    sub = df[[group_col, outcome_col]].dropna()
    rows = []
    for g, gdf in sub.groupby(group_col):
        n = len(gdf)
        count = int(gdf[outcome_col].sum())
        low, high = proportion_ci(count, n)
        rows.append({"group": g, "n": n, "rate_pct": round(count / n * 100, 1),
                      "ci_low": round(low, 1), "ci_high": round(high, 1)})
    summary = pd.DataFrame(rows)

    table = pd.crosstab(sub[group_col], sub[outcome_col])
    chi2, p, dof, _ = stats.chi2_contingency(table)
    n_total = table.sum().sum()
    cramers_v = np.sqrt(chi2 / (n_total * (min(table.shape) - 1)))
    print(f"Chi-square test ({group_col} vs {outcome_col}): "
          f"chi2={chi2:.2f}, dof={dof}, p={p:.4g}, Cramér's V={cramers_v:.3f}")
    summary.attrs["chi2"] = chi2
    summary.attrs["p_value"] = p
    summary.attrs["cramers_v"] = cramers_v
    return summary


def chi2_association(df: pd.DataFrame, group_col: str, outcome_col: str) -> dict:
    """Chi-square test of independence + Cramér's V effect size only
    (no per-group breakdown — use compare_two_groups for that)."""
    sub = df[[group_col, outcome_col]].dropna()
    table = pd.crosstab(sub[group_col], sub[outcome_col])
    chi2, p, dof, _ = stats.chi2_contingency(table)
    n_total = table.sum().sum()
    cramers_v = np.sqrt(chi2 / (n_total * (min(table.shape) - 1)))
    return {"chi2": chi2, "dof": dof, "p_value": p, "cramers_v": cramers_v, "n": int(n_total)}


def wealth_trend_test(df: pd.DataFrame, ordinal_col: str, outcome_col: str) -> dict:
    """Cochran-Armitage trend test — is there a monotonic trend in the
    outcome rate across an ordered variable (e.g. wealth quintile 1-5)?
    More appropriate than a plain chi-square here because wealth quintile
    is ordinal, not nominal, and DHS literature consistently expects a
    monotonic wealth gradient in service utilization.
    """
    sub = df[[ordinal_col, outcome_col]].dropna().sort_values(ordinal_col)
    groups = sub[ordinal_col].unique()
    groups.sort()
    ns = sub.groupby(ordinal_col)[outcome_col].count().reindex(groups).values
    counts = sub.groupby(ordinal_col)[outcome_col].sum().reindex(groups).values
    scores = np.arange(1, len(groups) + 1)

    N = ns.sum()
    p_bar = counts.sum() / N
    # Standard Cochran-Armitage trend statistic
    T = np.sum(scores * (counts - ns * p_bar))
    var_T = p_bar * (1 - p_bar) * (np.sum(ns * scores**2) - (np.sum(ns * scores))**2 / N)
    z = T / np.sqrt(var_T)
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))

    rates = (counts / ns * 100).round(1)
    direction = "increasing" if rates[-1] > rates[0] else "decreasing"
    print(f"Cochran-Armitage trend test ({ordinal_col} -> {outcome_col}): "
          f"z={z:.2f}, p={p_value:.4g} ({direction} trend, "
          f"{rates[0]}% -> {rates[-1]}%)")
    return {"z": z, "p_value": p_value, "direction": direction,
            "rate_first": rates[0], "rate_last": rates[-1]}


def group_rate_table(df: pd.DataFrame, group_col: str, outcome_col: str) -> pd.DataFrame:
    """Simple aggregated rate + CI table per group, no test — used to feed
    plot_wealth_gradient / plot_urban_rural directly.
    """
    sub = df[[group_col, outcome_col]].dropna()
    rows = []
    for g, gdf in sub.groupby(group_col):
        n = len(gdf)
        count = int(gdf[outcome_col].sum())
        low, high = proportion_ci(count, n)
        rows.append({group_col: g, "n": n, "rate_pct": round(count / n * 100, 1),
                      "ci_low": round(low, 1), "ci_high": round(high, 1)})
    return pd.DataFrame(rows)


def odds_ratios_from_model(fitted_model, drop_intercept: bool = True) -> pd.DataFrame:
    """Convert a fitted statsmodels logit result into a tidy odds-ratio
    table with 95% CI, ready for plot_odds_ratio_forest / a report table.
    """
    params = fitted_model.params
    conf = fitted_model.conf_int()
    conf.columns = ["ci_low", "ci_high"]
    df = pd.DataFrame({
        "term": params.index,
        "odds_ratio": np.exp(params.values),
        "ci_low": np.exp(conf["ci_low"].values),
        "ci_high": np.exp(conf["ci_high"].values),
        "p_value": fitted_model.pvalues.values,
    })
    if drop_intercept:
        df = df[~df["term"].str.contains("Intercept")]
    return df.reset_index(drop=True)
