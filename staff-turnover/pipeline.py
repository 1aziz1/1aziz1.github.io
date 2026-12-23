"""Who leaves, and what goes with it? Group results only, never a score per person."""
import json
from math import sqrt
from pathlib import Path
from urllib.request import urlretrieve

import pandas as pd

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw" / "employees.csv"
URL = "https://raw.githubusercontent.com/IBM/employee-attrition-aif360/master/data/emp_attrition.csv"
MIN_GROUP = 20          # smaller groups are not shown: unreliable, and people could be recognised

LEVELS = {1: "Low", 2: "Medium", 3: "High", 4: "Very high"}
BALANCE = {1: "Bad", 2: "Good", 3: "Better", 4: "Best"}

# Only things a company can act on. Age, gender and marital status are left out on
# purpose: acting on them would be unfair, and in many countries illegal.
FACTORS = {
    "Overtime": lambda d: d.OverTime.map({"Yes": "Works overtime", "No": "No overtime"}),
    "Years in the company": lambda d: pd.cut(d.YearsAtCompany, [-1, 1, 4, 9, 99],
                                             labels=["0 to 1 year", "2 to 4 years", "5 to 9 years", "10 years or more"]),
    "Monthly pay": lambda d: pd.qcut(d.MonthlyIncome, 4, labels=["Lowest quarter", "Second quarter", "Third quarter", "Highest quarter"]),
    "Job satisfaction": lambda d: d.JobSatisfaction.map(LEVELS),
    "Work-life balance": lambda d: d.WorkLifeBalance.map(BALANCE),
    "Business travel": lambda d: d.BusinessTravel.map({"Non-Travel": "Never", "Travel_Rarely": "Rarely", "Travel_Frequently": "Often"}),
    "Distance from home": lambda d: pd.cut(d.DistanceFromHome, [0, 2, 7, 14, 99], labels=["1 to 2", "3 to 7", "8 to 14", "15 or more"]),
    "Job": lambda d: d.JobRole,
}
ORDER = {"Job satisfaction": list(LEVELS.values()), "Work-life balance": list(BALANCE.values()),
         "Business travel": ["Never", "Rarely", "Often"], "Overtime": ["No overtime", "Works overtime"]}


def extract():
    RAW.parent.mkdir(parents=True, exist_ok=True)
    if not RAW.exists():
        urlretrieve(URL, RAW)
    df = pd.read_csv(RAW, encoding="utf-8-sig")
    if df.EmployeeNumber.duplicated().any():
        raise ValueError("the same employee appears twice")
    if not set(df.Attrition) <= {"Yes", "No"}:
        raise ValueError("unexpected value in Attrition")
    return df.assign(left=df.Attrition.eq("Yes").astype(int))


def interval(left, n, z=1.96):
    """Wilson 95% interval: where the true rate probably is. Small group = wide interval."""
    p, base = left / n, 1 + z * z / n
    middle, half = (p + z * z / (2 * n)) / base, z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / base
    return max(0.0, middle - half), min(1.0, middle + half)


def rates(df, groups):
    table = df.assign(group=groups.astype(str)).groupby("group", sort=False).left.agg(["sum", "size"])
    out = []
    for name, row in table.iterrows():
        n, left = int(row["size"]), int(row["sum"])
        if n < MIN_GROUP:
            continue
        low, high = interval(left, n)
        out.append(dict(name=name, n=n, left=left, rate=round(left / n, 4), low=round(low, 4), high=round(high, 4)))
    return out


def like_for_like(df, factor, same):
    """Compare yes/no inside groups with the same `same` columns, then average the groups.

    Without this, overtime could look bad only because some jobs have both more
    overtime and more departures. Groups with fewer than 5 people on a side are dropped.
    """
    table = df.groupby(same + [factor]).left.agg(["mean", "size"]).unstack(factor)
    enough = table["size"].fillna(0).min(axis=1) >= 5
    weight = table["size"].sum(axis=1)[enough]
    yes = float((table["mean"]["Yes"][enough] * weight).sum() / weight.sum())
    no = float((table["mean"]["No"][enough] * weight).sum() / weight.sum())
    return dict(yes=round(yes, 4), no=round(no, 4), people=int(weight.sum()), groups=int(enough.sum()))


def main():
    df = extract()
    factors = {}
    for name, make in FACTORS.items():
        groups = make(df)
        found = rates(df, groups)
        order = ORDER.get(name) or (list(groups.cat.categories) if hasattr(groups, "cat") else None)
        found.sort(key=(lambda r: order.index(r["name"])) if order else (lambda r: -r["rate"]))
        factors[name] = found

    by_job = []
    for job, part in df.groupby("JobRole"):
        both = {r["name"]: r for r in rates(part, part.OverTime)}
        if len(both) == 2:
            by_job.append(dict(job=job, yes=both["Yes"]["rate"], no=both["No"]["rate"],
                               n_yes=both["Yes"]["n"], n_no=both["No"]["n"]))
    by_job.sort(key=lambda r: -r["yes"])

    out = dict(people=len(df), left=int(df.left.sum()), factors=factors, by_job=by_job,
               fair=like_for_like(df, "OverTime", ["JobRole", "JobLevel"]),
               hidden_jobs=sorted(set(df.JobRole) - {r["job"] for r in by_job}))
    (ROOT / "data.json").write_text(json.dumps(out, separators=(",", ":")))
    print(out["people"], out["left"], factors["Overtime"], out["fair"], "not shown:", out["hidden_jobs"])


if __name__ == "__main__":
    main()
