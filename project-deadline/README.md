# Project deadline simulator

**Question:** when will the project really finish?
**Example:** the plan says 1 April. In 5,000 simulated runs, that date holds only 1.5% of the time.

[Live tool](https://1aziz1.github.io/project-deadline/)

- `engine.js`: critical path, simulation and working-day calendar.
- `sample.js`: the made-up example plan.
- `index.html`: the page. Plans are kept in the visitor's own browser.
- `tests/`: 7 tests, including a plan solved by hand. Run them with `npm test`.

## How it works

1. Each task has a best, likely and worst time, and a list of tasks it waits for.
2. The **critical path method** finds the tasks where any delay moves the end.
3. A **Monte Carlo simulation** draws a random time for every task (triangular distribution) and repeats the project 5,000 times.
4. To find the task worth protecting, it removes the bad surprises of one task and measures how much the chance improves.

## Limits

Tasks are treated as independent. If one cause can delay many tasks, the real risk is higher. Public holidays and shared staff are not counted. The result is only as good as the three times you enter.
