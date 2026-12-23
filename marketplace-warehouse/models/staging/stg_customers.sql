-- customer_id is created again for every order. customer_unique_id is the person.
select
    customer_id,
    customer_unique_id,
    lower(trim(customer_city)) as city,
    upper(customer_state)      as state
from {{ source('raw', 'customers') }}
