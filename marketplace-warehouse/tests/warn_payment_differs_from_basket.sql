{{ config(severity='warn') }}
-- Known issue in the source, mostly instalment interest. Reported, not hidden.
select order_id, paid_amount, product_value + freight_value as basket
from {{ ref('fct_orders') }}
where items > 0 and abs(paid_amount - product_value - freight_value) > 0.05
