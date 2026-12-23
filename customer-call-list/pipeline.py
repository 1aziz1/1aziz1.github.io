"""Clean the sales, group the customers, test the groups on later sales, export."""
import json
from datetime import date, timedelta
from pathlib import Path
from urllib.request import urlretrieve

import duckdb

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw" / "online-retail.csv"
URL = ("https://raw.githubusercontent.com/databricks/Spark-The-Definitive-Guide/"
       "master/data/retail-data/all/online-retail-dataset.csv")
TODAY = date(2011, 12, 9)            # last day in the file
WINDOW = 90                          # days used to check who came back


def group_customers(db, today):
    db.execute("set variable today = $1::date", [today])
    db.execute((ROOT / "groups.sql").read_text())


def rows(db, sql):
    cursor = db.execute(sql)
    names = [c[0] for c in cursor.description]
    return [dict(zip(names, r)) for r in cursor.fetchall()]


def main():
    RAW.parent.mkdir(parents=True, exist_ok=True)
    if not RAW.exists():
        urlretrieve(URL, RAW)
    db = duckdb.connect()
    db.execute("set variable raw_file = $1", [str(RAW)])
    db.execute((ROOT / "clean.sql").read_text())

    # Test first: group customers 90 days before the end, then look at what they did next.
    cut = TODAY - timedelta(days=WINDOW)
    group_customers(db, cut)
    test = rows(db, """
        with later as (select customer, sum(amount) as amount from sales
                       where day > getvariable('today') group by customer)
        select segment, count(*) as customers,
               round(avg((l.amount is not null)::int), 4) as came_back,
               round(avg(coalesce(l.amount, 0)))::int     as spent_later
        from customers left join later l using (customer) group by segment""")

    group_customers(db, TODAY)
    summary = rows(db, """select segment, count(*) as customers, round(sum(spent))::int as spent,
                          round(median(usual_gap))::int as gap from customers group by segment""")
    top = db.execute("""select sum(spent) filter (rank <= 0.2) / sum(spent) from
                        (select spent, percent_rank() over (order by spent desc) as rank from customers)""").fetchone()[0]
    listed = rows(db, """select customer as c, segment as g, visits as v, last_visit::varchar as d,
                         days_silent as s, round(usual_gap)::int as u, round(spent)::int as a
                         from customers order by spent desc""")
    lines, raw_lines = (db.execute(f"select count(*) from {t}").fetchone()[0] for t in ("sales", "raw"))
    out = dict(today=str(TODAY), cut=str(cut), raw=raw_lines, lines=lines, top20=round(top, 4),
               test=test, summary=summary, customers=[r for r in listed if r["g"] in ("Late", "Gone quiet")])
    (ROOT / "data.json").write_text(json.dumps(out, separators=(",", ":")))
    for r in test + summary:
        print(r)
    print("lines", raw_lines, "->", lines, "| top 20% share", round(top, 3), "| listed", len(out["customers"]))


if __name__ == "__main__":
    main()
