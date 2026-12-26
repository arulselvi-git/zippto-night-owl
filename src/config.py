"""Project paths and business rules, kept in one place."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
REPORTS_DIR = ROOT / "reports"
QUERIES_DIR = ROOT / "queries"
DOCS_DIR = ROOT / "docs"

DATA_URL = ("https://d2ufls9ug2ki79.cloudfront.net/uploaded/"
            "1797833337810-zippto_night_owl_v1.1.zip")
ZIP_PATH = RAW_DIR / "zippto_night_owl_v1.1.zip"
RAW_FILES = [
    "README.md", "questions.md", "orders.csv", "customers.csv", "stores.csv",
    "riders.csv", "experiment_assignment.csv", "cost_sheet.json",
    "cost_rider_by_hour.csv",
]

LAUNCH_IST = "2026-09-28 00:00:00"
NIGHT_END_HOUR = 4  # night is 00:00 (inclusive) to 04:00 (exclusive) IST
UTC_SOURCE = "legacy_pos"  # stamps end in "Z"
IST_SOURCE = "app"         # stamps have no zone and are already IST

CITY_MAP = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
