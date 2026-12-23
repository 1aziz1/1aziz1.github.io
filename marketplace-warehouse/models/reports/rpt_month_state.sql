-- Small cube behind the dashboard. It stores sums and counts, never averages,
-- so that any filter can add rows up and divide at the end.
select
    d.month_start,
    o.delivery_state                                   as state,
    count(*)                                           as orders,
    sum(o.product_value)                               as revenue,
    count(o.is_late)                                   as delivered,
    count(*) filter (where o.is_late)                  as late,
    sum(o.days_to_deliver)                             as delivery_days,
    count(o.review_score)                              as reviews,
    sum(o.review_score)                                as review_points
from {{ ref('fct_orders') }} o
join {{ ref('dim_date') }} d on d.date_day = o.purchase_date
where o.order_status not in ('canceled', 'unavailable')
  and d.month_start between '{{ var("first_full_month") }}' and '{{ var("last_full_month") }}'
group by all
