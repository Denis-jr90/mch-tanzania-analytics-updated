"""
Auto-generates a PDF report: for every analysis section, embeds the chart
plus a narrative explaining, in plain scientific language, why the pattern
looks the way it does — grounded in the actual computed statistics (p-value,
effect size, CI, direction), not invented numbers.

Only aggregated figures and summary statistics go into the PDF — never
individual records — consistent with DHS Terms of Use.

Usage:
    from src.report_generator import ReportBuilder

    report = ReportBuilder(
        "reports/Analytical_Report.pdf",
        title="Maternal & Child Health Service Utilization in Tanzania",
        subtitle="TDHS 2022 — Comparative & Statistical Analysis",
    )
    report.add_section(
        heading="Regional disparities in facility delivery",
        figure_path="reports/figures/region_facility_delivery.png",
        stats={"chi2": 142.3, "p_value": 0.0001, "cramers_v": 0.18},
        narrative=interpret_regional_disparity(stats_dict),
    )
    report.save()
"""
from datetime import date
from pathlib import Path

from fpdf import FPDF

# fpdf2's core Helvetica font only supports latin-1. Narrative text (ours or
# anything pasted in later) may contain smart quotes/dashes that break PDF
# generation with an unhelpful traceback — normalize them up front instead.
_UNICODE_REPLACEMENTS = {
    "\u2014": "-", "\u2013": "-", "\u2018": "'", "\u2019": "'",
    "\u201c": '"', "\u201d": '"', "\u2026": "...", "\u00e9": "e",
    "\u2212": "-",
}


def _ascii_safe(text: str) -> str:
    text = str(text)
    for bad, good in _UNICODE_REPLACEMENTS.items():
        text = text.replace(bad, good)
    return text.encode("latin-1", "replace").decode("latin-1")


class ReportBuilder:
    def __init__(self, output_path, title: str, subtitle: str = ""):
        self.output_path = Path(output_path)
        self.pdf = FPDF(orientation="P", unit="mm", format="A4")
        self.pdf.set_auto_page_break(auto=True, margin=18)
        self._cover(title, subtitle)

    def _mcell(self, h, text, **kwargs):
        """multi_cell wrapper that always resets the cursor to the left
        margin afterward — this fpdf2 version otherwise leaves x at the end
        of the last line, which breaks the very next cell/multi_cell call.
        """
        kwargs.setdefault("new_x", "LMARGIN")
        kwargs.setdefault("new_y", "NEXT")
        self.pdf.multi_cell(0, h, _ascii_safe(text), **kwargs)

    def _cover(self, title, subtitle):
        self.pdf.add_page()
        self.pdf.set_font("Helvetica", "B", 20)
        self._mcell(12, title)
        if subtitle:
            self.pdf.set_font("Helvetica", "", 13)
            self.pdf.set_text_color(90, 90, 90)
            self._mcell(8, subtitle)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.set_font("Helvetica", "I", 10)
        self.pdf.ln(4)
        self._mcell(6, f"Generated: {date.today().isoformat()}")
        self.pdf.ln(2)
        self.pdf.set_font("Helvetica", "", 10)
        self._mcell(
            6,
            "Source: Tanzania Demographic and Health Survey 2022 (TDHS 2022, "
            "DHS Program). All results in this report are aggregated to "
            "region or subgroup level. No individual-level records are "
            "included, per DHS Program Terms of Use."
        )

    def add_section(self, heading: str, narrative: str, figure_path=None,
                     stats: dict = None, table=None):
        self.pdf.add_page()
        self.pdf.set_font("Helvetica", "B", 15)
        self._mcell(9, heading)
        self.pdf.ln(1)

        if figure_path and Path(figure_path).exists():
            # width 170mm fits an A4 page with margins; center it
            self.pdf.image(str(figure_path), x=20, w=170)
            self.pdf.ln(3)

        if stats:
            self.pdf.set_font("Helvetica", "B", 11)
            self.pdf.cell(0, 7, "Statistical summary", new_x="LMARGIN", new_y="NEXT")
            self.pdf.set_font("Helvetica", "", 10)
            for key, val in stats.items():
                if isinstance(val, float):
                    val = f"{val:.4g}"
                self.pdf.cell(0, 6, _ascii_safe(f"  {key}: {val}"),
                              new_x="LMARGIN", new_y="NEXT")
            self.pdf.ln(2)

        if table is not None:
            self._add_table(table)

        self.pdf.set_font("Helvetica", "B", 11)
        self.pdf.cell(0, 7, "Interpretation", new_x="LMARGIN", new_y="NEXT")
        self.pdf.set_font("Helvetica", "", 10.5)
        self._mcell(6, narrative)

    def _add_table(self, df, col_width=None):
        self.pdf.set_font("Helvetica", "B", 9)
        n_cols = len(df.columns)
        col_width = col_width or (170 / n_cols)
        for col in df.columns:
            self.pdf.cell(col_width, 7, _ascii_safe(col), border=1)
        self.pdf.ln()
        self.pdf.set_font("Helvetica", "", 9)
        for _, row in df.iterrows():
            for val in row:
                self.pdf.cell(col_width, 6.5, _ascii_safe(val), border=1)
            self.pdf.ln()
        self.pdf.ln(3)

    def save(self):
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.pdf.output(str(self.output_path))
        print(f"Report saved: {self.output_path}")


