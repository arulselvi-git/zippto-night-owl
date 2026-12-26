"""Check that the SQL results and the pandas recalculation agree."""
import math
import sys

from analysis import load_tables, run_pandas, run_sql


def comparisons(sql: dict, py: dict) -> list[tuple[str, float, float]]:
    """(label, SQL value, pandas value) for every official answer."""
    rows = [
        ("q01", sql["q01"].delivered_orders[0], py["q01"]),
        ("q03", sql["q03"].night_share_pct[0], py["q03"]),
        ("q08", sql["q08"].repeat_rate_pct[0], py["q08"]),
        ("q10", sql["q10"].duplicate_rows_removed[0], py["q10"]),
        ("q11", sql["q11"].utc_rows[0], py["q11"]),
    ]
    for key, label, column in (
            ("q02", "city", "net_gmv"), ("q04", "period", "aov_inr"),
            ("q05", "period", "on_time_pct"), ("q06", "period", "cm_per_order_inr"),
            ("q07", "city", "cm_per_night_order_inr"),
            ("q09", "period", "refund_rate_pct"),
            ("q12", "experiment_group", "night_orders_per_user")):
        frame = sql[key].set_index(label)
        if set(frame.index) != set(py[key]):
            raise AssertionError(f"{key}: SQL and pandas return different groups")
        rows += [(f"{key} {name}", frame.loc[name, column], py[key][name]) for name in py[key]]
    return rows


def main() -> None:
    tables = load_tables()
    failed = 0
    for label, sql_value, py_value in comparisons(run_sql(tables), run_pandas(tables)):
        ok = math.isclose(float(sql_value), float(py_value), abs_tol=0.01)
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {label:28} sql={sql_value}  pandas={py_value:.6f}")
    print(f"\n{failed} mismatches")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
