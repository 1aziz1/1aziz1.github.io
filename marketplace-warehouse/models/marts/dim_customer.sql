-- One row per person, with the address used on their most recent order.
select c.customer_unique_id as customer_key, c.city, c.state
from {{ ref('stg_customers') }} c
join {{ ref('stg_orders') }} o using (customer_id)
qualify row_number() over (
    partition by c.customer_unique_id
    order by o.purchased_at desc, c.customer_id
) = 1
