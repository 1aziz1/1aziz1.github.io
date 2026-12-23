# Marketplace warehouse

**Question:** what does a late parcel cost in customer trust?
**Answer:** 9% of early deliveries get a 1 or 2 star review. For parcels 8 or more days late it is 79%.

[Live dashboard](https://1aziz1.github.io/marketplace-warehouse/)

## Run it

```bash
pip install -r requirements.txt
python scripts/download.py          # about 64 MB of public CSV files
export DBT_PROFILES_DIR=.           # PowerShell: $env:DBT_PROFILES_DIR="."
dbt build                           # builds 16 models and runs 24 tests
python scripts/export.py            # writes data.json for the page
```

## Design

```
raw CSV (8) -> staging views (7) -> star schema (6) -> reports (3) -> data.json -> page
```

- `fct_orders`: one row per order. Delivery, payment and review questions.
- `fct_order_items`: one row per order line. Product and seller questions.
- `dim_customer`, `dim_product`, `dim_seller`, `dim_date`.

## Decisions

- **Two fact tables, not one.** An order has many lines, payments and reviews. Joining the raw tables together repeats rows and overstates revenue by R$682,056 (5%). Payments and reviews are reduced to one row per order in staging.
- **`customer_unique_id` is the customer.** `customer_id` is created again for each order, so counting it would hide repeat buyers.
- **Reports store sums and counts, never averages.** An average of averages is wrong once you filter.
- **Source problems are warnings, not silent fixes.** 323 orders are paid a different amount than the basket, and 23 are delivered before being shipped.

## Limits

The data shows that delay and bad reviews go together. It does not prove delay is the only cause.

Data: public sample published by [Olist](https://github.com/olist/work-at-olist-data). The raw files are downloaded, not stored here.
