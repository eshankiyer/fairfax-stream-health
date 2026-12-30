"""Trends in Fairfax County stream health: countywide index and 14 fixed stations.

Reads data/*.csv, writes data/results_*.csv, data/stations.geojson and figures/*.png.
Run from anywhere:  python code/02_analyze.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon as Patch
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DATA, FIG = ROOT / "data", ROOT / "figures"
FIG.mkdir(exist_ok=True)

BLUE, RED, INK, MUTED, GRID, LAND = "#257de0", "#dc3c3d", "#191919", "#666666", "#e4e4e4", "#f4f4f2"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK, "axes.spines.top": False,
    "axes.spines.right": False, "xtick.major.size": 0, "ytick.major.size": 0,
})
CREDIT = "Independent analysis of public data. Not a Fairfax County or USGS product."

# ---------------------------------------------------------------- 1. countywide index, 2004-2025
sqi = pd.read_csv(DATA / "sqi_countywide.csv")
pct = sqi.filter(like="pct_").to_numpy() / 100
score = np.arange(1, 6)                                   # very poor = 1 ... excellent = 5
sqi["sqi_recomputed"] = pct @ score
# The county samples 40 sites a year; the 2004, 2006 and 2012 percentages only fit 30, 44 and 39 sites.
sqi["n_sites"] = sqi.year.map({2004: 30, 2006: 44, 2012: 39}).fillna(40).astype(int)
sqi["se"] = np.sqrt((pct @ score**2 - sqi.sqi_recomputed**2) / sqi.n_sites)
sqi["fair_or_worse"] = sqi.pct_very_poor + sqi.pct_poor + sqi.pct_fair


def trend(x, y):
    """Least-squares slope with 95% range, plus the Kendall rank test as a second opinion."""
    o = stats.linregress(x, y)
    half = stats.t.ppf(0.975, len(x) - 2) * o.stderr
    return dict(n=len(x), slope=o.slope, low=o.slope - half, high=o.slope + half, p=o.pvalue,
                kendall_p=stats.kendalltau(x, y).pvalue, start=o.intercept + o.slope * min(x),
                end=o.intercept + o.slope * max(x))


rows = []
for label, sub in [("2004-2025", sqi), ("2004-2022", sqi[sqi.year <= 2022]), ("2008-2017", sqi[sqi.year.between(2008, 2017)]),
                   ("2010-2025", sqi[sqi.year >= 2010])]:
    rows.append(dict(series="Stream Quality Index", years=label, **trend(sub.year, sub.sqi_recomputed)))
for col in ["pct_very_poor", "fair_or_worse"]:
    rows.append(dict(series=col, years="2004-2025", **trend(sqi.year, sqi[col])))
county = pd.DataFrame(rows)
county.round(4).to_csv(DATA / "results_countywide_trends.csv", index=False)
w = 1 / sqi.se**2
mean = (w * sqi.sqi_recomputed).sum() / w.sum()
q_stat = (w * (sqi.sqi_recomputed - mean) ** 2).sum()
print(county.round(3).to_string(index=False))
print(f"mean index {mean:.2f}; typical 95% range for one year +/-{1.96 * sqi.se.mean():.2f}; "
      f"more year-to-year swing than chance alone: p={stats.chi2.sf(q_stat, len(sqi) - 1):.3f}")
print("published vs recomputed index, largest gap:")
gap = (sqi.sqi - sqi.sqi_recomputed).abs()
print(sqi.loc[gap.nlargest(2).index, ["year", "sqi", "sqi_recomputed"]].round(3).to_string(index=False))
sqi.round(3).to_csv(DATA / "results_countywide_by_year.csv", index=False)

# ---------------------------------------------------------------- 2. fourteen fixed stations, 2008-2017
st = pd.read_csv(DATA / "usgs_stations.csv", dtype={"station_id": str}).set_index("code")
ibi = pd.read_csv(DATA / "usgs_ibi_scores.csv")
site = pd.DataFrame({c: trend(g.year.to_numpy(), g.ibi.to_numpy()) for c, g in ibi.groupby("code")}).T
site["mean_ibi"] = ibi.groupby("code").ibi.mean()
site = st.join(site.drop(columns=["start", "end"]))
site["gap_from_usgs"] = site.slope - site.usgs_change_per_year


def pooled(d):
    y = d.ibi - d.groupby("code").ibi.transform("mean")
    t = d.year - d.groupby("code").year.transform("mean")
    return (y * t).sum() / (t**2).sum()


rng = np.random.default_rng(0)
groups = [g for _, g in ibi.groupby("code")]
boot = [pooled(pd.concat([g.assign(code=k) for k, g in enumerate(groups[j] for j in rng.integers(0, 14, 14))]))
        for _ in range(2000)]
print(f"\npooled change across 14 stations {pooled(ibi):.2f} points a year "
      f"(95% range {np.percentile(boot, 2.5):.2f} to {np.percentile(boot, 97.5):.2f}, resampling stations); USGS says 1.8")
print(f"without 2009, the lowest year: {pooled(ibi[ibi.year != 2009]):.2f}")
wide = ibi.pivot(index="code", columns="year", values="ibi")
band = lambda s: np.digitize(s, [20, 40, 60, 80])
print("up at least one rating, 2009 to 2017:", int((band(wide[2017]) > band(wide[2009])).sum()), "of 14; USGS says 11")
both = ibi.assign(dev=ibi.ibi - ibi.groupby("code").ibi.transform("mean")).groupby("year").dev.mean()
j = pd.concat([both, sqi.set_index("year").sqi_recomputed], axis=1).dropna()
print(f"stations and countywide index move together year to year: r={j.corr().iloc[0, 1]:.2f}, "
      f"p={stats.pearsonr(j.iloc[:, 0], j.iloc[:, 1]).pvalue:.3f}, {len(j)} years")
print(site[["usgs_change_per_year", "slope", "p", "kendall_p", "usgs_significant", "mean_ibi"]].astype(
    {"slope": float, "p": float, "kendall_p": float}).round(3))
print(f"largest gap from USGS slopes: {site.gap_from_usgs.abs().max():.2f}")
site.reset_index().round(3).to_csv(DATA / "results_station_trends.csv", index=False)

feats = [dict(type="Feature", geometry=dict(type="Point", coordinates=[r.lon, r.lat]), properties={
    "station": r["name"], "usgs_id": r.station_id, "ibi_change_per_year_2008_2017": r.usgs_change_per_year,
    "significant_p_0.10": r.usgs_significant, "mean_ibi": round(float(r.mean_ibi), 1),
    "marker-color": BLUE if r.usgs_significant == "yes" else "#9a9a9a"}) for _, r in site.iterrows()]
(DATA / "stations.geojson").write_text(json.dumps(dict(type="FeatureCollection", features=feats), indent=1))

# ---------------------------------------------------------------- figure 1: countywide index
fig, ax = plt.subplots(figsize=(8.2, 4.3), dpi=200)
x = sqi.year.to_numpy()
o = stats.linregress(x, sqi.sqi_recomputed)
xs = np.linspace(2004, 2025, 100)
resid = sqi.sqi_recomputed - (o.intercept + o.slope * x)
s = np.sqrt((resid**2).sum() / (len(x) - 2))
half = stats.t.ppf(0.975, len(x) - 2) * s * np.sqrt(1 / len(x) + (xs - x.mean()) ** 2 / ((x - x.mean()) ** 2).sum())
ax.fill_between(xs, o.intercept + o.slope * xs - half, o.intercept + o.slope * xs + half, color=BLUE, alpha=0.10, lw=0)
ax.plot(xs, o.intercept + o.slope * xs, color=BLUE, lw=2)
ax.errorbar(x, sqi.sqi_recomputed, yerr=1.96 * sqi.se, fmt="none", ecolor="#b9b9b9", elinewidth=1.2, zorder=2)
ax.plot(x, sqi.sqi_recomputed, "o", ms=7, mfc=INK, mec="white", mew=1.2, zorder=3)
for yr, dy in [(2009, -0.52), (2022, -0.44), (2025, 0.38)]:
    v = sqi.set_index("year").sqi_recomputed[yr]
    ax.text(yr, v + dy, f"{yr}: {sqi.set_index('year').sqi[yr]:.1f}", ha="center", va="center", fontsize=8.5)
ax.set(ylim=(1, 5), xlim=(2003.2, 2025.9), yticks=range(1, 6), xticks=range(2004, 2026, 3))
ax.set_yticklabels(["1  Very poor", "2  Poor", "3  Fair", "4  Good", "5  Excellent"])
ax.grid(axis="y", color=GRID, lw=0.8)
ax.set_axisbelow(True)
ax.spines["left"].set_visible(False)
fig.text(0.02, 0.955, "Countywide stream health: between poor and fair since 2004, no clear trend", fontsize=12.5, weight="bold")
fig.text(0.02, 0.905, "Fairfax County Stream Quality Index. Bars: 95% sampling range for about 40 random sites. "
         "Line: trend with 95% band.", fontsize=8.5, color=MUTED)
fig.text(0.02, 0.02, f"Source: Fairfax County Stream Quality Index table, read Dec 30, 2026. {CREDIT}", fontsize=7, color=MUTED)
fig.subplots_adjust(left=0.13, right=0.98, top=0.86, bottom=0.12)
fig.savefig(FIG / "countywide_index.png")

# ---------------------------------------------------------------- figure 2: station map
fig, ax = plt.subplots(figsize=(7.4, 7.2), dpi=200)
outlines = json.loads((DATA / "county_outlines.geojson").read_text())["features"]
for f in outlines:
    g = f["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    inside = f["properties"]["name"] == "Fairfax County"
    for p in polys:
        ax.add_patch(Patch(p[0], closed=True, fc="white" if inside else LAND, ec="#8a8a8a" if inside else "#cfcfcf",
                           lw=1.3 if inside else 0.7, zorder=2 if inside else 1))
    if f["properties"]["name"] in ("Fairfax City", "Falls Church"):
        for p in polys:
            ax.add_patch(Patch(p[0], closed=True, fc=LAND, ec="#cfcfcf", lw=0.7, zorder=2.5))
for name, lon, lat in [("LOUDOUN", -77.50, 39.02), ("PRINCE WILLIAM", -77.43, 38.675), ("ARLINGTON", -77.105, 38.882),
                       ("ALEXANDRIA", -77.086, 38.818), ("MARYLAND", -77.16, 39.02), ("Fairfax City", -77.300, 38.846)]:
    ax.text(lon, lat, name, fontsize=6.5, color="#9a9a9a", ha="center", va="center", zorder=3)
LABEL = {  # text position (lon, lat), alignment, text
    "DIFF": (-77.318, 38.884, "left", "Difficult Run"), "LIL DIFF": (-77.343, 38.945, "right", "Little\nDifficult Run"),
    "SFLIL": (-77.318, 38.907, "left", "South Fork\nLittle Difficult Run"), "OCSB": (-77.243, 38.937, "left", "Old Courthouse\nSpring Branch"),
    "CAPT HICK": (-77.289, 39.001, "center", "Captain\nHickory Run"), "DEAD": (-77.189, 38.961, "right", "Dead Run"),
    "INDIAN": (-77.172, 38.780, "right", "Indian Run"), "TRKYCK": (-77.172, 38.815, "right", "Turkeycock Run"),
    "PSB": (-77.080, 38.743, "right", "Paul Spring Branch"), "FLAT": (-77.417, 38.909, "center", "Flatlick Branch"),
    "FROG": (-77.446, 38.862, "right", "Frog Branch"), "BRR": (-77.408, 38.847, "center", "Big Rocky Run"),
    "PHCT": (-77.337, 38.798, "left", "Popes Head Creek\ntributary"), "CASTLE": (-77.381, 38.771, "center", "Castle Creek")}
LEADER = {"LIL DIFF", "INDIAN", "TRKYCK", "FROG"}
SHORT = {"DIFF": "Difficult Run", "LIL DIFF": "Little Difficult Run", "SFLIL": "S.F. Little Difficult Run",
         "OCSB": "Old Courthouse Spring Br.", "CAPT HICK": "Captain Hickory Run", "DEAD": "Dead Run", "INDIAN": "Indian Run",
         "TRKYCK": "Turkeycock Run", "PSB": "Paul Spring Branch", "FLAT": "Flatlick Branch", "FROG": "Frog Branch",
         "BRR": "Big Rocky Run", "PHCT": "Popes Head Cr. tributary", "CASTLE": "Castle Creek"}
SPREAD = {"LIL DIFF": (-0.004, 0.005), "SFLIL": (0.004, -0.004), "FLAT": (-0.005, 0.004), "FROG": (0.007, -0.002),
          "INDIAN": (-0.006, -0.005), "TRKYCK": (0.004, 0.005), "BRR": (0, -0.003)}
for code, r in site.iterrows():
    dx, dy = SPREAD.get(code, (0, 0))
    up = r.usgs_significant == "yes"
    ax.plot(r.lon + dx, r.lat + dy, "o", ms=6 + 1.9 * abs(r.usgs_change_per_year), mfc=BLUE if up else "white",
            mec="white" if up else MUTED, mew=1.2 if up else 1.6, zorder=5)
    lx, ly, ha, txt = LABEL[code]
    if code in LEADER:
        tip = {"left": -0.004, "right": 0.004, "center": 0}[ha]
        ax.plot([r.lon + dx, lx + tip], [r.lat + dy, ly - (0.006 if ha == "center" else 0)], color="#9a9a9a", lw=0.8, zorder=4)
    ax.text(lx, ly, f"{txt} {r.usgs_change_per_year:+.1f}".replace("-", "\u2212"), ha=ha, va="center", fontsize=8, linespacing=1.15,
            weight="bold" if up else "normal", zorder=6)
ax.set(xlim=(-77.58, -76.99), ylim=(38.595, 39.065), xticks=[], yticks=[], facecolor=LAND)
ax.set_aspect(1 / np.cos(np.radians(38.83)))
for sp in ax.spines.values():
    sp.set_visible(False)
ax.legend(handles=[Line2D([], [], marker="o", ls="", ms=11, mfc=BLUE, mec="white", label="Rising (USGS test, p \u2264 0.10)"),
                   Line2D([], [], marker="o", ls="", ms=9, mfc="white", mec=MUTED, mew=1.6, label="No clear change")],
          loc="lower left", frameon=False, fontsize=8.5, title="Larger dot = bigger yearly change", title_fontsize=8)
fig.text(0.02, 0.965, "Four of 14 monitored streams measurably improved from 2008 to 2017", fontsize=12.5, weight="bold")
fig.text(0.02, 0.935, "Average change per year in the benthic index (0 to 100, from streambed insects and other small animals)",
         fontsize=8.5, color=MUTED)
fig.text(0.02, 0.018, "Sources: USGS SIR 2023-5027, table 37; USGS station pages; Census county outlines (2016). "
         f"Close pairs are nudged apart.\n{CREDIT}", fontsize=7, color=MUTED)
fig.subplots_adjust(left=0.02, right=0.98, top=0.92, bottom=0.06)
fig.savefig(FIG / "station_map.png")

# ---------------------------------------------------------------- figure 3: every station, year by year
fig, axes = plt.subplots(3, 5, figsize=(10.2, 6.0), dpi=200, sharex=True, sharey=True)
order = site.usgs_change_per_year.sort_values(ascending=False).index
for ax, code in zip(axes.flat, order):
    g, r = ibi[ibi.code == code], site.loc[code]
    color = BLUE if r.usgs_significant == "yes" else MUTED
    f = stats.linregress(g.year, g.ibi)
    ax.plot([g.year.min(), g.year.max()], [f.intercept + f.slope * v for v in (g.year.min(), g.year.max())], color=color, lw=2)
    ax.plot(g.year, g.ibi, "o", ms=5, mfc=INK, mec="white", mew=0.8, clip_on=False, zorder=3)
    ax.set_title(SHORT[code], fontsize=8.2, loc="left", weight="bold" if color == BLUE else "normal", color=INK, pad=13)
    ax.text(0, 1.03, f"{r.usgs_change_per_year:+.1f} a year".replace("-", "\u2212"), transform=ax.transAxes, fontsize=7.5, color=MUTED)
    ax.set(ylim=(0, 100), yticks=[0, 20, 40, 60, 80, 100], xticks=[2008, 2012, 2017], xlim=(2007.3, 2017.7))
    ax.grid(axis="y", color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
for ax in axes.flat[len(order):]:
    ax.axis("off")
    ax.legend(handles=[Line2D([], [], color=BLUE, lw=2, label="Rising (p \u2264 0.10)"), Line2D([], [], color=MUTED, lw=2, label="No clear change"),
                       Line2D([], [], marker="o", ls="", ms=5, mfc=INK, mec="white", label="Yearly score")], loc="center left", frameon=False, fontsize=8)
axes[1, 4].tick_params(labelbottom=True)
fig.text(0.02, 0.96, "Year-by-year benthic index at the 14 stations", fontsize=12.5, weight="bold")
fig.text(0.02, 0.925, "Below 20 very poor, 20 to 40 poor, 40 to 60 fair, 60 to 80 good, 80 and up excellent", fontsize=8.5, color=MUTED)
fig.text(0.02, 0.015, f"Sources: USGS data release, doi.org/10.5066/P95S9RFV (yearly scores); USGS SIR 2023-5027, table 37 (trends). {CREDIT}", fontsize=7, color=MUTED)
fig.subplots_adjust(left=0.04, right=0.985, top=0.84, bottom=0.085, hspace=0.5, wspace=0.12)
fig.savefig(FIG / "station_scores.png")
