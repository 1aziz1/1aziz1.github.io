-- Grain: one row per order. Use it for delivery, payment and review questions.
-- Every table joined here is first reduced to one row per order.
with lines as (
    select order_id, count(*) as items, sum(price) as product_value, sum(freight) as freight_value
    from {{ ref('stg_order_items') }}
    group by order_id
)
select
    o.order_id,
    o.purchased_at::date as purchase_date,
    c.customer_unique_id as customer_key,
    c.state              as delivery_state,   -- the address used for this order
    o.order_status,
    coalesce(l.items, 0)         as items,
    coalesce(l.product_value, 0) as product_value,
    coalesce(l.freight_value, 0) as freight_value,
    p.paid_amount,
    r.review_score,
    date_diff('day', o.purchased_at::date, o.delivered_at::date) as days_to_deliver,
    -- positive = late, negative = early, null = never delivered
    date_diff('day', o.promised_date, o.delivered_at::date)      as days_late,
    o.delivered_at::date > o.promised_date                       as is_late
from {{ ref('stg_orders') }} o
join {{ ref('stg_customers') }} c using (customer_id)
left join lines l using (order_id)
left join {{ ref('stg_payments') }} p using (order_id)
left join {{ ref('stg_reviews') }} r using (order_id)
