"""Build the warehouse: raw Excel -> staging -> star schema -> analysis tables.

Run from the project root:  python src/pipeline.py
"""
from pathlib import Path
import sys

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import clean  # noqa: E402

COLS = ["Date", "Time", "Station", "Code", "Min Delay", "Min Gap", "Bound", "Line", "Vehicle"]


def extract():
    frames = []
    for path in sorted((ROOT / "data/raw").glob("*.xlsx")):
        for sheet in pd.read_excel(path, sheet_name=None).values():
            frames.append(sheet[COLS].assign(source_file=path.name))
    return pd.concat(frames, ignore_index=True)


def stage(raw):
    df = raw.copy()
    df.columns = ["date", "time", "raw_station", "code", "min_delay", "min_gap", "bound", "raw_line", "vehicle",
                  "source_file"]
    df["occurred_at"] = pd.to_datetime(
        pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d") + " " + df["time"].astype(str).str[:5])
    df["code"] = df["code"].astype(str).str.strip().str.upper()
    places = {s: clean.clean_station(s) for s in df["raw_station"].unique()}
    df["location"] = df["raw_station"].map(lambda s: places[s][0])
    df["location_type"] = df["raw_station"].map(lambda s: places[s][1])
    df["line"] = [clean.clean_line(a, b) for a, b in zip(df["raw_line"], df["location"])]
    df["raw_line"] = df["raw_line"].astype("string")
    df["bound"] = df["bound"].astype("string").where(df["bound"].isin(list("NSEW")))
    for c in ("min_delay", "min_gap", "vehicle"):
        df[c] = pd.to_numeric(df[c]).astype(int)
    return df.drop(columns=["date", "time"])


def code_table():
    ref = ROOT / "data/reference"
    csv = pd.read_csv(ref / "ttc-code-descriptions.csv", encoding="latin1")
    names = dict(zip(csv["CODE"].str.strip(), csv["DESCRIPTION"]))
    old = pd.read_excel(ref / "ttc-subway-delay-codes.xlsx", header=None)
    for k, v in ((2, 3), (6, 7)):
        for code, text in zip(old[k], old[v]):
            if isinstance(code, str) and " " not in code.strip():
                names.setdefault(code.strip(), text)
    return pd.DataFrame([(c, clean.fix_text(t), clean.cause_group(c)) for c, t in names.items()],
                        columns=["code", "description", "cause_group"])


def build(db_path=ROOT / "outputs/ttc.duckdb"):
    db_path = Path(db_path)
    db_path.unlink(missing_ok=True)
    con = duckdb.connect(str(db_path))
    con.register("stg_df", stage(extract()))
    con.register("code_df", code_table())
    con.execute("CREATE TABLE stg_delays AS SELECT * FROM stg_df")
    con.execute("CREATE TABLE ref_codes AS SELECT * FROM code_df")
    con.execute((ROOT / "sql/01_star_schema.sql").read_text())
    checks = con.execute((ROOT / "sql/02_quality_checks.sql").read_text()).df()
    checks.to_csv(ROOT / "outputs/quality_checks.csv", index=False)
    print(checks.to_string(index=False))
    if (checks["status"] == "FAIL").any():
        raise SystemExit("Quality checks failed")
    for q in sorted((ROOT / "sql/analysis").glob("*.sql")):
        name = q.stem.split("_", 1)[1]
        con.execute(f"CREATE TABLE rpt_{name} AS {q.read_text().rstrip().rstrip(';')}")
        con.execute(f"COPY rpt_{name} TO '{ROOT / 'outputs' / (name + '.csv')}' (HEADER)")
    for t in ("dim_date", "dim_location", "dim_line", "dim_cause", "fact_delay"):
        con.execute(f"COPY (SELECT * FROM {t} ORDER BY 1) TO '{ROOT / 'powerbi/data' / (t + '.csv')}' (HEADER)")
    return con


if __name__ == "__main__":
    build().close()
