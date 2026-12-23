"""Team ratings (Elo) and match forecasts (Poisson goals).

Two small ideas, in this order:
1. Elo: every team has a rating. After a match, the winner takes points from the
   loser. Beating a stronger team moves more points than beating a weaker one.
2. Poisson: the rating gap before kick-off tells us how many goals each side
   should score on average, and that gives a probability for every scoreline.
"""
import numpy as np
from scipy.optimize import minimize
from scipy.stats import poisson

START = 1500.0       # rating of a team in its first match
HOME = 70.0          # rating points added to a team playing at home
MAX_GOALS = 10       # scorelines above 10 goals are ignored (tiny probability)


def importance(tournament: str) -> float:
    """How many points are at stake. Friendlies count less than a World Cup."""
    name = tournament.lower()
    if "friendly" in name:
        return 20.0
    if name == "fifa world cup":
        return 60.0
    if "qualification" in name or "nations league" in name:
        return 35.0
    if name in {"uefa euro", "copa américa", "african cup of nations", "afc asian cup", "gold cup"}:
        return 50.0
    return 30.0


def expected_result(gap: float) -> float:
    """Expected share of the points (win = 1, draw = 0.5) for a given rating gap."""
    return 1.0 / (1.0 + 10 ** (-gap / 400.0))


def margin_factor(goal_difference: int) -> float:
    """A 4-0 says more than a 1-0, but not four times more."""
    return 1.0 + np.log(max(abs(goal_difference), 1)) * 0.6


def run_elo(matches):
    """Go through matches in date order.

    Returns the matches with the rating gap *before* each game, and the final
    ratings. Storing the gap before updating is what keeps the test honest: a
    forecast never sees the result it is trying to predict.
    """
    ratings, gaps, home_after, away_after = {}, [], [], []
    for m in matches.itertuples(index=False):
        home, away = ratings.get(m.home_team, START), ratings.get(m.away_team, START)
        gap = home - away + (0.0 if m.neutral else HOME)
        gaps.append(gap)

        diff = m.home_score - m.away_score
        result = 1.0 if diff > 0 else 0.5 if diff == 0 else 0.0
        moved = importance(m.tournament) * margin_factor(diff) * (result - expected_result(gap))
        ratings[m.home_team], ratings[m.away_team] = home + moved, away - moved
        home_after.append(home + moved)
        away_after.append(away - moved)
    return matches.assign(gap=gaps, home_after=home_after, away_after=away_after), ratings


def expected_goals(gap, params):
    """Average goals for (home, away). params = (base level, effect of the gap)."""
    base, slope = params
    x = np.asarray(gap, dtype=float) / 400.0
    return np.exp(base + slope * x), np.exp(base - slope * x)


def fit_goals(gap, home_goals, away_goals):
    """Find the two parameters that make the past scores most likely."""
    def loss(params):
        lam_h, lam_a = expected_goals(gap, params)
        return np.mean(lam_h - home_goals * np.log(lam_h) + lam_a - away_goals * np.log(lam_a))
    return tuple(float(p) for p in minimize(loss, x0=[0.2, 0.5], method="Nelder-Mead").x)


def score_grid(gap, params):
    """Probability of every scoreline: grid[h, a]."""
    lam_h, lam_a = expected_goals(gap, params)
    goals = np.arange(MAX_GOALS + 1)
    grid = np.outer(poisson.pmf(goals, lam_h), poisson.pmf(goals, lam_a))
    return grid / grid.sum()


def outcome_probabilities(gap, params):
    """(home win, draw, away win)."""
    grid = score_grid(gap, params)
    return np.array([np.tril(grid, -1).sum(), np.trace(grid), np.triu(grid, 1).sum()])
