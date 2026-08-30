"""
Reusable plotting functions for the TDHS 2022 MCH analysis.

IMPORTANT — DHS Terms of Use compliance:
Every function here plots either (a) data already aggregated to region/
group level, or (b) individual-level data collapsed to a mean/rate/CI
INSIDE the function before drawing. No function returns or exposes
row-level records. Figures are saved as PNG to reports/figures/ — safe
to commit and publish (see .gitignore, which still blocks raw data).

Usage in a notebook:
    from src.visualization import (
        plot_region_bar, plot_urban_rural, plot_wealth_gradient,
        plot_odds_ratio_forest, plot_indicator_relationship,
    )
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

sns.set_theme(style="whitegrid", context="talk")
PALETTE = "crest"


def _save(fig, save_path):
    if save_path is not None:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=200, bbox_inches="tight")
        print(f"Saved: {save_path}")
    return fig


def plot_region_bar(region_summary_df: pd.DataFrame, metric: str,
                     title: str, ylabel: str, save_path=None):
    """Horizontal bar chart of one indicator by region, sorted descending.

    region_summary_df must already be aggregated (e.g. src.cleaning.region_summary
    output) — one row per region, not per respondent.
    """
    data = region_summary_df.sort_values(metric, ascending=True)
    fig, ax = plt.subplots(figsize=(9, 11))
    colors = sns.color_palette(PALETTE, len(data))
    ax.barh(data["region_name"], data[metric], color=colors)
    ax.set_xlabel(ylabel)
    ax.set_title(title, fontsize=16, fontweight="bold")
    national_mean = data[metric].mean()
    ax.axvline(national_mean, color="firebrick", linestyle="--", linewidth=1.5,
               label=f"National avg = {national_mean:.1f}%")
    ax.legend(loc="lower right", fontsize=11)
    fig.tight_layout()
    return _save(fig, save_path)


def plot_urban_rural(summary_df: pd.DataFrame, outcome_label: str, save_path=None):
    """Bar chart comparing an outcome rate between two groups (e.g. urban/rural).

    summary_df: output of comparative_analysis.compare_two_groups() or
    group_rate_table() — first column is the group label, plus
    [n, rate_pct, ci_low, ci_high].
    """
    group_col = summary_df.columns[0]
    fig, ax = plt.subplots(figsize=(6, 6))
    colors = sns.color_palette(PALETTE, len(summary_df))
    bars = ax.bar(summary_df[group_col].astype(str), summary_df["rate_pct"], color=colors,
                   yerr=[summary_df["rate_pct"] - summary_df["ci_low"],
                         summary_df["ci_high"] - summary_df["rate_pct"]],
                   capsize=8)
    for bar, n in zip(bars, summary_df["n"]):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.5,
                f"n={n:,}", ha="center", fontsize=10)
    ax.set_ylabel(f"{outcome_label} (%)")
    ax.set_title(f"{outcome_label}: Urban vs Rural", fontsize=15, fontweight="bold")
    ax.set_ylim(0, max(summary_df["ci_high"]) * 1.2)
    fig.tight_layout()
    return _save(fig, save_path)


def plot_wealth_gradient(summary_df: pd.DataFrame, outcome_label: str, save_path=None):
    """Line chart of an outcome rate across wealth quintiles, with 95% CI band.

    summary_df: columns [wealth_quintile, n, rate_pct, ci_low, ci_high],
    one row per quintile (1=poorest .. 5=richest).
    """
    fig, ax = plt.subplots(figsize=(8, 6))
    x = summary_df["wealth_quintile"]
    ax.plot(x, summary_df["rate_pct"], marker="o", linewidth=2.5, color="#2a6f97")
    ax.fill_between(x, summary_df["ci_low"], summary_df["ci_high"],
                     alpha=0.2, color="#2a6f97")
    ax.set_xticks(x)
    ax.set_xticklabels(["1\n(Poorest)", "2", "3", "4", "5\n(Richest)"])
    ax.set_ylabel(f"{outcome_label} (%)")
    ax.set_xlabel("Wealth quintile")
    ax.set_title(f"{outcome_label} by Wealth Quintile", fontsize=15, fontweight="bold")
    fig.tight_layout()
    return _save(fig, save_path)


def plot_odds_ratio_forest(odds_df: pd.DataFrame, title: str, save_path=None):
    """Forest plot of odds ratios with 95% CI.

    odds_df: columns [term, odds_ratio, ci_low, ci_high], one row per
    predictor level (e.g. from a fitted statsmodels logit model).
    """
    data = odds_df.sort_values("odds_ratio")
    fig, ax = plt.subplots(figsize=(8, max(4, 0.5 * len(data))))
    y = np.arange(len(data))
    ax.errorbar(data["odds_ratio"], y,
                xerr=[data["odds_ratio"] - data["ci_low"], data["ci_high"] - data["odds_ratio"]],
                fmt="o", color="#264653", ecolor="#a8a8a8", capsize=4, markersize=7)
    ax.axvline(1, color="firebrick", linestyle="--", linewidth=1.2)
    ax.set_yticks(y)
    ax.set_yticklabels(data["term"])
    ax.set_xlabel("Odds ratio (95% CI)")
    ax.set_title(title, fontsize=15, fontweight="bold")
    fig.tight_layout()
    return _save(fig, save_path)


def plot_indicator_relationship(region_summary_df: pd.DataFrame, x: str, y: str,
                                 x_label: str, y_label: str, save_path=None):
    """Region-level scatter showing how two aggregate service indicators relate
    (e.g. ANC4+ completion vs facility delivery), with a fitted trend line and
    region labels. Purely aggregate — no individual records used or shown.
    """
    fig, ax = plt.subplots(figsize=(9, 8))
    ax.scatter(region_summary_df[x], region_summary_df[y],
               s=region_summary_df["n"] / 8, alpha=0.75, color="#2a6f97",
               edgecolor="white")
    for _, row in region_summary_df.iterrows():
        ax.annotate(row["region_name"], (row[x], row[y]), fontsize=8,
                    xytext=(4, 4), textcoords="offset points")
    if len(region_summary_df) >= 3:
        coeffs = np.polyfit(region_summary_df[x], region_summary_df[y], 1)
        xs = np.linspace(region_summary_df[x].min(), region_summary_df[x].max(), 50)
        ax.plot(xs, np.polyval(coeffs, xs), color="firebrick", linestyle="--",
                linewidth=1.5, label="Regional trend")
        r = np.corrcoef(region_summary_df[x], region_summary_df[y])[0, 1]
        ax.text(0.03, 0.95, f"r = {r:.2f}", transform=ax.transAxes, fontsize=12,
                fontweight="bold", va="top")
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.set_title(f"{y_label} vs {x_label} — regional pattern (bubble size = n)",
                 fontsize=14, fontweight="bold")
    ax.legend(loc="lower right")
    fig.tight_layout()
    return _save(fig, save_path)
