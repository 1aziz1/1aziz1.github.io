-- Grain: one row per product line in an order. Use it for product and seller questions.
select
    i.order_id,
    i.line_number,
    o.purchased_at::date as purchase_date,
    c.customer_unique_id as customer_key,
    i.product_id         as product_key,
    i.seller_id          as seller_key,
    o.order_status,
    i.price,
    i.freight
from {{ ref('stg_order_items') }} i
join {{ ref('stg_orders') }} o using (order_id)
join {{ ref('stg_customers') }} c using (customer_id)
