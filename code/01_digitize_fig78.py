"""Read the yearly benthic IBI scores off Figure 78 of USGS SIR 2023-5027.

The USGS publishes the exact scores in a data release (doi.org/10.5066/P95S9RFV).
This script is the stand-in used here: it finds each black dot in the published
figure and converts its height to a score. Expect about +/-1 point per reading.
Replace data/usgs_ibi_scores.csv with the official values when you have them.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[1]
A, B = (47, 315, 326, 594), (8, 276, 287, 555)          # left/right frame of each panel, px
PARTS = [                                                # image, frames, (top, bottom) per row, panels
    (1, A, [(15, 140), (160, 285)], ["BRR", "CAPT HICK", "DEAD", "DIFF"]),
    (2, B, [(15, 140), (160, 285)], ["CAPT HICK", "CASTLE", "DIFF", "FLAT"]),
    (3, A, [(19, 144), (163, 288)], ["FROG", "INDIAN", "OCSB", "PHCT"]),
    (4, B, [(19, 144), (162.5, 288)], ["INDIAN", "LIL DIFF", "PHCT", "PSB"]),
    (5, A, [(9, 134), (153, 278)], ["OCSB", "PHCT", "SFLIL", "TRKYCK"]),
]
PX_PER_YEAR, FIRST_TICK = 24.4, 24.3

rows = []
for part, frames, tb, names in PARTS:
    rgb = np.asarray(Image.open(ROOT / f"source_figures/fig78_part{part}.png").convert("RGB")).astype(int)
    brightest = rgb.max(axis=2)                          # red trend lines stay bright here, black dots do not
    for k, code in enumerate(names):
        top, bot = tb[k // 2]
        left, right = frames[(k % 2) * 2:(k % 2) * 2 + 2]
        for year in range(2008, 2018):
            x = left + FIRST_TICK + (year - 2008) * PX_PER_YEAR
            if part in (2, 4) and code in ("CASTLE", "FLAT", "LIL DIFF", "PSB"):
                x = left + FIRST_TICK + (year - 2008) * 24.05   # right-hand column is drawn slightly narrower
            x0, x1 = int(round(x)) - 5, int(round(x)) + 6
            y0, y1 = int(top) - 3, int(bot) + 1
            win = brightest[y0:y1, x0:x1]
            # a dot is a solid dark disc: keep only dark areas that survive a 3x3 opening
            solid = nd.binary_opening(win < 120, structure=np.ones((3, 3)))
            lab, n = nd.label(solid)
            size = {}
            for j, box in enumerate(nd.find_objects(lab), 1):
                h, wd = (b.stop - b.start for b in box)
                if h <= 9 and wd <= 9:                   # skips the mouse pointer caught in part 5
                    size[j] = (lab == j).sum()
            if not size:
                continue
            best = max(size, key=size.get)
            keep = nd.binary_dilation(lab == best, iterations=3) & (win < 170)   # 3 px: a trend line can split a dot
            w = np.where(keep, 200 - win, 0).astype(float)
            yc = (w * np.arange(y0, y1)[:, None]).sum() / w.sum()
            rows.append((code, year, 100 * (bot - yc) / (bot - top), part))

df = pd.DataFrame(rows, columns=["code", "year", "ibi", "part"])
spread = df.groupby(["code", "year"]).ibi.agg(lambda s: s.max() - s.min()).max()
out = df.groupby(["code", "year"], as_index=False).ibi.mean().round(1)
out.to_csv(ROOT / "data/usgs_ibi_scores.csv", index=False)
print(f"{len(out)} scores at {out.code.nunique()} stations; panels read twice differ by at most {spread:.1f} points")
print(out.pivot(index="code", columns="year", values="ibi"))
