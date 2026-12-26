"""Profile every raw file and write the data quality report and diagnostics."""
import json

import pandas as pd

from config import CITY_MAP, RAW_DIR, REPORTS_DIR, UTC_SOURCE

PRIMARY_KEYS = {
    "orders.csv": ["order_id"], "customers.csv": ["customer_id"],
    "stores.csv": ["store_id"], "riders.csv": ["rider_id"],
    "experiment_assignment.csv": ["customer_id"],
    "cost_rider_by_hour.csv": ["hour"],
}


def read_raw(name: str) -> pd.DataFrame:
    path = RAW_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run: python src/download_data.py")
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def profile_columns() -> pd.DataFrame:
    rows = []
    for name, key in PRIMARY_KEYS.items():
        frame = read_raw(name)
        typed = pd.read_csv(RAW_DIR / name)
        for column in frame.columns:
            rows.append({
                "file": name, "column": column, "dtype": str(typed[column].dtype),
                "rows": len(frame), "missing": int((frame[column] == "").sum()),
                "unique": int(frame[column].nunique()),
                "primary_key": column in key,
                "full_duplicate_rows_in_file": int(frame.duplicated().sum()),
                "duplicate_key_rows_in_file": int(frame.duplicated(key).sum()),
            })
    return pd.DataFrame(rows)


def diagnose() -> dict:
    orders = read_raw("orders.csv")
    stores, customers, riders = (read_raw(f) for f in
                                 ("stores.csv", "customers.csv", "riders.csv"))
    is_refund = orders.status == "REFUNDED"
    gmv = pd.to_numeric(orders.gmv, errors="coerce")
    is_utc = orders.created_at.str.endswith("Z")
    base_id = orders.order_id.str.replace(r"-R$", "", regex=True)
    delivered_ids = set(orders.order_id[orders.status == "DELIVERED"])
    with open(RAW_DIR / "cost_sheet.json", encoding="utf-8") as handle:
        cost_sheet = json.load(handle)
    return {
        "order_rows": len(orders),
        "status_counts": orders.status.value_counts().to_dict(),
        "source_counts": orders.source_system.value_counts().to_dict(),
        "utc_stamped_rows": int(is_utc.sum()),
        "rows_breaking_timezone_rule": int((is_utc != (orders.source_system == UTC_SOURCE)).sum()),
        "exact_duplicate_rows": int(orders.duplicated().sum()),
        "duplicate_order_id_rows": int(orders.duplicated(["order_id"]).sum()),
        "test_rows": int((orders.is_test == "True").sum()),
        "city_spellings": orders.city.value_counts().to_dict(),
        "unmapped_city_rows": int((~orders.city.str.strip().str.lower().isin(CITY_MAP)).sum()),
        "missing_delivered_minutes_by_status":
            orders.status[orders.delivered_minutes == ""].value_counts().to_dict(),
        "invalid_amounts": {
            "non_numeric_gmv": int(gmv.isna().sum()),
            "non_refund_gmv_not_positive": int((~is_refund & (gmv <= 0)).sum()),
            "refund_gmv_not_negative": int((is_refund & (gmv >= 0)).sum()),
        },
        "orphan_foreign_keys": {
            "store_id": int((~orders.store_id.isin(stores.store_id)).sum()),
            "rider_id": int((~orders.rider_id.isin(riders.rider_id)).sum()),
            "customer_id (test account only expected)":
                int((~orders.customer_id.isin(customers.customer_id)).sum()),
        },
        "refund_rows_without_delivered_order":
            int((is_refund & ~base_id.isin(delivered_ids)).sum()),
        "cost_sheet": cost_sheet,
        "experiment_groups":
            read_raw("experiment_assignment.csv").experiment_group.value_counts().to_dict(),
    }


def main() -> None:
    REPORTS_DIR.mkdir(exist_ok=True)
    profile_columns().to_csv(REPORTS_DIR / "data_quality_report.csv", index=False)
    diagnostics = diagnose()
    (REPORTS_DIR / "initial_diagnostics.json").write_text(
        json.dumps(diagnostics, indent=2), encoding="utf-8")
    print(json.dumps(diagnostics, indent=2))


if __name__ == "__main__":
    main()
