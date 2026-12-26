"""Unit tests use tiny hand-made inputs; integration tests use the real data."""
import math
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analysis import load_tables, run_pandas, run_sql, store_night_grid  # noqa: E402
from clean_data import add_time_flags, clean, to_ist  # noqa: E402
from validation import comparisons  # noqa: E402


def raw_row(order_id, created_at, source="app", status="DELIVERED", **extra):
    row = dict(order_id=order_id, customer_id="C1", store_id="S1", rider_id="R1",
               city="Mumbai", created_at=created_at, source_system=source,
               status=status, gmv="100", discount="0", delivery_fee="15",
               promo_code="", promised_minutes="10", delivered_minutes="9",
               is_test="False")
    return {**row, **extra}


def test_timezone_only_legacy_is_shifted():
    out = to_ist(pd.Series(["2026-09-27T18:30:00Z", "2026-09-27 18:30:00"]),
                 pd.Series(["legacy_pos", "app"]))
    assert out[0] == pd.Timestamp("2026-09-28 00:00:00")
    assert out[1] == pd.Timestamp("2026-09-27 18:30:00")


def test_timezone_format_mismatch_is_rejected():
    with pytest.raises(ValueError):
        to_ist(pd.Series(["2026-09-28 00:00:00"]), pd.Series(["legacy_pos"]))


@pytest.mark.parametrize("stamp,night,launched", [
    ("2026-09-27 23:59:59", False, False),
    ("2026-09-28 00:00:00", True, True),
    ("2026-09-28 03:59:59", True, True),
    ("2026-09-28 04:00:00", False, True),
])
def test_night_and_launch_boundaries(stamp, night, launched):
    row = add_time_flags(pd.DataFrame({"created_at_ist": [pd.Timestamp(stamp)]})).iloc[0]
    assert (row.is_night, row.since_launch) == (night, launched)


def test_cleaning_duplicates_tests_and_refunds():
    raw = pd.DataFrame([
        raw_row("O1", "2026-10-01 01:00:00"),
        raw_row("O1", "2026-09-30T19:30:00Z", "legacy_pos", city="Bombay"),
        raw_row("O1-R", "2026-10-01 07:00:00", status="REFUNDED", gmv="-40",
                delivered_minutes=""),
        raw_row("O1-R", "2026-10-01 07:00:00", status="REFUNDED", gmv="-40",
                delivered_minutes=""),
        raw_row("T1", "2026-10-01 01:00:00", is_test="True"),
        raw_row("O2", "2026-10-01 01:00:00", status="CANCELLED", delivered_minutes=""),
    ])
    out = clean(raw)
    assert out["orders_clean"].order_id.tolist() == ["O1"]
    assert out["orders_clean"].refund_amount.tolist() == [40]  # counted once
    assert len(out["excluded_rows"]) == 4


def test_zero_order_store_nights_are_included():
    orders = pd.DataFrame({
        "store_id": ["S1"], "is_night": [True], "since_launch": [True],
        "order_date_ist": [pd.Timestamp("2026-09-29")]})
    stores = pd.DataFrame({"store_id": ["S1", "S2"], "night_enabled": [True, False]})
    grid = store_night_grid(orders, stores)
    assert grid.orders.tolist() == [0, 1]  # 28 Sep has no order, S2 is not night-enabled


@pytest.fixture(scope="module")
def real():
    tables = load_tables()
    return tables, run_sql(tables), run_pandas(tables)


def test_no_duplicate_order_ids(real):
    assert real[0]["orders"].order_id.is_unique


def test_delivered_count_recomputed_from_raw(real):
    raw = real[0]["raw_orders"]
    expected = raw[(raw.status == "DELIVERED") & (raw.is_test == "False")].order_id.nunique()
    assert real[1]["q01"].delivered_orders[0] == expected


def test_refund_total_matches_raw(real):
    raw = real[0]["raw_orders"]
    refunds = raw[raw.status == "REFUNDED"].drop_duplicates("order_id")
    assert math.isclose(real[0]["orders"].refund_amount.sum(),
                        -refunds.gmv.astype(float).sum(), abs_tol=0.01)


def test_contribution_margin_recomputed_by_store_night(real):
    """Rebuild the night margin total one store-night at a time."""
    tables, sql, _ = real
    orders = tables["orders"]
    night = orders[orders.since_launch & orders.is_night]
    rider = night.hour_ist.map(tables["rider_cost"].set_index("hour").rider_cost_per_order)
    margin = 0.22 * (night.gmv - night.discount) + night.delivery_fee - rider - 7
    per_store_night = margin.groupby([night.store_id, night.order_date_ist]).sum()
    grid = store_night_grid(orders, tables["stores"])
    total = sum(per_store_night.get((s, d), 0.0) - 2300
                for s, d in zip(grid.store_id, grid.order_date_ist))
    row = sql["q06"].set_index("period").loc["night"]
    assert math.isclose(row.cm_per_order_inr, total / len(night), abs_tol=0.001)


def test_store_night_count(real):
    tables = real[0]
    assert len(store_night_grid(tables["orders"], tables["stores"])) == 16 * 56


def test_experiment_denominator_is_all_assigned(real):
    tables, sql, _ = real
    assert sql["q12"].assigned_users.sum() == len(tables["assignments"])


def test_sql_matches_pandas(real):
    for label, sql_value, py_value in comparisons(real[1], real[2]):
        assert math.isclose(float(sql_value), float(py_value), abs_tol=0.01), label
