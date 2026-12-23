# Data checker

Open a CSV file, see every bad cell, copy the SQL that cleans it. Everything runs in the browser.

[Live tool](https://1aziz1.github.io/data-checker/)

- `checker.js`: the engine. Reads the CSV, guesses column types, finds problems, writes PostgreSQL.
- `index.html`: the page.
- `tests/`: 7 tests. The last one runs the generated SQL on a real PostgreSQL engine (PGlite).

```bash
npm ci
npm test
```

## Rules it uses

- A column is a number or a date when at least 80% of its filled values agree.
- Values with a leading zero (postcodes, phones) stay text.
- An unusual value is more than 3 interquartile ranges away from the middle half. It is reported, never changed.
- Values that cannot be converted become NULL. The raw table is never modified.

## Limits

`4,200` is read as 4.2 (decimal comma), so check files that use the comma for thousands. Dates like `03/04/2026` are read as day first. The SQL needs PostgreSQL 16 or newer.
