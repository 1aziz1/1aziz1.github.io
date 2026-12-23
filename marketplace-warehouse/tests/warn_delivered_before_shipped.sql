{{ config(severity='warn') }}
select order_id, shipped_at, delivered_at from {{ ref('stg_orders') }} where delivered_at < shipped_at
