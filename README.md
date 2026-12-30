# Fairfax County stream health trends

A small, rerunnable look at whether streams in Fairfax County, Virginia are getting healthier, using public data.

> **Independent analysis.** This is not a Fairfax County or USGS product, and neither has reviewed it.

**Short answer:** countywide, there is no clear trend from 2004 to 2025. At 14 streams tracked from 2008 to 2017, four measurably improved and none measurably declined. The one-page version is in [SUMMARY.pdf](SUMMARY.pdf).

![Countywide index by year](figures/countywide_index.png)

![Map of station trends](figures/station_map.png)

Every station's yearly scores are in [figures/station_scores.png](figures/station_scores.png). GitHub shows [data/stations.geojson](data/stations.geojson) as a map you can zoom, and ArcGIS and QGIS can open the same file.

## Sources

| Source | Covers | Used for |
|---|---|---|
| [Fairfax County, Watershed Monitoring](https://www.fairfaxcounty.gov/publicworks/stormwater/stream-quality-assessment-program), Stream Quality Index table | 2004 to 2025, about 40 random sites a year, countywide results only | Countywide trend |
| [USGS data release P95S9RFV](https://doi.org/10.5066/P95S9RFV) (Porter and others, 2020) | Water years 2008 to 2017, 14 fixed stations, 132 yearly scores | Yearly station scores |
| [USGS SIR 2023-5027](https://pubs.usgs.gov/publication/sir20235027/full), table 37 | Trend at the same 14 stations | Map, and which stations count as rising |
| [USGS station pages](https://waterdata.usgs.gov/monitoring-location/01645745) | Coordinates and drainage areas | Map |
| U.S. Census Bureau county outlines, 2016 | County boundaries | Map |

## How the indexes work

- **Benthic index (IBI), 0 to 100.** Built from the insects, worms and other small animals found in a stream bed. Each 20-point band is a rating: very poor, poor, fair, good, excellent.
- **Stream Quality Index, 1 to 5.** The average rating of the county's random sites each year, where very poor is 1 and excellent is 5. The county page doesn't print that formula. It was worked out here from the published percentages, and it gives the published value in 21 of 22 years.

## Results

| Question | Result |
|---|---|
| Countywide trend, 2004 to 2025 | +0.10 per decade, 95% range −0.08 to +0.27: not distinguishable from flat |
| Countywide trend, 2010 to 2025 | −0.08 per decade, also not distinguishable from flat |
| Sites rated fair or worse | 80% on average, no clear trend |
| Sites rated very poor | 28% falling to 14% along the trend line. Least-squares p = 0.04, rank test p = 0.08: a hint, not a finding |
| 14 stations together, 2008 to 2017 | +1.7 points a year, or +1.4 without 2009, the lowest year |
| Stations that rose (USGS, p ≤ 0.10) | Flatlick Branch, Big Rocky Run, South Fork Little Difficult Run, Difficult Run |

The two data sets dip in the same years (r = 0.72, 10 years). That suggests a shared cause such as weather, so a single year's rise or fall says little by itself.

## Checks against published numbers

- Station slopes calculated here match USGS table 37 at all 14 stations, to the one decimal it prints. For the 14 together, USGS gives +1.8 a year and this gives +1.7.
- 11 of 14 stations moved up at least one rating from 2009 to 2017, the same count USGS reports.
- The 132 scores match the USGS count: 14 stations over 10 years, less 8 excluded samples.
- The first version of this page used scores estimated from USGS figure 78. The published scores replaced them: the estimates were off by 0.4 point on average and 1.9 at most.
- The county's percentages give 2.7 for 2015, and its table says 2.8.
- The county's percentages for 2010 and 2016 are identical. That may be a coincidence or a copying slip, and only the county can say.

## Limits

- Scores and locations for the county's random sites were not found online, so they can't be mapped here.
- Station data here stops at 2017.
- Sampling ranges treat each year's sites as a simple random sample. The county spreads its sites by stream size, so the true ranges may differ a little. Site counts of 30, 44 and 39 for 2004, 2006 and 2012 are inferred from the percentages.
- Nutrients, bacteria, fish and habitat were left out.
- Nothing here shows why a stream changed.

## Rerun it

```bash
pip install -r requirements.txt
python code/02_analyze.py   # trends, checks, figures, stations.geojson
python code/03_summary.py   # one-page summary (Word file)
```

`data/usgs_ibi_scores.csv` is already here. To rebuild it, download `FFX_Benthic_Macroinvertebrates_2008-2018.csv` from the data release and run `python code/01_extract_scores.py` with its path.
