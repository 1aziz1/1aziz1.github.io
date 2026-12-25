"""Which tools do data jobs ask for? Runs by itself on GitHub every Monday.

    collect -> classify -> save one file per month -> check -> report

Only months that can still change are downloaded again. If a check fails the run
stops with an error, and the page keeps the last good numbers.
"""
import csv
import hashlib
import html
import json
import re
import time
from datetime import UTC, datetime
from math import sqrt
from pathlib import Path
from urllib.request import Request, urlopen

import duckdb

ROOT = Path(__file__).parent
POSTS, RUNS, RULES, OUT = (ROOT / p for p in ("data/posts", "data/runs.csv", "data/rules.txt", "data.json"))
API = "https://hn.algolia.com/api/v1"
FIRST = "2019-01"
STILL_OPEN = 2          # people can still add posts to the newest threads
FIELDS = ["id", "month", "data_job", "junior", "skills"]

SKILLS = [(s["name"], s["kind"], re.compile(s["pattern"])) for s in csv.DictReader((ROOT / "skills.csv").open())]
TITLE = re.compile(r"Ask HN: Who is hiring\? \((\w+) (\d{4})\)", re.I)
DATA_JOB = re.compile(
    r"\b(data (engineer|analyst|scientist|architect)s?|(data|analytics) (platform |infrastructure )?engineer(s|ing)?"
    r"|business intelligence|BI (developer|analyst|engineer)s?)\b", re.I)
JUNIOR = re.compile(r"\b(junior|entry[- ]level|new[- ]grad(uate)?s?)\b", re.I)


# ---------- collect ----------
def get(path, tries=4):
    for attempt in range(tries):
        try:
            with urlopen(Request(API + path, headers={"User-Agent": "hiring-skills (github.com/1aziz1)"}), timeout=60) as r:
                return json.load(r)
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(5 * 2 ** attempt)


def month_of(title):
    found = TITLE.search(title or "")
    return datetime.strptime(" ".join(found.groups()), "%B %Y").strftime("%Y-%m") if found else None


def list_threads():
    """Month -> thread number, for every monthly "Who is hiring?" thread since FIRST."""
    since = int(datetime.fromisoformat(FIRST + "-01").replace(tzinfo=UTC).timestamp()) - 86400 * 3
    threads, page = {}, 0
    while True:
        found = get(f"/search_by_date?tags=story,author_whoishiring&hitsPerPage=100&page={page}&numericFilters=created_at_i%3E{since}")
        for hit in found["hits"]:
            month = month_of(hit["title"])
            if month and month >= FIRST:
                threads[month] = hit["objectID"]
        page += 1
        if page >= found["nbPages"]:
            return dict(sorted(threads.items()))


def months_to_fetch(threads, saved, rules_changed):
    """Everything the first time or when the rules change. After that, only what is new or still open."""
    if rules_changed:
        return list(threads)
    newest = sorted(threads)[-STILL_OPEN:]
    return [m for m in threads if m not in saved or m in newest]


# ---------- classify ----------
def plain(text):
    """HTML to text. Links are dropped so that a web address never counts as a skill."""
    text = re.sub(r"<a\b.*?</a>", " ", text or "", flags=re.S)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"\s+", " ", re.sub(r"https?://\S+", " ", text)).strip()


def classify(month, comments):
    """One row per job post. The text and the author are never saved."""
    rows, seen = [], set()
    for c in comments:
        text = plain(c.get("text"))
        if len(text) < 100 or text.lower() in seen:     # deleted, a remark, or posted twice
            continue
        seen.add(text.lower())
        rows.append(dict(id=c["id"], month=month, data_job=int(bool(DATA_JOB.search(text))), junior=int(bool(JUNIOR.search(text))),
                         skills="|".join(name for name, _, pattern in SKILLS if pattern.search(text))))
    return sorted(rows, key=lambda r: r["id"])


