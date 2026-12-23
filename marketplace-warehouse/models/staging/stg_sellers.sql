select seller_id, lower(trim(seller_city)) as city, upper(seller_state) as state
from {{ source('raw', 'sellers') }}
