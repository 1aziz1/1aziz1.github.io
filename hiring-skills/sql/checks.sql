-- Every query returns the number of problems. 0 = passed.
-- check: No month is missing
with m as (select distinct strptime(month, '%Y-%m')::date as d from posts)
select date_diff('month', min(d), max(d)) + 1 - count(*) from m;
-- check: No post is counted twice
select count(*) - count(distinct id) from posts;
-- check: Finished months have at least 100 posts
select count(*) from (select month from posts where month < (select max(month) from posts) group by month having count(*) < 100);
-- check: The newest month is less than 45 days old
select (date_diff('day', strptime(max(month), '%Y-%m')::date, $today::date) > 45)::int from posts;
-- check: Data jobs are 5% to 50% of posts every year
select count(*) from (select left(month, 4) from posts group by 1 having avg(data_job) not between 0.05 and 0.50);
-- check: Python is in 30% to 95% of data jobs (if not, the text reader is broken)
select (avg(contains(coalesce(skills, ''), 'Python')::int) not between 0.30 and 0.95)::int from posts where data_job = 1;
