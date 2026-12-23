"""Write the report tables to data.json, the only file the web page reads."""
import json
from pathlib import Path

import duckdb

root = Path(__file__).parent.parent
db = duckdb.connect(str(root / "warehouse.duckdb"), read_only=True)


def rows(sql):
    cursor = db.sql(sql)
    return [dict(zip(cursor.columns, r)) for r in cursor.fetchall()]


results = json.loads((root / "target" / "run_results.json").read_text())["results"]
tests = [r for r in results if r["unique_id"].startswith("test.")]

data = {
    "months": rows("select strftime(month_start,'%Y-%m') as m, state as s, orders as o, revenue::double as r,"
                   " delivered as d, late as l, delivery_days::int as dd, reviews as n, review_points::int as p"
                   " from rpt_month_state order by 1, 2"),
    "delay": rows("select delay_group[3:] as label, reviewed_orders as orders, round(average_score,2) as score,"
                  " round(bad_review_rate,4) as bad from rpt_delay_reviews order by delay_group"),
    "categories": rows("select category, orders, revenue::double as revenue, round(freight_share::double,4) as freight"
                       " from rpt_category order by revenue desc limit 10"),
    "tests": {s: sum(t["status"] == s for t in tests) for s in ("pass", "warn", "fail", "error")},
    "rows": {t: db.sql(f"select count(*) from {t}").fetchall()[0][0] for t in
             ("fct_orders", "fct_order_items", "dim_customer", "dim_product", "dim_seller", "dim_date")},
}
(root / "data.json").write_text(json.dumps(data, separators=(",", ":")))
print("tests:", data["tests"], "rows:", data["rows"])
