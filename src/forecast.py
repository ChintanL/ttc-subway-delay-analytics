"""Forecast weekly delay incidents one week ahead and compare simple baselines with two models.

The last 52 full weeks are the test period. Every forecast uses only weeks before the one it predicts.
Run after pipeline.py:  python src/forecast.py
"""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
TEST_WEEKS = 52


def weekly_series(con):
    df = con.execute("""
        SELECT CAST(date_trunc('week', date) AS DATE) AS week, sum(is_delay) AS delays, count(DISTINCT date) AS days
        FROM v_delay GROUP BY 1 HAVING days = 7 ORDER BY 1""").df()
    df["week"] = pd.to_datetime(df["week"])
    return df.set_index("week")["delays"].astype(float)


def features(y):
    x = pd.DataFrame({f"lag_{k}": y.shift(k) for k in (1, 2, 3, 4, 52)})
    x["mean_4"] = y.shift(1).rolling(4).mean()
    x["mean_12"] = y.shift(1).rolling(12).mean()
    angle = 2 * np.pi * y.index.dayofyear / 365.25
    x["sin"], x["cos"] = np.sin(angle), np.cos(angle)
    return x


def backtest(y, test_weeks=TEST_WEEKS):
    x = features(y)
    rows = []
    for week in y.index[-test_weeks:]:
        past = x.index < week
        xt, yt = x[past].dropna(), y[past]
        yt = yt.loc[xt.index]
        now = x.loc[[week]]
        ridge = make_pipeline(StandardScaler(), Ridge(alpha=10)).fit(xt, yt)
        trees = GradientBoostingRegressor(n_estimators=150, max_depth=2, learning_rate=0.05,
                                          subsample=0.8, random_state=0).fit(xt, yt)
        rows.append({"week": week, "actual": y[week],
                     "Last week": now["lag_1"].iloc[0], "Same week last year": now["lag_52"].iloc[0],
                     "4-week average": now["mean_4"].iloc[0], "12-week average": now["mean_12"].iloc[0],
                     "Ridge regression": ridge.predict(now)[0], "Gradient boosting": trees.predict(now)[0]})
    return pd.DataFrame(rows).set_index("week")


def score(pred):
    out = [{"method": m, "mae": (pred[m] - pred["actual"]).abs().mean(),
            "mape_pct": 100 * ((pred[m] - pred["actual"]).abs() / pred["actual"]).mean(),
            "bias": (pred[m] - pred["actual"]).mean()} for m in pred.columns if m != "actual"]
    return pd.DataFrame(out).sort_values("mae").round(2).reset_index(drop=True)


if __name__ == "__main__":
    con = duckdb.connect(str(ROOT / "outputs/ttc.duckdb"), read_only=True)
    pred = backtest(weekly_series(con))
    pred.round(1).to_csv(ROOT / "outputs/forecast_backtest.csv")
    scores = score(pred)
    scores.to_csv(ROOT / "outputs/forecast_scores.csv", index=False)
    print(f"{len(pred)} test weeks, average {pred['actual'].mean():.0f} delays a week")
    print(scores.to_string(index=False))
