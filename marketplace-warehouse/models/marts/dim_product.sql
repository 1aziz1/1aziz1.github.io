select product_id as product_key, category, weight_g from {{ ref('stg_products') }}
