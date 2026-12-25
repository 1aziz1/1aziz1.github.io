import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import pipeline as p  # noqa: E402

PAD = " We are a small team and we would love to hear from you, please write to us about your work and what you like."


def skills(text):
    rows = p.classify("2026-01", [dict(id=1, text=text + PAD)])
    return set(rows[0]["skills"].split("|")) - {""}


def test_thread_titles():
    assert p.month_of("Ask HN: Who is hiring? (December 2026)") == "2026-12"
    assert p.month_of("Ask HN: Who wants to be hired? (December 2026)") is None


def test_first_run_takes_everything_then_only_open_months():
    threads = {m: "1" for m in ("2026-01", "2026-02", "2026-03", "2026-04")}
    assert p.months_to_fetch(threads, set(), True) == list(threads)
    assert p.months_to_fetch(threads, set(threads), False) == ["2026-03", "2026-04"]
    assert p.months_to_fetch(threads, {"2026-02", "2026-03", "2026-04"}, False) == ["2026-01", "2026-03", "2026-04"]


@pytest.mark.parametrize("text, expected", [
    ("Python, SQL and dbt", {"Python", "SQL", "dbt"}),
    ("PostgreSQL only", {"PostgreSQL"}),                       # not also SQL
    ("JavaScript", set()),                                     # not Java
    ("You will spark change and react fast", set()),           # normal words
    ("PySpark, React.js, k8s, PowerBI", {"Spark", "React", "Kubernetes", "Power BI"}),
    ("React Native", set()),
    ('See <a href="https://x.com/python">https://x.com/python</a>', set()),
    ("C&#x2F;Python &amp; AWS", {"Python", "AWS"}),
])
def test_skills_are_read_correctly(text, expected):
    assert skills(text) == expected


@pytest.mark.parametrize("text, is_data", [
    ("Senior Data Engineer", 1), ("hiring Analytics Engineers", 1), ("BI Developer", 1),
    ("Business Intelligence lead", 1), ("Backend engineer, big data centre", 0), ("mobile developer", 0)])
def test_data_jobs(text, is_data):
    assert p.classify("2026-01", [dict(id=1, text=text + PAD)])[0]["data_job"] == is_data


def test_deleted_short_and_repeated_posts_are_dropped():
    comments = [dict(id=1, text=None), dict(id=2, text="Thanks!"), dict(id=3, text="Hello" + PAD), dict(id=4, text="Hello" + PAD)]
    assert [r["id"] for r in p.classify("2026-01", comments)] == [3]


def test_no_text_or_name_is_saved():
    row = p.classify("2026-01", [dict(id=1, author="someone", text="Mail me at a@b.com" + PAD)])[0]
    assert list(row) == p.FIELDS and "a@b.com" not in str(row) and "someone" not in str(row)


def make(folder, months, start=0, **change):
    n = start
    for m in months:
        rows = []
        for i in range(120):
            n += 1
            rows.append(dict(id=n, month=m, poster=f"p{i}", data_job=int(i % 5 == 0), junior=0, skills={0: "SQL|Python", 10: "SQL|Python", 5: "Python"}.get(i % 20, "dbt")) | change)
        p.save(folder / f"{m}.csv", rows, p.FIELDS)


def failed(folder, today=date(2026, 3, 10)):
    return [c["name"] for c in p.check(p.connect(folder), today) if c["problems"]]


def test_good_data_passes(tmp_path):
    make(tmp_path, ["2026-01", "2026-02", "2026-03"])
    assert failed(tmp_path) == []


def test_missing_month_is_caught(tmp_path):
    make(tmp_path, ["2026-01", "2026-03"])
    assert failed(tmp_path) == ["No month is missing"]


def test_duplicates_are_caught(tmp_path):
    make(tmp_path, ["2026-01", "2026-02"])
    make(tmp_path, ["2026-03"])
    assert failed(tmp_path) == ["No post is counted twice"]


def test_old_data_is_caught(tmp_path):
    make(tmp_path, ["2026-01"])
    assert failed(tmp_path) == ["The newest month is less than 45 days old"]


def test_broken_reader_is_caught(tmp_path):
    make(tmp_path, ["2026-02", "2026-03"], skills="")
    assert any("Python" in name for name in failed(tmp_path))


def test_shares_match_a_hand_count(tmp_path):
    make(tmp_path, ["2026-02", "2026-03"])
    db = p.connect(tmp_path)             # 24 employers: 18 ask Python, 12 SQL, 6 dbt
    assert dict(db.execute("select skill, share from skill_year").fetchall()) == {"Python": 0.75, "SQL": 0.5, "dbt": 0.25}


def test_an_employer_who_posts_every_month_counts_once(tmp_path):
    def ad(n, month, poster, skills):
        return dict(id=n, month=month, poster=poster, data_job=1, junior=0, skills=skills)
    p.save(tmp_path / "2026-01.csv", [ad(1, "2026-01", "loud", "Java"), ad(2, "2026-01", "quiet", "SQL")], p.FIELDS)
    p.save(tmp_path / "2026-02.csv", [ad(3, "2026-02", "loud", "Java")], p.FIELDS)
    p.save(tmp_path / "2026-03.csv", [ad(4, "2026-03", "loud", "Java|SQL")], p.FIELDS)
    db = p.connect(tmp_path)             # 2 employers, and the newest ad of each one is used
    assert dict(db.execute("select skill, share from skill_year").fetchall()) == {"Java": 0.5, "SQL": 1.0}


def test_web_tools_are_not_part_of_the_advice(tmp_path):
    make(tmp_path, ["2023-12"], poster="old")
    for month in ("2025-12", "2026-01"):
        make(tmp_path, [month], start=int(month[-2:]) * 1000, skills="SQL|Python|dbt|React")
    out = p.report(p.connect(tmp_path), [], [dict(when="2026-01-10")])
    names = [s["name"] for s in out["skills"]]
    assert {tuple(names[i] for i in ad) for ad in out["ads"]} == {("SQL", "Python", "dbt")}


def test_small_changes_are_not_called_a_trend():
    assert p.verdict(52, 100, 50, 100) == "steady"
    assert p.verdict(60, 100, 45, 100) == "steady"      # would pass the usual 95% test
    assert p.verdict(400, 1000, 300, 1000) == "up"
    assert p.verdict(300, 1000, 400, 1000) == "down"
