# Customer call list

**Question:** which regular customers are overdue, and which should I call first?
**Answer on real data:** 222 of 4,323 customers, who spent GBP 440,993 in one year.

[Live tool](https://1aziz1.github.io/customer-call-list/) (you can open your own sales file)

```bash
pip install -r requirements.txt
python pipeline.py      # downloads 45 MB of sales, writes data.json
pytest && npm test
```

- `clean.sql`: 541,909 raw lines become 387,184 real sales.
- `groups.sql`: the usual gap between purchases for each customer, then the group.
- `groups.js`: the same rules for the page. `tests/cases.csv` is checked against both.

## Is the grouping useful?

Customers were grouped as of 10 September 2011, then checked on the next 90 days:

| Group | Bought again |
|---|---|
| On schedule | 83% |
| Late | 78% |
| Gone quiet | 53% |

## Limits

This shows who is at risk, not how many a call would bring back. That needs a test: call half of the list and compare. The 90 days checked include the busy season before Christmas. One year of data is short for customers who buy twice a year.

Data: Online Retail, by Daqing Chen, [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/352/online+retail) (CC BY 4.0).
