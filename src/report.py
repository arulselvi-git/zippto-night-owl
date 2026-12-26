"""Build docs/answers.md from reports/results.json and the SQL files."""
import json

from config import DOCS_DIR, QUERIES_DIR, RAW_DIR, REPORTS_DIR


def table(records: list[dict]) -> str:
    def show(value):
        if isinstance(value, float):
            return f"{value:,.0f}" if value.is_integer() else f"{value:,.2f}"
        return f"{value:,}" if isinstance(value, int) else str(value)
    head = list(records[0])
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(show(r[h]) for h in head) + " |" for r in records]
    return "\n".join(lines)


def notes(res: dict) -> list[dict]:
    """Meaning, method, interpretation and limits; numbers come from results."""
    sql, extra = res["sql"], res["extra"]
    by = lambda q, key: {r[key]: r for r in sql[q]}
    aov, ontime = by("q04", "period"), by("q05", "period")
    margin, refund = by("q06", "period"), by("q09", "period")
    exp = by("q12", "experiment_group")
    users = extra["per_user_by_group"]
    low, high = extra["lift_diff_95ci"]
    ranking = sql["q02"]
    worst = sql["q07"][0]
    return [
        dict(meaning="Size of the clean business base.",
             method="Count unique order IDs with status DELIVERED after removing duplicates and test orders.",
             insight=f"{sql['q01'][0]['delivered_orders']:,} real delivered orders form the base of the analysis.",
             limits="Cancelled orders and refund rows are not delivered orders."),
        dict(meaning="Which city brings the most money after refunds.",
             method="Sum GMV - refunds per city for orders placed since launch. A refund follows its original order's date.",
             insight=f"{ranking[0]['city']} ranks first and {ranking[-1]['city']} last. High GMV does not mean high profit (see Q7).",
             limits="GMV is before discount. Refunds are linked by stripping the -R suffix from the refund row ID."),
        dict(meaning="How important night delivery is by volume.",
             method="Night orders (00:00 to 03:59 IST) / all delivered orders since launch.",
             insight=f"{sql['q03'][0]['night_share_pct']:.1f}% of orders since launch are at night.",
             limits="Share alone does not show how many night orders are new demand rather than shifted demand."),
        dict(meaning="Basket size by time of day.",
             method="Mean GMV per delivered order.",
             insight=f"Night baskets average Rs {aov['night']['aov_inr']:.2f} against Rs {aov['day']['aov_inr']:.2f} in the day.",
             limits="Before discounts and refunds."),
        dict(meaning="Whether the delivery promise is kept.",
             method="Share of orders with delivered_minutes <= promised_minutes.",
             insight=f"Night is {ontime['night']['on_time_pct']:.1f}% on time, day {ontime['day']['on_time_pct']:.1f}%. Night performs better, but day is also low.",
             limits="Cancelled orders are not included."),
        dict(meaning="Profit per order after variable costs and the night store cost.",
             method="22% x (GMV - discount) + delivery fee - rider cost for the IST hour - Rs 7 packaging. "
                    f"Night also carries Rs 2,300 x {extra['store_nights']} store-nights "
                    f"(16 night-enabled stores x 56 nights), Rs {extra['night_store_cost_total']:,.0f} in total, divided by all night orders.",
             insight=f"Night loses Rs {-margin['night']['cm_per_order_inr']:.2f} per order; day earns Rs {margin['day']['cm_per_order_inr']:.2f}. "
                     f"Night earns Rs {extra['night_cm_before_store_cost']:.2f} per order before store cost, so it needs about "
                     f"{extra['break_even_orders_per_store_night']:.1f} orders per store-night to break even and gets {extra['orders_per_store_night']:.1f}.",
             limits="The cost-sheet formula does not deduct refunds. If full refunds are deducted, night is "
                    f"Rs {extra['night_cm_if_refunds_deducted']:.2f} per order. The data has {extra['zero_order_store_nights']} zero-order store-nights; "
                    "the query would still charge them. Day store costs are not in the cost sheet, so day and night are not full profit comparisons."),
        dict(meaning="Where the night loss is concentrated.",
             method="Q6 night formula per city, with each city's own store-night cost.",
             insight=f"{worst['city']} is the most negative at Rs {worst['cm_per_night_order_inr']:.2f} per night order. "
                     "Lower night volume spreads the fixed store cost over fewer orders.",
             limits="Depends on the same cost assumptions as Q6."),
        dict(meaning="Whether night customers come back at night.",
             method="Customers with 2+ night orders / customers with 1+ night order, since launch.",
             insight=f"{sql['q08'][0]['repeat_rate_pct']:.1f}% repeated. This supports repeat usage, but does not prove that night delivery caused a new habit.",
             limits="Customers who first ordered late in the 8 weeks had less time to repeat."),
        dict(meaning="Quality or service problems by time of day.",
             method="Refunded amount / GMV, grouped by the original order's time.",
             insight=f"Night refund rate is {refund['night']['refund_rate_pct']:.2f}% against {refund['day']['refund_rate_pct']:.2f}% in the day.",
             limits="The data does not give refund reasons."),
        dict(meaning="How much double counting the raw file contained.",
             method="Raw rows minus unique (order_id, status) pairs.",
             insight="Without this step orders, GMV and refunds would be overstated.",
             limits="Includes exact copies and copies of the same event from the other source system. Includes duplicated refund and test rows."),
        dict(meaning="How many raw stamps had to be converted to IST.",
             method="Count raw rows ending in Z; all of them are legacy_pos rows.",
             insight="These rows are shifted by +5:30. Skipping this would move many orders into the wrong day or period.",
             limits="Raw count, so duplicates are included. App stamps have no zone; treating them as IST follows the dataset README and is confirmed by cross-source copies matching after the shift."),
        dict(meaning="Whether free night delivery creates more night orders.",
             method="Night orders since launch / all assigned users (zero-order users included). Lift = free / control - 1.",
             insight=f"Free delivery gave {exp['free_delivery']['lift_pct']:.1f}% more night orders per user "
                     f"(difference {low:.3f} to {high:.3f}, 95% interval). Night margin per assigned user before store cost fell from "
                     f"Rs {users['control']['night_margin']:.2f} to Rs {users['free_delivery']['night_margin']:.2f}.",
             limits="Randomisation is assumed; pre-launch day orders per user are similar in both groups. The control group paid a Rs 25 night fee. "
                    "Covers 8 weeks only, so long-term retention is unknown."),
    ]


