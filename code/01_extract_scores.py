"""Take the yearly benthic IBI scores out of the USGS data release.

Download FFX_Benthic_Macroinvertebrates_2008-2018.csv from doi.org/10.5066/P95S9RFV, then run:
    python code/01_extract_scores.py path/to/FFX_Benthic_Macroinvertebrates_2008-2018.csv
Writes data/usgs_ibi_scores.csv, which is already in this repository.
"""
import sys
from io import StringIO
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
lines = Path(sys.argv[1]).read_text(encoding="utf-8-sig").splitlines()
start = next(i for i, line in enumerate(lines) if line.startswith("Station,STAID"))   # notes sit above the table
df = pd.read_csv(StringIO("\n".join(lines[start:])), dtype={"STAID": str}, keep_default_na=False)
df = df[df.STAID != "N/A"]                               # drops "Meadows", which has no USGS station number

stations = pd.read_csv(ROOT / "data/usgs_stations.csv", dtype=str)
assert set(zip(df.Station, df.STAID)) == set(zip(stations.code, stations.station_id)), "stations do not match"
out = df[["Station", "WY", "IBI"]].set_axis(["code", "year", "ibi"], axis=1).astype({"year": int, "ibi": float})
out = out.sort_values(["code", "year"]).round(2)
out.to_csv(ROOT / "data/usgs_ibi_scores.csv", index=False)
print(f"{len(out)} scores at {out.code.nunique()} stations, {out.year.min()} to {out.year.max()}")
