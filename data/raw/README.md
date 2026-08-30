# data/raw/ — DHS Microdata (NOT tracked in git)

This folder is where you place the **raw DHS files you download locally**.
Nothing in this folder (except this README and `.gitkeep`) is ever committed —
`.gitignore` already blocks it. This is intentional and required by the
DHS Program Terms of Use.

## How to get the data (Tanzania DHS 2022, Standard DHS Phase 8)

1. Go to https://dhsprogram.com and create a free account (or log in).
2. Go to **Data → Download Datasets** (or "Survey Search").
3. Country: **Tanzania**. Survey: **Tanzania Demographic and Health Survey
   2022 (TDHS-MIS 2022)** — this is the Standard DHS, Phase 8 round.
4. Submit your **project description** (what you'll use the data for —
   e.g. "Portfolio/academic analysis of maternal and child health service
   utilization determinants in Tanzania"). Approval is usually within 1–3
   business days, sometimes instant.
5. Once approved, download these datasets in **Stata (.dta) format**:
   - **Individual Recode (IR)** — file code starts with `TZIR8` — women's
     file (ANC, delivery, insurance, wealth, education, region, etc.)
   - **Children's Recode (KR)** — file code starts with `TZKR8` — child
     immunization data
   - Also download the accompanying **.DO / .MAP recode files** — these
     are the variable dictionaries. Keep them here too for reference; they
     are gitignored automatically (`*.MAP` etc.).
6. Unzip the downloaded `.zip` into this folder, so you end up with e.g.:
   ```
   data/raw/TZIR8XFL.DTA
   data/raw/TZKR8XFL.DTA
   ```
   (Exact filename suffix depends on release version — confirm against
   your download.)

## Rules (do not skip this)

- **Never** move, copy, or commit any file from this folder into
  `data/processed/`, `dashboard/`, `reports/`, or git — except aggregated,
  non-identifiable summaries (see `data_dictionary.md` for what counts as
  safe to publish).
- **Never** upload these raw files to GitHub, Google Drive links you share
  publicly, or any dashboard export.
- If you switch computers, re-download from DHS directly — don't email/share
  the files to yourself or anyone else.