def verification(res: dict, key: str) -> str:
    value = res["pandas"][key]
    if isinstance(value, dict):
        return ", ".join(f"{k}: {v:,.4f}" for k, v in value.items())
    return f"{value:,}" if isinstance(value, int) else f"{value:,.4f}"


def main() -> None:
    res = json.loads((REPORTS_DIR / "results.json").read_text(encoding="utf-8"))
    text = (RAW_DIR / "questions.md").read_text(encoding="utf-8")
    questions = [line.split(". ", 1)[1] for line in text.splitlines() if line[:1].isdigit()]
    parts = ["# Zippto Night Owl: the 12 answers",
             "Generated by `python src/report.py` from executed query results."]
    for number, (question, note) in enumerate(zip(questions, notes(res), strict=True), 1):
        key = f"q{number:02d}"
        query = next(QUERIES_DIR.glob(f"{key}_*.sql")).read_text(encoding="utf-8").strip()
        parts += [f"## Q{number}", f"**Question:** {question}",
                  f"**Business meaning:** {note['meaning']}",
                  f"**SQL** (`queries/`):\n\n```sql\n{query}\n```",
                  f"**Calculation:** {note['method']}",
                  f"**Result:**\n\n{table(res['sql'][key])}",
                  f"**Python (pandas) check:** {verification(res, key)}",
                  f"**Interpretation:** {note['insight']}",
                  f"**Assumptions and limitations:** {note['limits']}"]
    DOCS_DIR.mkdir(exist_ok=True)
    (DOCS_DIR / "answers.md").write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    print("Wrote docs/answers.md")


if __name__ == "__main__":
    main()