def save(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


# ---------- check ----------
def connect(folder=POSTS):
    db = duckdb.connect()
    db.execute(f"""create table posts as select * from read_csv('{folder}/*.csv', header=true, columns={{
        'id':'bigint','month':'varchar','data_job':'integer','junior':'integer','skills':'varchar'}})""")
    db.execute((ROOT / "sql/model.sql").read_text())
    return db


def check(db, today):
    """Each check returns the number of problems, so 0 means it passed."""
    results = []
    for block in (ROOT / "sql/checks.sql").read_text().split("-- check: ")[1:]:
        name, sql = block.split("\n", 1)
        problems = db.execute(sql, {"today": today} if "$today" in sql else None).fetchone()[0]
        results.append(dict(name=name.strip(), problems=int(problems)))
    return results


# ---------- report ----------
def verdict(a, n, b, m, z=1.96):
    """Change in share between two years, with its 95% margin. Inside the margin = no clear change."""
    p, q = a / n, b / m
    margin = z * sqrt(p * (1 - p) / n + q * (1 - q) / m)
    return "steady" if abs(p - q) <= margin else "up" if p > q else "down"


def report(db, checks, runs):
    def rows(sql):
        cur = db.execute(sql)
        return [dict(zip([c[0] for c in cur.description], r)) for r in cur.fetchall()]

    totals = rows("select count(*) posts, sum(data_job)::int data_posts, min(month) first, max(month) last from posts")[0]
    quarters = rows("select * from quarters order by quarter")
    share = {(r["skill"], r["quarter"]): r["share"] for r in rows("select * from skill_quarter")}
    years = {r["period"]: r["posts"] for r in rows("select * from period_size")}
    counts = {r["skill"]: r for r in rows("select * from skill_change")}
    skills = []
    for name, kind, _ in SKILLS:
        c = counts.get(name, dict(now=0, before=0))
        skills.append(dict(name=name, kind=kind, now=round(c["now"] / years["now"], 4), before=round(c["before"] / years["before"], 4),
                           verdict=verdict(c["now"], years["now"], c["before"], years["before"]),
                           trend=[round(share.get((name, q["quarter"]), 0), 4) for q in quarters]))
    index = {s["name"]: i for i, s in enumerate(skills)}
    recent = [sorted(index[x] for x in r["skills"].split("|"))
              for r in rows("select skills from data_posts where period = 'now' and skills is not null and skills <> '' order by id")]
    return dict(updated=runs[-1]["when"], **totals, n_now=years["now"], n_before=years["before"],
                quarters=[dict(q=q["quarter"], n=q["posts"]) for q in quarters], skills=skills, recent=recent,
                junior=rows("select * from junior_year order by year"), checks=checks, runs=runs[-12:][::-1])


def main():
    start, now = time.time(), datetime.now(UTC)
    rules = hashlib.sha256((ROOT / "skills.csv").read_bytes() + (DATA_JOB.pattern + JUNIOR.pattern).encode()).hexdigest()[:16]
    saved = {p.stem for p in POSTS.glob("*.csv")}
    threads = list_threads()
    todo = months_to_fetch(threads, saved, not RULES.exists() or RULES.read_text() != rules)
    before = sum(len(p.read_text().splitlines()) - 1 for p in POSTS.glob("*.csv"))
    for month in todo:
        save(POSTS / f"{month}.csv", classify(month, get(f"/items/{threads[month]}")["children"]), FIELDS)
        time.sleep(0.5)

    db = connect()
    checks = check(db, now.date())
    for c in checks:
        print("ok  " if not c["problems"] else "FAIL", c["name"], c["problems"] or "")
    if any(c["problems"] for c in checks):
        raise SystemExit("A check failed: nothing is published, the page keeps the last good numbers.")

    RULES.write_text(rules)
    total = db.execute("select count(*) from posts").fetchone()[0]
    runs = list(csv.DictReader(RUNS.open())) if RUNS.exists() else []
    runs.append(dict(when=now.strftime("%Y-%m-%dT%H:%MZ"), months=len(todo), new_posts=total - before, posts=total,
                     checks=len(checks), seconds=round(time.time() - start)))
    save(RUNS, runs, list(runs[-1]))
    OUT.write_text(json.dumps(report(db, checks, runs), separators=(",", ":")))
    print(runs[-1])


if __name__ == "__main__":
    main()
