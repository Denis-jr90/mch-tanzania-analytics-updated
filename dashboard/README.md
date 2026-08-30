# dashboard/

Power BI `.pbix` file and exported visuals go here.

**Connect Power BI only to `data/processed/region_summary.csv`**
(or other aggregated files) — never to `data/raw/` or the individual-level
parquet file. This keeps the published dashboard compliant with DHS Terms
of Use (no row-level data, no way to re-derive an individual respondent).

When you publish the report to Power BI Service, double-check the
underlying dataset in "Data source settings" before sharing the link.
