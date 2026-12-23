# Staff turnover study

**Question:** what goes with people leaving, and what does it cost?
**Answer:** 30.5% of staff who work overtime left, against 10.4% of the others. Comparing people with the same job and level gives almost the same gap (31.0% against 10.3%).

[Live page with a cost calculator](https://1aziz1.github.io/staff-turnover/)

```bash
pip install -r requirements.txt
python pipeline.py
pytest
```

## Decisions

- **No score per person.** Only groups of 20 or more are shown.
- **Age, gender and marital status are left out.** Acting on them would be unfair and is illegal in many countries.
- **Like-for-like comparison.** Some jobs have both more overtime and more departures. Comparing inside each job and level removes that false effect.
- **Margins of error.** Every rate has a 95% Wilson interval, so small groups are not over-read.

## Limits

The data is invented by IBM for training: 1,470 employees who do not exist. It shows what goes together, not what causes what. It also has no dates, so these are shares of people who left, not yearly rates.
