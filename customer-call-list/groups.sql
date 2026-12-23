-- Put each customer in a group, using only what was known on the chosen day.
-- "sales" needs three columns: customer, day, amount.
create or replace table customers as
with visits as (                                         -- two invoices on one day = one visit
    select customer, day, sum(amount) as amount
    from sales
    where day <= getvariable('today')
    group by customer, day
),
gaps as (
    select *, day - lag(day) over (partition by customer order by day) as gap
    from visits
),
habits as (
    select
        customer,
        count(*)                               as visits,
        max(day)                               as last_visit,
        sum(amount)                            as spent,
        greatest(median(gap), 7)               as usual_gap,   -- never call people weekly
        getvariable('today') - max(day)        as days_silent
    from gaps
    group by customer
)
select
    *,
    case
        when visits >= 3 and days_silent <= 2 * usual_gap then 'On schedule'
        when visits >= 3 and days_silent <= 4 * usual_gap then 'Late'
        when visits >= 3                                  then 'Gone quiet'
        when days_silent <= 90                            then 'New'
        else 'Tried once or twice'
    end as segment
from habits;
