select
    order_id,
    order_item_id as line_number,
    product_id,
    seller_id,
    price::decimal(12, 2)         as price,
    freight_value::decimal(12, 2) as freight
from {{ source('raw', 'order_items') }}
