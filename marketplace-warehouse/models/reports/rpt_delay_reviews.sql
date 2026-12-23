select
    case
        when days_late < 0  then '1 Early'
        when days_late = 0  then '2 On the promised day'
        when days_late <= 3 then '3 1 to 3 days late'
        when days_late <= 7 then '4 4 to 7 days late'
        else '5 8 or more days late'
    end                                                 as delay_group,
    count(*)                                            as reviewed_orders,
    avg(review_score)                                   as average_score,
    avg((review_score <= 2)::int)                       as bad_review_rate
from {{ ref('fct_orders') }}
where order_status = 'delivered' and days_late is not null and review_score is not null
group by 1
