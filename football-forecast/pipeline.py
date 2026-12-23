"""Extract -> clean -> rate -> back-test -> export. Run: python pipeline.py"""
import json
from pathlib import Path
from urllib.request import urlretrieve

import numpy as np
import pandas as pd

from model import fit_goals, outcome_probabilities, run_elo

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw" / "results.csv"
URL = "https://raw.githubusercontent.com/martj42/international_results/master/results.csv"
TRAIN = ("1990-01-01", "2017-12-31")   # used to learn the two goal parameters
TEST_FROM = "2018-01-01"               # never used for learning


def extract():
    RAW.parent.mkdir(parents=True, exist_ok=True)
    if not RAW.exists():
        urlretrieve(URL, RAW)
    return pd.read_csv(RAW, parse_dates=["date"])


def clean(df):
    before = len(df)
    df = df.dropna(subset=["home_score", "away_score"])          # fixtures not played yet
    df = df.drop_duplicates(["date", "home_team", "away_team", "home_score", "away_score"])
    df = df.astype({"home_score": int, "away_score": int, "neutral": bool})
    bad = (df.home_team == df.away_team) | (df.home_score < 0) | (df.away_score < 0)
    if bad.any():
        raise ValueError(f"{bad.sum()} impossible matches in the source file")
    print(f"clean: {before} rows in, {len(df)} rows out")
    return df.sort_values("date", kind="stable").reset_index(drop=True)


def backtest(test, params, base_rates):
    """Compare the model with two simple rivals on matches it never learned from."""
    probs = np.array([outcome_probabilities(g, params) for g in test.gap])
    actual = np.select([test.home_score > test.away_score, test.home_score == test.away_score], [0, 1], 2)
    picked = probs[np.arange(len(test)), actual]
    log_loss = float(-np.log(picked).mean())
    base_loss = float(-np.log(base_rates[actual]).mean())

    # Calibration: when the model says 70%, does it happen about 70% of the time?
    said, happened = probs.ravel(), np.eye(3)[actual].ravel()
    bins = np.clip((said * 10).astype(int), 0, 9)
    calibration = [dict(said=round(float(said[bins == b].mean()), 3),
                        happened=round(float(happened[bins == b].mean()), 3),
                        n=int((bins == b).sum())) for b in range(10) if (bins == b).sum() >= 50]
    return dict(matches=len(test), accuracy=round(float((probs.argmax(1) == actual).mean()), 4),
                home_always=round(float((actual == 0).mean()), 4),
                log_loss=round(log_loss, 4), base_log_loss=round(base_loss, 4),
                calibration=calibration)


def yearly_history(rated, teams, first_year=2000):
    """Rating of each team at the end of every year (last known value carried on)."""
    long = pd.concat([
        rated[["date", "home_team", "home_after"]].set_axis(["date", "team", "rating"], axis=1),
        rated[["date", "away_team", "away_after"]].set_axis(["date", "team", "rating"], axis=1),
    ]).sort_values("date", kind="stable")
    table = (long.assign(year=long.date.dt.year).groupby(["team", "year"]).rating.last()
             .unstack("year").ffill(axis=1))
    return table.loc[teams, [y for y in table.columns if y >= first_year]]


def main():
    matches = clean(extract())
    rated, ratings = run_elo(matches)

    train = rated[rated.date.between(*TRAIN)]
    test = rated[rated.date >= TEST_FROM]
    params = fit_goals(train.gap.to_numpy(), train.home_score.to_numpy(), train.away_score.to_numpy())
    diff = np.sign(train.home_score - train.away_score)
    base_rates = np.array([(diff == 1).mean(), (diff == 0).mean(), (diff == -1).mean()])
    report = backtest(test, params, base_rates)

    # Publish only teams that still play: 30+ matches in total, one in the last 3 years.
    sides = pd.concat([matches[["date", "home_team"]].set_axis(["date", "team"], axis=1),
                       matches[["date", "away_team"]].set_axis(["date", "team"], axis=1)])
    seen = sides.groupby("team").date.agg(["count", "max"])
    last = matches.date.max()
    teams = sorted(seen[(seen["count"] >= 30) & (seen["max"] >= last - pd.DateOffset(years=3))].index,
                   key=lambda t: -ratings[t])
    history = yearly_history(rated, teams)

    out = dict(updated=str(last.date()), total=len(matches), params=[round(p, 5) for p in params],
               report=report, years=[int(y) for y in history.columns],
               teams=[dict(name=t, rating=round(ratings[t]),
                           history=[None if pd.isna(v) else round(v) for v in history.loc[t]]) for t in teams])
    (ROOT / "data.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    print({k: v for k, v in report.items() if k != "calibration"}, "params", params)


if __name__ == "__main__":
    main()
