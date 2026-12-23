select
    p.category,
    count(distinct i.order_id)                          as orders,
    sum(i.price)                                        as revenue,
    sum(i.freight) / sum(i.price)                       as freight_share
from {{ ref('fct_order_items') }} i
join {{ ref('dim_product') }} p using (product_key)
where i.order_status not in ('canceled', 'unavailable')
group by 1
