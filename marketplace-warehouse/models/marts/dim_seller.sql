select seller_id as seller_key, city, state from {{ ref('stg_sellers') }}
