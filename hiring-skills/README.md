# What data jobs ask for

**Question:** which tools do data jobs ask for, and which one should I learn next?
**Answer (December 2026):** dbt went from 1% to 8% of employers since 2019 and 2020, and Snowflake from 2% to 7%. Java, Scala, Kafka and Spark are fading.

[Live page](https://1aziz1.github.io/hiring-skills/). It updates itself every Monday.

```bash
pip install -r requirements.txt
python pipeline.py     # about 3 minutes the first time, a few seconds after that
pytest
npm test
```

## How it works

```
Hacker News API -> collect -> classify -> one CSV per month -> 6 SQL checks -> DuckDB report -> data.json -> page
```

GitHub Actions runs it (`.github/workflows/hiring-skills.yml`). To stop it: Actions tab, `hiring-skills`, Disable workflow.

## Decisions

- **Only download what can change.** The first run reads every month. After that, only new months and the two newest. If the rules in `skills.csv` change, everything is read again, because old months must follow the same rules.
- **Running it twice is safe.** Each month is one file that gets replaced, so nothing is added twice.
- **A failed check blocks publishing.** Old correct numbers are better than new wrong ones.
- **Each employer counts once per period.** Many post the same ad every month. Before this rule, one persistent employer made Java look like it was coming back.
- **A strict margin of error (z = 3.2).** With 35 tools tested at once, the usual 95% margin would show one or two false trends.
- **No text and no names are saved.** Only the tools found, and a code in place of the author's name.

## Limits

- Mostly tech startups, many in the United States. Power BI is almost absent there, which says more about the source than about demand.
- One ad can list several jobs, so a tool may belong to another job in the same ad. Web tools are therefore left out of the headline and the advice.
- Tools and job titles are found with fixed text rules (`skills.csv`). A tool written in an unusual way is missed.
- There are 296 employers in the last two years. Small differences between tools mean nothing.
