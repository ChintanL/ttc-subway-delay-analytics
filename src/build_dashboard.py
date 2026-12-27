"""Write docs/index.html: one self-contained page with the data embedded. Run after pipeline.py and forecast.py."""
import json
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def rows(con, sql):
    return [list(r) for r in con.execute(sql).fetchall()]


def main():
    con = duckdb.connect(str(ROOT / "outputs/ttc.duckdb"), read_only=True)
    bt = pd.read_csv(ROOT / "outputs/forecast_backtest.csv")
    data = {
        "months": rows(con, """SELECT year, month, line, cause_group, sum(is_delay)::INT, sum(min_delay)::INT,
                               sum(is_long_delay)::INT FROM v_delay WHERE is_delay = 1 GROUP BY ALL ORDER BY ALL"""),
        "heat": rows(con, """SELECT year, line, weekday_number, hour, sum(min_delay)::INT FROM v_delay
                             WHERE is_delay = 1 GROUP BY ALL ORDER BY ALL"""),
        "stations": rows(con, """SELECT year, line, location, sum(is_delay)::INT, sum(min_delay)::INT,
                                 sum(is_long_delay)::INT FROM v_delay
                                 WHERE is_delay = 1 AND location_type = 'Station' GROUP BY ALL ORDER BY ALL"""),
        "coverage": rows(con, """SELECT rank::INT, location, day_type, shift, running_hours::INT, even_spread_pct::DOUBLE,
                                 running_test_pct::DOUBLE FROM rpt_coverage_blocks WHERE rank <= 100 ORDER BY rank"""),
        "forecast": bt[["week", "actual", "4-week average", "Gradient boosting"]].values.tolist(),
        "scores": pd.read_csv(ROOT / "outputs/forecast_scores.csv").values.tolist(),
    }
    html = (ROOT / "src/dashboard_template.html").read_text(encoding="utf-8")
    out = html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))
    (ROOT / "docs/index.html").write_text(out, encoding="utf-8")
    print(f"docs/index.html {len(out) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
