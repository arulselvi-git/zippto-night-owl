"""Run the 12 SQL files and recompute every answer independently with pandas."""
import json

import duckdb
import numpy as np
import pandas as pd

from config import LAUNCH_IST, PROCESSED_DIR, QUERIES_DIR, RAW_DIR, REPORTS_DIR
from inspect_data import read_raw


def load_tables() -> dict[str, pd.DataFrame]:
    path = PROCESSED_DIR / "orders_clean.csv"
    if not path.exists():
        raise FileNotFoundError("Run: python src/clean_data.py")
    orders = pd.read_csv(path, parse_dates=["created_at_ist", "order_date_ist"])
    with open(RAW_DIR / "cost_sheet.json", encoding="utf-8") as handle:
        costs = json.load(handle)
    costs.pop("notes")
    return {
        "orders": orders,
        "raw_orders": read_raw("orders.csv"),
        "stores": pd.read_csv(RAW_DIR / "stores.csv"),
        "assignments": pd.read_csv(RAW_DIR / "experiment_assignment.csv"),
        "rider_cost": pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv"),
        "cost_params": pd.DataFrame([costs]),
    }


def run_sql(tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    results = {}
    with duckdb.connect() as con:
        for name, frame in tables.items():
            con.register(name, frame)
        for path in sorted(QUERIES_DIR.glob("q*.sql")):
            results[path.stem[:3]] = con.execute(path.read_text(encoding="utf-8")).df()
    return results


def margin_before_store_cost(post: pd.DataFrame, tables: dict,
                             subtract_refunds: bool = False) -> pd.Series:
    costs = tables["cost_params"].iloc[0]
    rider = post.hour_ist.map(tables["rider_cost"].set_index("hour").rider_cost_per_order)
    goods = post.gmv - post.discount - (post.refund_amount if subtract_refunds else 0)
    return (costs.gross_margin_on_goods * goods + post.delivery_fee
            - rider - costs.packaging_cost_per_order)


def store_night_grid(orders: pd.DataFrame, stores: pd.DataFrame) -> pd.DataFrame:
    """All night-enabled store x night pairs with their order counts (0 allowed)."""
    nights = pd.date_range(LAUNCH_IST, orders.order_date_ist.max(), freq="D")
    grid = pd.MultiIndex.from_product(
        [stores.store_id[stores.night_enabled], nights],
        names=["store_id", "order_date_ist"])
    night = orders[orders.is_night & orders.since_launch]
    counts = night.groupby(["store_id", "order_date_ist"]).size()
    return counts.reindex(grid, fill_value=0).rename("orders").reset_index()


def run_pandas(tables: dict[str, pd.DataFrame]) -> dict:
    """Second, independent calculation of each headline number."""
    orders, stores = tables["orders"], tables["stores"]
    raw = tables["raw_orders"]
    post = orders[orders.created_at_ist >= pd.Timestamp(LAUNCH_IST)].copy()
    post["period"] = np.where(post.created_at_ist.dt.hour < 4, "night", "day")
    night = post[post.period == "night"]
    by_period = post.groupby("period")

    cost = tables["cost_params"].night_store_cost_per_store_per_night_inr.iloc[0]
    grid = store_night_grid(orders, stores)
    city_of_store = stores.set_index("store_id").city
    store_cost = grid.store_id.map(city_of_store).value_counts() * cost
    post["margin"] = margin_before_store_cost(post, tables)
    margin = post.groupby("period").margin.sum()
    margin["night"] -= store_cost.sum()
    night_city = post[post.period == "night"].groupby("city").margin.agg(["sum", "size"])
    city_cm = (night_city["sum"] - store_cost) / night_city["size"]

    per_customer = night.customer_id.value_counts()
    users = tables["assignments"].set_index("customer_id")
    users["night_orders"] = per_customer.reindex(users.index, fill_value=0)
    per_user = users.groupby("experiment_group").night_orders.mean()

    return {
        "q01": int(orders.order_id.nunique()),
        "q02": (post.gmv - post.refund_amount).groupby(post.city).sum().to_dict(),
        "q03": 100 * len(night) / len(post),
        "q04": by_period.gmv.mean().to_dict(),
        "q05": (100 * (post.delivered_minutes <= post.promised_minutes)
                .groupby(post.period).mean()).to_dict(),
        "q06": (margin / by_period.size()).to_dict(),
        "q07": city_cm.to_dict(),
        "q08": float(100 * (per_customer >= 2).mean()),
        "q09": (100 * by_period.refund_amount.sum() / by_period.gmv.sum()).to_dict(),
        "q10": int(raw.duplicated(["order_id", "status"]).sum()),
        "q11": int((raw.source_system == "legacy_pos").sum()),
        "q12": per_user.to_dict(),
    }


def extra_analysis(tables: dict[str, pd.DataFrame]) -> dict:
    """Supporting checks used in the insights (not official answers)."""
    orders, costs = tables["orders"], tables["cost_params"].iloc[0]
    post = orders[orders.since_launch].copy()
    night = post[post.is_night]
    grid = store_night_grid(orders, tables["stores"])
    fixed = len(grid) * costs.night_store_cost_per_store_per_night_inr
    before = margin_before_store_cost(night, tables)
    with_refunds = margin_before_store_cost(night, tables, subtract_refunds=True)

    users = tables["assignments"].set_index("customer_id")
    night_margin = before.groupby(night.customer_id).sum()
    users["night_orders"] = night.customer_id.value_counts().reindex(users.index, fill_value=0)
    users["night_margin"] = night_margin.reindex(users.index, fill_value=0)
    for label, frame in (("day_pre", orders[~orders.since_launch & ~orders.is_night]),
                         ("day_post", post[~post.is_night])):
        users[label] = frame.customer_id.value_counts().reindex(users.index, fill_value=0)
    stats = users.groupby("experiment_group")[
        ["night_orders", "night_margin", "day_pre", "day_post"]].agg(["mean", "var", "size"])
    treat, control = stats.loc["free_delivery"], stats.loc["control"]
    diff = treat["night_orders", "mean"] - control["night_orders", "mean"]
    error = np.sqrt(sum(g["night_orders", "var"] / g["night_orders", "size"]
                        for g in (treat, control)))
    return {
        "store_nights": int(len(grid)),
        "zero_order_store_nights": int((grid.orders == 0).sum()),
        "orders_per_store_night": float(grid.orders.mean()),
        "night_store_cost_total": float(fixed),
        "night_total_contribution": float(before.sum() - fixed),
        "night_cm_before_store_cost": float(before.mean()),
        "night_cm_if_refunds_deducted": float((with_refunds.sum() - fixed) / len(night)),
        "break_even_orders_per_store_night":
            float(costs.night_store_cost_per_store_per_night_inr / before.mean())
            if before.mean() > 0 else None,
        "lift_diff_95ci": [float(diff - 1.96 * error), float(diff + 1.96 * error)],
        "per_user_by_group": {
            group: {m: float(stats.loc[group][m, "mean"]) for m in
                    ("night_orders", "night_margin", "day_pre", "day_post")}
            for group in stats.index},
        "night_margin_before_store_cost_per_order_by_group": {
            g: float(before[night.customer_id.map(users.experiment_group) == g].mean())
            for g in users.experiment_group.unique()},
    }


def main() -> None:
    tables = load_tables()
    results = run_sql(tables)
    output = {
        "sql": {k: v.to_dict(orient="records") for k, v in results.items()},
        "pandas": run_pandas(tables),
        "extra": extra_analysis(tables),
    }
    REPORTS_DIR.mkdir(exist_ok=True)
    (REPORTS_DIR / "results.json").write_text(
        json.dumps(output, indent=2, default=float), encoding="utf-8")
    for key, frame in results.items():
        print(f"\n{key.upper()}\n{frame.to_string(index=False)}")
    print("\nEXTRA\n" + json.dumps(output["extra"], indent=2))


if __name__ == "__main__":
    main()
