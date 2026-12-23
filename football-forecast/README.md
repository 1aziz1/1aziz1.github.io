# Football forecast

Win, draw and loss chances for any two national teams.

[Live demo](https://1aziz1.github.io/football-forecast/)

## Run it

```bash
pip install -r requirements.txt
python pipeline.py      # downloads results, rates teams, tests the model, writes data.json
pytest
```

## How it works

1. **Elo rating** (`model.py`): points move from loser to winner after every match since 1872.
2. **Poisson goals**: the rating gap gives the average goals of each side. Two parameters, fitted on 1990 to 2017.
3. **Back-test**: every match since 2018, using only ratings known before kick-off.

| On 8,808 test matches | Model | Simple rival |
|---|---|---|
| Correct result | 60.6% | 47.8% (always "home win") |
| Log loss (lower is better) | 0.871 | 1.051 (fixed past averages) |

## Limits

It knows results only, not injuries or line-ups. It never picks a draw as the most likely result, although 23% of test matches were draws. The home bonus and tournament weights are common-sense values, not fitted ones.

Data: [International football results](https://github.com/martj42/international_results) by Mart Jürisoo. Downloaded, not stored here.