# ---------------------------------------------------------------------------
# Narrative templates — plug computed statistics into established public
# health explanations for *why* a pattern is plausible. These describe
# well-documented mechanisms in MCH literature (distance/cost barriers,
# health literacy, facility density) as candidate explanations, not proven
# causal claims from this dataset alone — the wording says so explicitly.
# ---------------------------------------------------------------------------

def interpret_regional_disparity(stats: dict, top_region: str, bottom_region: str,
                                  top_rate: float, bottom_rate: float, indicator: str) -> str:
    sig = "statistically significant" if stats["p_value"] < 0.05 else "not statistically significant"
    strength = ("a weak", "a moderate", "a fairly strong")[
        0 if stats["cramers_v"] < 0.1 else (1 if stats["cramers_v"] < 0.3 else 2)
    ]
    return (
        f"{top_region} recorded the highest rate of {indicator} ({top_rate}%), "
        f"compared with {bottom_region} at {bottom_rate}%. A chi-square test of "
        f"association between region and {indicator} is {sig} "
        f"(chi2={stats['chi2']:.1f}, p={stats['p_value']:.4g}), with {strength} "
        f"effect size (Cramer's V = {stats['cramers_v']:.2f}).\n\n"
        "Plausible drivers commonly cited in DHS-based MCH literature for this "
        "kind of regional gap include: differences in the density and "
        "distribution of health facilities, road and transport infrastructure "
        "affecting how easily women reach a facility in time for delivery, "
        "and regional variation in average household wealth and education, "
        "both of which independently predict service use (see the wealth and "
        "urban/rural sections below). This cross-sectional comparison shows "
        "association, not proof of a single cause -- regions differ on many "
        "correlated factors at once."
    )


def interpret_urban_rural(stats: dict, summary_df, outcome_label: str) -> str:
    sig = "statistically significant" if stats["p_value"] < 0.05 else "not statistically significant"
    gap_note = ""
    if len(summary_df) == 2:
        gap = abs(summary_df["rate_pct"].iloc[0] - summary_df["rate_pct"].iloc[1])
        gap_note = f" The absolute gap between groups is {gap:.1f} percentage points."
    return (
        f"The urban/rural difference in {outcome_label} is {sig} "
        f"(p={stats['p_value']:.4g}, Cramer's V={stats['cramers_v']:.2f})."
        f"{gap_note}\n\n"
        "This pattern is consistent with the well-established urban health "
        "advantage seen across most DHS countries: urban residents are "
        "typically closer to health facilities, face lower transport cost "
        "and time burden, and are more often reached by outreach and health "
        "promotion campaigns. Rural gaps often narrow where community health "
        "worker programs or mobile outreach clinics operate -- a useful "
        "follow-up would be to check whether specific rural regions with "
        "outreach programs deviate from this national pattern."
    )


def interpret_wealth_gradient(trend: dict, outcome_label: str) -> str:
    sig = "a statistically significant" if trend["p_value"] < 0.05 else "no statistically significant"
    return (
        f"There is {sig} monotonic trend in {outcome_label} across wealth "
        f"quintiles (Cochran-Armitage z={trend['z']:.2f}, p={trend['p_value']:.4g}), "
        f"moving from {trend['rate_first']}% in the poorest quintile to "
        f"{trend['rate_last']}% in the richest.\n\n"
        "A wealth gradient in MCH service use is one of the most consistent "
        "findings across DHS surveys worldwide. It typically reflects direct "
        "costs (transport, informal facility fees, lost income from time "
        "away from work), indirect costs (ability to pre-arrange transport "
        "or emergency funds), and correlation between household wealth and "
        "maternal education, which independently raises health-seeking "
        "behaviour. Because wealth, education, and urban residence are "
        "themselves correlated, the logistic regression in the statistical "
        "analysis notebook is what isolates wealth's association while "
        "holding the others constant."
    )


def interpret_indicator_relationship(r: float, x_label: str, y_label: str) -> str:
    direction = "positive" if r > 0 else "negative"
    strength = "weak" if abs(r) < 0.3 else ("moderate" if abs(r) < 0.6 else "strong")
    return (
        f"Across regions, {x_label} and {y_label} show a {strength} {direction} "
        f"relationship (r={r:.2f}). Regions that perform well on one maternal "
        f"health service indicator tend to perform similarly on the other.\n\n"
        "This is expected because both indicators are shaped by overlapping "
        "structural factors -- facility access, referral systems, and "
        "community health worker coverage tend to move together rather than "
        "affecting a single service in isolation. A region far off the trend "
        "line (performing much better on one indicator than the other) is a "
        "useful flag for a targeted follow-up: it suggests something specific "
        "to that one service (e.g. a stockout, staffing gap, or a successful "
        "single-service campaign) rather than a general access problem."
    )
