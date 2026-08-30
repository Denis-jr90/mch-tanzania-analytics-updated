# Data Dictionary

Update this file as variables are finalized during `01_data_cleaning.ipynb`.
DHS variable codes shift slightly between survey rounds — always confirm
against the `.DO`/`.MAP` recode manual included with your DHS download.

## Individual Recode (IR) — Women's File

| Variable (this project) | DHS code | Label | Type | Coding | Missingness handling |
|---|---|---|---|---|---|
| region | v024 | Region | Categorical | 1-26=Mainland, 51-55=Zanzibar | Crosswalk to names in `src/cleaning.py::REGION_LABELS`, confirmed against TZIR82FL.MAP |
| residence | v025 | Type of residence | Binary | 1=Urban, 2=Rural | — |
| education | v106 | Highest education level | Ordinal | 0=None, 1=Primary, 2=Secondary, 3=Higher | — |
| wealth_quintile | v190 | Wealth index quintile | Ordinal | 1=Poorest … 5=Richest | — |
| age | v012 | Respondent's age | Numeric | 15–49 years | — |
| insurance | v481 | Covered by health insurance | Categorical | 0=No, 1=Yes, 9=DK→NaN | 9 recoded to NaN |
| distance_problem | v394 | Distance to facility is a big problem | Binary | 1=Yes, 2=No, 9=DK→NaN | 9 recoded to NaN |
| anc_visits | m14_1 | Number of ANC visits | Numeric | 0–20 (>20 treated as invalid) | Outliers >20 → NaN |
| anc_4plus | *derived* | Completed ≥4 ANC visits | Binary | 0/1 | Derived from anc_visits |
| delivery_place | m15_1 | Place of delivery | Categorical | 10-14=Home, 20-27=Public, 30-36=Private medical, 40-47=Religious/voluntary, 96=Other, 99=Missing (confirmed against TZIR82FL.MAP) | 99 recoded to NaN |
| facility_delivery | *derived* | Delivered at health facility | Binary | 0/1 | 1 if delivery_place in 20-47 (public/private/religious facility), 0 if 10-14 (home) or 96 (other), NaN if missing |

## Children's Recode (KR) — Child Immunization

| Variable (this project) | DHS code | Label | Type | Coding | Missingness handling |
|---|---|---|---|---|---|
| fully_vaccinated | *derived* | Child fully vaccinated (by card/recall) | Binary | 0/1 | To be defined once KR variables confirmed |

## Derived / Output Files

| File | Level | Contents | Public? |
|---|---|---|---|
| `data/processed/ir_cleaned_individual.parquet` | Individual | Cleaned individual-level data | **No — local only** |
| `data/processed/region_summary.csv` | Region | n, ANC4+ %, facility delivery %, vaccination % per region | **Yes — safe to publish/dashboard** |

## Cleaning log (TDHS 2022, run on real data)

- IR file: 15,254 women, 6,379 raw columns (9 kept for this project).
- `anc_visits` / `delivery_place` are ~62% missing — **this is an expected
  DHS skip pattern** (m14_1/m15_1 are only asked about the respondent's
  most recent birth in a defined recall period), not a data quality
  problem. Do not attempt to impute these as if missing-at-random.
- 22 `anc_visits` values >20 recoded to NaN as invalid entries.
- `region_summary.csv` regenerated with real data: smallest region n=362
  (Lindi) — well above disclosure-risk thresholds, safe to publish as-is.

## Notes

- All "don't know" / missing DHS codes (commonly 8, 9, 98, 99, 998, 999
  depending on field width) must be explicitly recoded to `NaN`, not left as
  numeric values.
- Log the % missing per variable before and after cleaning in this file.
- Any variable dropped entirely (too much missingness, not available this
  survey round) should be recorded here with the reason.
