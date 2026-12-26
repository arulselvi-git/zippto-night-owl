"""Clean raw orders. Raw files are read only; every dropped row is logged."""
import json

import pandas as pd

from config import (CITY_MAP, IST_SOURCE, LAUNCH_IST, NIGHT_END_HOUR,
                    PROCESSED_DIR, REPORTS_DIR, UTC_SOURCE)
from inspect_data import read_raw

IST_OFFSET = pd.Timedelta(hours=5, minutes=30)
MONEY = ["gmv", "discount", "delivery_fee"]


def to_ist(created_at: pd.Series, source: pd.Series) -> pd.Series:
    """Shift only UTC (legacy_pos) stamps; app stamps are already IST."""
    unknown = set(source) - {UTC_SOURCE, IST_SOURCE}
    if unknown:
        raise ValueError(f"Unknown source_system: {unknown}")
    if (created_at.str.endswith("Z") != (source == UTC_SOURCE)).any():
        raise ValueError("Timestamp format does not match source_system")
    stamps = pd.to_datetime(created_at.str.replace("T", " ").str.rstrip("Z"),
                            format="%Y-%m-%d %H:%M:%S")
    return stamps.where(source != UTC_SOURCE, stamps + IST_OFFSET)


def add_time_flags(orders: pd.DataFrame) -> pd.DataFrame:
    out = orders.copy()
    out["order_date_ist"] = out.created_at_ist.dt.date
    out["hour_ist"] = out.created_at_ist.dt.hour
    out["is_night"] = out.hour_ist < NIGHT_END_HOUR
    out["since_launch"] = out.created_at_ist >= pd.Timestamp(LAUNCH_IST)
    return out


def standardise(raw: pd.DataFrame) -> pd.DataFrame:
    out = raw.copy()
    out.insert(0, "raw_row", range(2, len(out) + 2))  # line number in the CSV
    out["city_raw"] = out.city
    out["city"] = out.city.str.strip().str.lower().map(CITY_MAP)
    if out.city.isna().any():
        raise ValueError(f"Unmapped city: {out.city_raw[out.city.isna()].unique()}")
    out["created_at_ist"] = to_ist(out.created_at, out.source_system)
    for column in MONEY + ["promised_minutes", "delivered_minutes"]:
        out[column] = pd.to_numeric(out[column].replace("", None), errors="raise")
    out["is_test"] = out.is_test.map({"True": True, "False": False})
    if out.is_test.isna().any():
        raise ValueError("Unexpected is_test value")
    return out


def remove_duplicates(orders: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One row per (order_id, status). Copies must agree on every business field."""
    key = ["order_id", "status"]
    business = ["customer_id", "store_id", "rider_id", "city", "created_at_ist",
                "promo_code", "promised_minutes", "delivered_minutes", "is_test"] + MONEY
    copies = orders[orders.duplicated(key, keep=False)]
    conflicts = copies.groupby(key)[business].nunique(dropna=False).gt(1)
    if conflicts.any().any():
        raise ValueError("Duplicate rows disagree; review before removing them")
    # Keep the app copy when both sources exist.
    ordered = orders.sort_values(["source_system", "raw_row"])
    mask = ordered.duplicated(key, keep="first")
    removed = ordered[mask].copy()
    raw_columns = [c for c in orders.columns if c not in ("raw_row", "city", "created_at_ist")]
    exact = removed.duplicated(raw_columns) | removed[raw_columns].apply(tuple, axis=1).isin(
        set(ordered[~mask][raw_columns].apply(tuple, axis=1)))
    removed["reason"] = exact.map({True: "duplicate: exact copy",
                                   False: "duplicate: same order, different source/city text"})
    return ordered[~mask].sort_values("raw_row"), removed


def clean(raw: pd.DataFrame) -> dict[str, pd.DataFrame]:
    unique, duplicates = remove_duplicates(standardise(raw))
    test_mask = unique.is_test | (unique.customer_id == "C_TEST_QA")
    tests = unique[test_mask].assign(reason="test order")
    real = unique[~test_mask]
    cancelled = real[real.status == "CANCELLED"].assign(reason="cancelled, not delivered")
    delivered = real[real.status == "DELIVERED"]
    refunds = real[real.status == "REFUNDED"].copy()
    if len(delivered) + len(cancelled) + len(refunds) != len(real):
        raise ValueError("Unknown order status present")

    refunds["original_order_id"] = refunds.order_id.str.replace(r"-R$", "", regex=True)
    if not refunds.original_order_id.isin(delivered.order_id).all():
        raise ValueError("Refund without a delivered order")
    refunds["refund_amount"] = -refunds.gmv
    per_order = refunds.groupby("original_order_id").refund_amount.sum()
    delivered = add_time_flags(delivered)
    delivered["refund_amount"] = delivered.order_id.map(per_order).fillna(0.0)
    if (delivered.refund_amount > delivered.gmv + 0.01).any():
        raise ValueError("Refund larger than the order")

    excluded = pd.concat([duplicates, tests, cancelled]).sort_values("raw_row")
    return {"orders_clean": delivered, "refunds_clean": refunds, "excluded_rows": excluded}


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(exist_ok=True)
    raw = read_raw("orders.csv")
    tables = clean(raw)
    for name, frame in tables.items():
        frame.to_csv(PROCESSED_DIR / f"{name}.csv", index=False)
    summary = {
        "raw_rows": len(raw),
        "excluded": tables["excluded_rows"].reason.value_counts().to_dict(),
        "refund_rows_kept_separately": len(tables["refunds_clean"]),
        "clean_delivered_orders": len(tables["orders_clean"]),
    }
    accounted = (sum(summary["excluded"].values()) + summary["refund_rows_kept_separately"]
                 + summary["clean_delivered_orders"])
    summary["reconciles"] = accounted == len(raw)
    (REPORTS_DIR / "cleaning_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
