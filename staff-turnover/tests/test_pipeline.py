import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from pipeline import FACTORS, interval, like_for_like, rates  # noqa: E402


def test_interval_matches_a_published_example():
    low, high = interval(10, 100)                       # Wilson interval for 10 out of 100
    assert (low, high) == pytest.approx((0.0552, 0.1744), abs=0.0005)


def test_interval_is_wider_for_small_groups():
    small, large = interval(2, 20), interval(200, 2000)
    assert small[1] - small[0] > 5 * (large[1] - large[0])


def test_small_groups_are_hidden():
    df = pd.DataFrame({"left": [1] * 5 + [0] * 30})
    assert [r["name"] for r in rates(df, pd.Series(["tiny"] * 5 + ["big"] * 30))] == ["big"]


def test_like_for_like_removes_a_false_effect():
    # Overtime changes nothing inside each job, but job A has more overtime and more departures.
    def job(name, rate, yes, no):
        return [dict(job=name, OverTime=o, left=int(i < rate * n)) for o, n in (("Yes", yes), ("No", no)) for i in range(n)]
    df = pd.DataFrame(job("A", 0.5, 80, 20) + job("B", 0.1, 20, 80))
    raw = df.groupby("OverTime").left.mean()
    assert raw["Yes"] - raw["No"] > 0.2
    fair = like_for_like(df, "OverTime", ["job"])
    assert fair["yes"] == pytest.approx(fair["no"])


def test_protected_characteristics_are_not_used():
    assert not {"Age", "Gender", "Marital status"} & set(FACTORS)
