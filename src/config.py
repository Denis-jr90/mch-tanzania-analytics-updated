"""
Central place for project file paths, so notebooks never hardcode strings.
Import in notebooks with:  from src.config import RAW_DIR, PROCESSED_DIR
"""
from pathlib import Path

# Project root = one level up from src/
ROOT_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
EXTERNAL_DIR = DATA_DIR / "external"

REPORTS_DIR = ROOT_DIR / "reports"
DASHBOARD_DIR = ROOT_DIR / "dashboard"

# TDHS 2022 (Standard DHS Phase 8) — confirmed filenames from your download
IR_RAW_FILE = RAW_DIR / "TZIR82FL.DTA"   # Individual (women's) recode — 6,379 cols
KR_RAW_FILE = RAW_DIR / "TZKR82FL.DTA"   # Children's recode — 1,324 cols

# Missing-value codes commonly used across DHS variables (check field width
# per variable in the recode manual — some are 8/98/998, others 9/99/999)
DHS_MISSING_CODES = [8, 9, 98, 99, 998, 999]
