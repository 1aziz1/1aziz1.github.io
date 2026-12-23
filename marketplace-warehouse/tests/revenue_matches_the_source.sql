-- The most important test: money must not appear or disappear between the raw
-- file and either fact table. A bad join would fail here first.
with totals as (
    select
        (select sum(price::decimal(12, 2)) from {{ source('raw', 'order_items') }}) as raw_total,
        (select sum(price) from {{ ref('fct_order_items') }})                       as item_total,
        (select sum(product_value) from {{ ref('fct_orders') }})                    as order_total
)
select * from totals where raw_total <> item_total or raw_total <> order_total
