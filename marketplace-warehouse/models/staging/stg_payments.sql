-- One order can be paid in several parts (voucher + card), so add them up
-- here. Joining the raw rows later would repeat the order once per payment.
select
    order_id,
    sum(payment_value)::decimal(12, 2) as paid_amount,
    count(*)                           as payment_parts,
    max(payment_installments)          as installments
from {{ source('raw', 'order_payments') }}
group by order_id
