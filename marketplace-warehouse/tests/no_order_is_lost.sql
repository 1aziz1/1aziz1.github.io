select 1 where (select count(*) from {{ source('raw', 'orders') }}) <> (select count(*) from {{ ref('fct_orders') }})
