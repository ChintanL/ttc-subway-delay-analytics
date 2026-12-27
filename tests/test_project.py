import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import clean  # noqa: E402
import forecast  # noqa: E402


@pytest.mark.parametrize("raw,expected", [
    ("BLOOR STATION", ("Bloor-Yonge", "Station")),
    ("YONGE BD STATION", ("Bloor-Yonge", "Station")),
    ("DUNDAS WEST STATION", ("Dundas West", "Station")),
    ("ST. CLAIR STATION (APP", ("St Clair", "Station")),
    ("VMC STATION", ("Vaughan Metropolitan Centre", "Station")),
    ("SHEPPARD WEST TO WILSO", ("Between stations", "Between stations")),
    ("YONGE-UNIVERSITY AND B", ("Line-wide", "Line-wide")),
    ("GREENWOOD YARD", ("Yard or carhouse", "Yard")),
    ("YONGE STATION", ("Unmapped", "Unmapped")),
])
def test_clean_station(raw, expected):
    assert clean.clean_station(raw) == expected


@pytest.mark.parametrize("raw,station,expected", [
    ("YU", None, "Line 1"), ("BLOOR DANFORTH LINES", None, "Line 2"), ("RT", None, "Line 3"), ("SHEP", None, "Line 4"),
    ("YU / BD", None, "Multiple"), ("102 MARKHAM ROAD", None, "Unknown"),
    (float("nan"), "Kipling", "Line 2"), (float("nan"), "Bloor-Yonge", "Unknown"),
])
def test_clean_line(raw, station, expected):
    assert clean.clean_line(raw, station) == expected


def test_cause_group():
    assert clean.cause_group("SUDP") == "Security and disorder"
    assert clean.cause_group("MUI") == "Medical and injury"
    assert clean.cause_group("PUSI") == "Signals, track and power"


def test_forecast_never_sees_the_week_it_predicts():
    idx = pd.date_range("2020-01-06", periods=120, freq="W-MON")
    y = pd.Series(np.random.default_rng(0).normal(100, 10, 120), index=idx)
    changed = y.copy()
    changed.iloc[-1] = 9999
    assert forecast.features(y).iloc[-1].equals(forecast.features(changed).iloc[-1])


@pytest.fixture(scope="module")
def con():
    db = ROOT / "outputs/ttc.duckdb"
    if not db.exists():
        pytest.skip("run src/pipeline.py first")
    return duckdb.connect(str(db), read_only=True)


def test_star_schema_keys(con):
    for dim, key in (("dim_date", "date_key"), ("dim_line", "line_key"), ("dim_location", "location_key"),
                     ("dim_cause", "cause_key")):
        assert con.execute(f"SELECT count(*) = count(DISTINCT {key}) FROM {dim}").fetchone()[0]
        assert con.execute(f"SELECT count(*) FROM fact_delay LEFT JOIN {dim} d USING ({key}) "
                           f"WHERE d.{key} IS NULL").fetchone()[0] == 0


def test_mapping_coverage(con):
    share = con.execute("SELECT avg(CAST(location_type = 'Unmapped' AS INT)) FROM v_delay").fetchone()[0]
    assert share < 0.01


def test_reports_reconcile_to_fact(con):
    total = con.execute("SELECT sum(min_delay) FROM fact_delay").fetchone()[0]
    assert con.execute("SELECT sum(minutes_lost) FROM rpt_monthly_trend").fetchone()[0] == total
    y24 = con.execute("SELECT sum(min_delay) FROM v_delay WHERE year = 2024").fetchone()[0]
    assert con.execute("SELECT sum(minutes_2024) FROM rpt_change_drivers").fetchone()[0] == y24
