select
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp      as purchased_at,
    order_delivered_carrier_date  as shipped_at,
    order_delivered_customer_date as delivered_at,
    order_estimated_delivery_date::date as promised_date
from {{ source('raw', 'orders') }}
