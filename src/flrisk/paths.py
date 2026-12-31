from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
HURDAT_PATH = RAW_DIR / "hurdat2-1851-2025-092326.txt"
COUNTY_PATH = RAW_DIR / "cb_2024_us_county_500k.zip"
