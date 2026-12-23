select
    d::date                          as date_day,
    date_trunc('month', d)::date     as month_start,
    year(d)                          as year,
    month(d)                         as month_number,
    isodow(d) >= 6                   as is_weekend
from generate_series(date '2016-01-01', date '2018-12-31', interval 1 day) as t(d)
