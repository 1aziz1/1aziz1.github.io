-- "now" is the last 12 months of threads, "before" is the 12 months before that.
create view data_posts as
with last as (select strptime(max(month), '%Y-%m')::date as m from posts)
select p.*,
       strptime(p.month, '%Y-%m')::date as day,
       case when strptime(p.month, '%Y-%m')::date > last.m - interval 12 month then 'now'
            when strptime(p.month, '%Y-%m')::date > last.m - interval 24 month then 'before' end as period
from posts p, last
where p.data_job = 1;

-- One row per post and skill.
create view post_skill as
select id, day, period, unnest(string_split(skills, '|')) as skill
from data_posts where skills is not null and skills <> '';

create view period_size as
select period, count(*) as posts from data_posts where period is not null group by period;

create view quarters as
select year(day) || ' Q' || quarter(day) as quarter, count(*) as posts from data_posts group by 1;

create view skill_quarter as
select s.skill, q.quarter, count(*) / any_value(q.posts) as share
from post_skill s join quarters q on q.quarter = year(s.day) || ' Q' || quarter(s.day)
group by all;

create view skill_change as
select skill, (count(*) filter (period = 'now'))::int as now, (count(*) filter (period = 'before'))::int as before
from post_skill group by skill;

create view junior_year as
select year(day)::int as year, count(*)::int as posts, sum(junior)::int as junior from data_posts group by 1;
