"""Build the one-page summary (SUMMARY.docx) from the figures. Convert to PDF with LibreOffice or Word."""
from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
doc = Document()
s = doc.sections[0]
s.page_width, s.page_height = Inches(8.5), Inches(11)
s.left_margin = s.right_margin = Inches(0.75)
s.top_margin = s.bottom_margin = Inches(0.55)
base = doc.styles["Normal"]
base.font.name, base.font.size = "Arial", Pt(9.5)
base.paragraph_format.space_after, base.paragraph_format.line_spacing = Pt(3), 1.05


def para(text, size=None, bold=False, color=None, after=None, style=None):
    p = doc.add_paragraph(style=style)
    for i, part in enumerate(text.split("**")):
        run = p.add_run(part)
        run.bold = bold or i % 2 == 1
        if size: run.font.size = Pt(size)
        if color: run.font.color.rgb = RGBColor.from_string(color)
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return p


def head(text):
    p = para(text, 11, True, after=2)
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.keep_with_next = True


para("Is stream health in Fairfax County getting better?", 17, True, after=1)
para("Independent analysis of public data, December 2026. Not a Fairfax County or USGS product.", 9, color="666666", after=5)
para("**Countywide, there is no clear trend from 2004 to 2025. At 14 streams tracked from 2008 to 2017, "
     "four measurably improved and none measurably declined.**", 10.5, after=4)

t = doc.add_table(rows=1, cols=2)
t.autofit = False
for col, w in zip(t.columns, [4.05, 2.95]):
    col.width = Inches(w)
for cell, name, w in zip(t.rows[0].cells, ["countywide_index.png", "station_map.png"], [4.05, 2.95]):
    cell.width = Inches(w)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(ROOT / "figures" / name), width=Inches(w - 0.18))

head("What the data shows")
for b in [
    "**Countywide:** the index averages 2.5 on a scale of 1 (very poor) to 5 (excellent). Its trend is +0.10 per decade, with a 95% "
    "range of \u22120.08 to +0.27, so it can\u2019t be told apart from no change. About 80% of sites rate fair or worse.",
    "**Fewer very poor sites, perhaps:** along the trend line their share falls from 28% to 14%. One test supports this (p = 0.04) and "
    "another falls short (p = 0.08), so treat it as a question to check.",
    "**Fixed stations:** Flatlick Branch, Big Rocky Run, South Fork Little Difficult Run and Difficult Run rose by 3 to 6 points a year on a "
    "100-point index. All 14 together rose 1.8 a year, or 1.4 when 2009, the lowest year, is left out.",
    "**Good and bad years are shared:** both data sets dip in 2009 and 2012 (r = 0.72 over 10 years). A shared cause such as weather is likely, "
    "so one year\u2019s rise or fall says little by itself.",
]:
    para(b, style="List Bullet", after=2)

head("Method")
para("Insects, worms and other small streambed animals are sampled and scored 0 to 100, in five equal bands from very poor to excellent. The county samples "
     "about 40 randomly chosen sites a year and averages their ratings (1 to 5) into its Stream Quality Index. Trends here are least-squares lines, "
     "checked with a rank test. A station counts as improved where USGS found p \u2264 0.10. Sampling ranges treat each year\u2019s sites as a simple random sample.")
head("Checked against published figures")
para("The index recomputed from the county\u2019s percentages matches its published value in 21 of 22 years after rounding (2015 gives 2.7, not 2.8). "
     "Station trends match the USGS table within 0.1 point a year, and 11 of 14 stations moved up a rating from 2009 to 2017, as USGS reports.")
head("Limits")
para("Scores and locations for the county\u2019s random sites were not found online, so the map shows only the 14 USGS stations and stops at 2017. Their "
     "yearly scores were read off a published chart, to about 1 point; USGS offers the exact values. The county table lists identical "
     "percentages for 2010 and 2016, which is worth asking about. Nutrient, bacteria and fish data were left out. Nothing here shows why a stream changed.")
head("Sources")
para("Fairfax County Watershed Monitoring page, Stream Quality Index table (read Dec 30, 2026). Fairfax County biological monitoring procedures manual. Webber and others, 2023, "
     "USGS SIR 2023-5027, figure 78 and table 37. Exact station data: Porter and others, 2021, doi.org/10.5066/P95S9RFV. "
     "Map outlines: U.S. Census Bureau, 2016.", 8.5, after=3)
doc.core_properties.author = ""
doc.core_properties.title = "Is stream health in Fairfax County getting better?"
doc.save(ROOT / "SUMMARY.docx")
