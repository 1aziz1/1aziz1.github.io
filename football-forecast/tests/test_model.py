import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from model import expected_result, fit_goals, outcome_probabilities, run_elo  # noqa: E402
from pipeline import clean  # noqa: E402

PARAMS = (0.2, 0.6)


def games(*rows):
    cols = ["date", "home_team", "away_team", "home_score", "away_score", "tournament", "neutral"]
    return pd.DataFrame(rows, columns=cols).assign(date=lambda d: pd.to_datetime(d.date))


A = ("2020-01-01", "A", "B", 2, 0, "Friendly", True)
B = ("2020-02-01", "B", "C", 1, 1, "FIFA World Cup", False)
C = ("2020-03-01", "C", "A", 0, 5, "Friendly", False)


def test_points_are_moved_never_created():
    _, ratings = run_elo(games(A, B, C))
    assert sum(ratings.values()) == pytest.approx(3 * 1500)


def test_future_results_do_not_change_past_gaps():
    short, _ = run_elo(games(A, B))
    longer, _ = run_elo(games(A, B, C))
    assert list(longer.gap[:2]) == list(short.gap)


def test_equal_teams_expect_half_the_points():
    assert expected_result(0) == 0.5


def test_probabilities_sum_to_one_and_mirror():
    p, q = outcome_probabilities(180, PARAMS), outcome_probabilities(-180, PARAMS)
    assert p.sum() == pytest.approx(1)
    assert p == pytest.approx(q[::-1])


def test_fit_recovers_known_parameters():
    rng = np.random.default_rng(1)
    gap = rng.normal(0, 250, 40_000)
    h = rng.poisson(np.exp(0.2 + 0.6 * gap / 400))
    a = rng.poisson(np.exp(0.2 - 0.6 * gap / 400))
    assert fit_goals(gap, h, a) == pytest.approx(PARAMS, abs=0.02)


def test_clean_drops_unplayed_and_duplicates():
    unplayed = ("2027-01-01", "A", "C", None, None, "Friendly", True)
    assert len(clean(games(A, A, B, unplayed))) == 2


def test_clean_refuses_impossible_matches():
    with pytest.raises(ValueError):
        clean(games(("2020-01-01", "A", "A", 1, 0, "Friendly", True)))
