-- "now" is the last 24 months, "then" is the first 24 months (2019 and 2020).
create view data_posts as
with edge as (select strptime(min(month), '%Y-%m')::date as a, strptime(max(month), '%Y-%m')::date as b from posts)
select p.* replace (coalesce(skills, '') as skills),
       left(p.month, 4)::int as year,
       case when strptime(p.month, '%Y-%m')::date > edge.b - interval 24 month then 'now'
            when strptime(p.month, '%Y-%m')::date < edge.a + interval 24 month then 'then' end as period
from posts p, edge
where p.data_job = 1;

-- Many employers post every month. Each one counts once per period, with its newest ad.
create view one_each as
select * from data_posts where period is not null
qualify row_number() over (partition by period, poster order by id desc) = 1;

create view one_each_year as
select * from data_posts
qualify row_number() over (partition by year, poster order by id desc) = 1;

create view period_size as
select period, count(*)::int as employers, sum(junior)::int as junior from one_each group by period;

create view years as
select year, count(*)::int as employers from one_each_year group by year;

create view skill_year as
select skill, year, count(*) / any_value(y.employers) as share
from (select year, unnest(string_split(skills, '|')) as skill from one_each_year where skills <> '')
join years y using (year)
group by skill, year;

create view skill_change as
select skill, (count(*) filter (period = 'now'))::int as now, (count(*) filter (period = 'then'))::int as then
from (select period, unnest(string_split(skills, '|')) as skill from one_each where skills <> '')
group by skill;
