"""Drawing helpers for the defense deck of the LaTeX edition (build_defense_deck.py).

Reuses the RTL text, box, footer and notes helpers of scripts/build_pptx.py, and reads every
result number from thesis-latex/generated/ (values.tex and figdata/), which gen_values.py writes
from results/. Nothing here holds a result number.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import build_pptx as B  # noqa: E402
from pptx.chart.data import CategoryChartData  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE  # noqa: E402
from pptx.enum.dml import MSO_LINE  # noqa: E402
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE  # noqa: E402
from pptx.util import Emu, Inches, Pt  # noqa: E402

GEN = ROOT / "thesis-latex" / "generated"
MX, RIGHT, CW = B.MX, B.RIGHT, B.CONTENT_W
PRIMARY, PRIMARY_SOFT, PRIMARY_DARK, ACCENT, ACCENT_SOFT, ACCENT_INK = (
    B.PRIMARY, B.PRIMARY_SOFT, B.PRIMARY_DARK, B.ACCENT, B.ACCENT_SOFT, B.ACCENT_INK)
MUTED, BORDER, CARD, WHITE = B.MUTED, B.BORDER, B.CARD, B.WHITE
GRAY = "94A3B8"
LIGHT = "EEF2F6"
LRE, PDF, LRM = "\u202a", "\u202c", "\u200e"
MINUS = "\u2212"

# ------------------------------------------------------------------ values from the generator
_VALS: dict[str, str] = {}
USED: set[str] = set()


def _load_values():
    txt = (GEN / "values.tex").read_text(encoding="utf-8")
    for m in re.finditer(r"\\DefVal\{([^}]+)\}\{(.*)\}\s*$", txt, re.M):
        _VALS[m.group(1)] = m.group(2)


def _plain(tex: str) -> str:
    s = tex.replace("{,}", ",").replace("\\;", " ").replace("\\,", " ").replace("$", "")
    s = s.replace("\\text{--}", "–").replace("\\%", "%").replace("{", "").replace("}", "")
    sup = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    s = re.sub(r"\\times\s*10\^\{?(-?\d+)\}?", lambda m: "×10" + m.group(1).translate(sup), s)
    s = re.sub(r"(?<![\w.])-(?=\d)", MINUS, s)
    return s.strip()


def raw(key: str) -> str:
    """The value as printed in the thesis (plain text, Unicode minus)."""
    if not _VALS:
        _load_values()
    if key not in _VALS:
        raise SystemExit(f"unknown value key: {key}")
    USED.add(key)
    return _plain(_VALS[key])


def num(key: str) -> float:
    return float(raw(key).replace(MINUS, "-").replace(",", "").replace("+", ""))


def v(key: str) -> str:
    """Value wrapped left-to-right for use inside an Arabic sentence."""
    return LRE + raw(key) + PDF


def ci(prefix: str) -> str:
    return LRE + f"[{raw(prefix + '.lo')},\u00a0{raw(prefix + '.hi')}]" + PDF


def est(prefix: str) -> str:
    """«Δ̄ [lo, hi]» as one left-to-right unit (two adjacent embeddings may be reordered by bidi)."""
    return LRE + f"{raw(prefix + '.delta')}\u00a0[{raw(prefix + '.lo')},\u00a0{raw(prefix + '.hi')}]" + PDF


def pct(key: str) -> str:
    return LRE + raw(key) + "%" + PDF


def ltr(text: str) -> str:
    """Latin run kept left-to-right; a short one (a formula, a label) is also kept on one line."""
    return LRE + (text.replace(" ", "\u00a0") if len(text) <= 24 else text) + PDF


def cellnum(text: str) -> str:
    """Table cell holding only a number or interval: style_cell forces it LTR."""
    return LRM + text + LRM


_REFS: dict[str, str] = {}


def ref(label: str) -> str:
    """Number of a thesis label as printed in the compiled thesis (thesis-latex/build/main.aux)."""
    if not _REFS:
        aux = (ROOT / "thesis-latex/build/main.aux").read_text(encoding="utf-8")
        for m in re.finditer(r"\\newlabel\{([^}@]+)\}\{\{(?:\\lrnum\s*\{)?([^}]+)\}", aux):
            _REFS.setdefault(m.group(1), m.group(2).strip())
    if label not in _REFS:
        raise SystemExit(f"unknown thesis label: {label}")
    return LRE + _REFS[label] + PDF


def figdata(name: str) -> list[dict]:
    lines = (GEN / "figdata" / f"{name}.dat").read_text(encoding="utf-8").split("\n")
    head = lines[0].split()
    rows = []
    for ln in lines[1:]:
        if not ln.strip():
            continue
        parts = ln.split()
        rows.append({h: (float(p) if re.fullmatch(r"-?\d+(\.\d+)?", p) else p) for h, p in zip(head, parts)})
    return rows


# ------------------------------------------------------------------ slide frame
class Deck:
    def __init__(self, meta):
        from pptx import Presentation
        self.prs = Presentation()
        self.prs.slide_width = Inches(B.W_IN)
        self.prs.slide_height = Inches(B.H_IN)
        cp = self.prs.core_properties
        cp.title = meta["thesis_title"]
        cp.author = meta["author"]
        cp.subject = f"{meta['short_title']} — {meta['university']}"
        cp.language = B.LANG
        self.ctx = B.Ctx(self.prs, meta, 0, {})
        self.notes_words = {}
        self.n = 0

    def slide(self, section=None, dark=False):
        self.n += 1
        self.ctx.key = self.n
        self.section = section
        return B.new_slide(self.ctx, dark=dark)

    def finish(self, s, notes, label=None, dark=False, footer=True):
        if footer:
            section_footer(s, self.section, dark)
        if label:
            B.decorate(s, {"number_label": label})
        if notes:
            B.set_notes(s, notes.strip(), self.ctx)
            self.notes_words[label or self.n] = len(notes.split())


# The argument sequence of the talk; the footer of every main slide shows where the slide stands in it.
SECTIONS = ["المشكلة وأهميتها", "المراجعة والفجوة", "الأهداف والأسئلة", "الإطار النظري", "المنهجية", "النتائج",
            "المناقشة", "الإسهامات", "القيود والاستنتاجات"]


def section_footer(s, section, dark=False):
    col = "A7F3D0" if dark else MUTED
    B.pill(s, RIGHT - 0.75, 6.98, 0.75, 0.32, "SVU", PRIMARY if not dark else CARD,
           WHITE if not dark else PRIMARY_DARK, 12, name="شعار الجامعة")
    if section in SECTIONS:
        line = "  ·  ".join(f"**{x}**" if x == section else x for x in SECTIONS)
    else:
        line = section or ""
    tb = s.shapes.add_textbox(Inches(MX + 1.0), Inches(6.97), Inches(CW - 1.9), Inches(0.34))
    tb.name = "موضع الشريحة"
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    p = tf.paragraphs[0]
    B.rtl_par(p, "r")
    B.add_runs(p, line, 10.5, col, bold_color=PRIMARY if not dark else WHITE)
    tf.vertical_anchor = B.MSO_ANCHOR.MIDDLE
    B.add_slide_number(s, MX, 6.97, 1.0, 0.34, col)


def title(s, text, lead=None, tag=None):
    tag_w = 0
    if tag:
        tag_w = min(4.2, 0.5 + 0.105 * len(tag))
        B.pill(s, MX, 0.55, tag_w, 0.42, tag, ACCENT_SOFT, ACCENT_INK, 13, name="صنف الدليل")
        tag_w += 0.2
    n = len(text)
    size = 30 if n <= 44 else 27 if n <= 54 else 24 if n <= 66 else 22
    B.box(s, RIGHT + 0.12, 0.45, 0.08, 0.62, fill=PRIMARY, line=None, shape=MSO_SHAPE.RECTANGLE, name="شارة")
    B.textbox(s, MX + tag_w, 0.3, CW - tag_w, 0.9, text, size=size, bold=True, anchor="m", name="العنوان", line=1.0)
    if lead:
        B.textbox(s, MX, 1.16, CW, 0.46, lead, size=17, color=MUTED, anchor="m", name="العنوان الفرعي")
    return 1.75 if lead else 1.4


def source(s, text):
    B.textbox(s, MX, 6.56, CW, 0.36, "المصدر: " + text, size=11, color=MUTED, anchor="m", name="المصدر")


def text(s, x, y, w, h, paras, size=16, color=PRIMARY_DARK, bold=False, anchor="t", align="r", line=1.12, after=3):
    return B.textbox(s, x, y, w, h, paras, size=size, color=color, bold=bold, anchor=anchor, align=align,
                     line=line, after=after)


def card(s, x, y, w, h, head=None, body=None, fill=CARD, line=BORDER, head_color=PRIMARY, size=15,
         head_size=None, anchor="t"):
    B.box(s, x, y, w, h, fill=fill, line=line, radius=0.06, name="بطاقة")
    paras = ([f"**{head}**"] if head else []) + (body if isinstance(body, list) else [body] if body else [])
    tb = B.textbox(s, x + 0.12, y + 0.08, w - 0.24, h - 0.16, paras, size=size, anchor=anchor, line=1.1, after=3)
    if head and head_size:
        r = tb.text_frame.paragraphs[0].runs
        for run in r:
            run.font.size = Pt(head_size)
    if head:
        for run in tb.text_frame.paragraphs[0].runs:
            run.font.color.rgb = RGBColor.from_string(head_color)
    return tb


def strip(s, y, h, paras, kind="teal", size=16):
    fill, col = (PRIMARY_SOFT, PRIMARY_DARK) if kind == "teal" else (ACCENT_SOFT, ACCENT_INK)
    B.box(s, MX, y, CW, h, fill=fill, line=None, radius=0.12, name="شريط")
    B.textbox(s, MX + 0.25, y + 0.04, CW - 0.5, h - 0.08, paras, size=size, color=col, anchor="m",
              line=1.1, after=2, bold=(kind != "teal"))


def stat(s, x, y, w, h, value, label, color=PRIMARY, vsize=30, lsize=13):
    B.box(s, x, y, w, h, fill=CARD, line=BORDER, radius=0.08, name="رقم")
    B.textbox(s, x + 0.08, y + 0.06, w - 0.16, h * 0.46, LRM + value + LRM, size=vsize, bold=True,
              color=color, align="ctr", anchor="m", line=1.0)
    B.textbox(s, x + 0.12, y + h * 0.5, w - 0.24, h * 0.48, label, size=lsize, color=MUTED, align="ctr",
              anchor="t", line=1.05)


# ------------------------------------------------------------------ tables
def table(s, x, y, w, columns, rows, weights=None, size=14, row_h=0.42, head_h=None, hl=(), bold_last=False,
          fills=None, aligns=None):
    """RTL table: first column at the right. Rows: list of lists of str."""
    n_rows = len(rows) + 1
    gs = s.shapes.add_table(n_rows, len(columns), Inches(x), Inches(y), Inches(w),
                            Inches(row_h * len(rows) + (head_h or row_h)))
    gs.name = "جدول"
    tbl = gs.table
    tbl._tbl.tblPr.set("bandRow", "0")
    tbl._tbl.tblPr.set("firstRow", "0")
    cols = list(reversed(columns))
    rws = [list(reversed(r)) for r in rows]
    wts = list(reversed(weights or [1] * len(columns)))
    al = list(reversed(aligns)) if aligns else None
    tot = sum(wts)
    for i, wg in enumerate(wts):
        tbl.columns[i].width = Emu(int(Inches(w) * wg / tot))
    tbl.rows[0].height = Inches(head_h or row_h)
    for r in range(1, n_rows):
        tbl.rows[r].height = Inches(row_h)
    for j, h in enumerate(cols):
        B.style_cell(tbl.cell(0, j), h, size, WHITE, True, PRIMARY, align="ctr")
    for i, row in enumerate(rws, start=1):
        fill = CARD if i % 2 else LIGHT
        if fills and fills.get(i - 1):
            fill = fills[i - 1]
        hot = (i - 1) in hl
        for j, val in enumerate(row):
            a = al[j] if al else "r"
            B.style_cell(tbl.cell(i, j), val, size, ACCENT_INK if hot else PRIMARY_DARK,
                         bold=hot or (bold_last and j == 0), fill=ACCENT_SOFT if hot else fill, align=a)
    return gs


# ------------------------------------------------------------------ drawn charts (exact positions, editable shapes)
def _line(s, x1, y1, x2, y2, color=GRAY, width=1.0, dash=False, name="خط"):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = RGBColor.from_string(color)
    c.line.width = Pt(width)
    if dash:
        c.line.dash_style = MSO_LINE.DASH
    c.name = name
    return c


def _dot(s, cx, cy, d, fill, line=None, shape=MSO_SHAPE.OVAL, name="نقطة"):
    o = B.box(s, cx - d / 2, cy - d / 2, d, d, fill=fill, line=line, shape=shape, name=name, line_w=0.75)
    return o


def _tick_label(s, x, y, txt, size=11, w=0.9, color=MUTED, align="ctr"):
    B.textbox(s, x - w / 2, y, w, 0.3, LRM + txt + LRM, size=size, color=color, align=align, anchor="t", line=1.0)


def fmt_tick(t, d=2, signed=True):
    s = (f"{t:+.{d}f}" if signed else f"{t:.{d}f}") if t != 0 else "0"
    return s.replace("-", MINUS)


def axis_x(s, px, pw, y, xmin, xmax, ticks, d=2, size=11, grid_top=None, signed=True):
    X = lambda val: px + (val - xmin) / (xmax - xmin) * pw  # noqa: E731
    _line(s, px, y, px + pw, y, BORDER, 1.0, name="محور")
    for t in ticks:
        _line(s, X(t), y, X(t), y + 0.06, GRAY, 0.75, name="علامة")
        if grid_top is not None:
            _line(s, X(t), grid_top, X(t), y, LIGHT, 0.75, name="شبكة")
        _tick_label(s, X(t), y + 0.07, fmt_tick(t, d, signed) if d else str(t), size=size)
    return X


def forest(s, rows, px, py, pw, ph, xmin, xmax, ticks, delta, label_w=3.0, verdict_w=2.4, axis_label=None):
    """rows: [{label, sub, mean, lo, hi, verdict, minus_delta?}] top to bottom.
    Labels at the right of the plot, verdict pills at its left."""
    n = len(rows)
    rh = ph / n
    X = lambda val: px + (val - xmin) / (xmax - xmin) * pw  # noqa: E731
    top, bot = py, py + ph
    # background bands
    for i in range(n):
        if i % 2 == 0:
            B.box(s, px, py + i * rh, pw, rh, fill="F1F5F9", line=None, shape=MSO_SHAPE.RECTANGLE, name="شريط صف")
    _line(s, X(0), top, X(0), bot, GRAY, 1.25, name="الصفر")
    _line(s, X(delta), top, X(delta), bot, ACCENT, 1.25, dash=True, name="العتبة")
    B.textbox(s, X(delta) - 0.3, top - 0.32, 0.6, 0.3, "δ", size=14, color=ACCENT, align="ctr", anchor="b")
    for i, r in enumerate(rows):
        cy = py + (i + 0.5) * rh
        if r.get("minus_delta"):
            _line(s, X(-delta), py + i * rh, X(-delta), py + (i + 1) * rh, ACCENT, 1.25, dash=True, name="−δ")
        _line(s, X(r["lo"]), cy, X(r["hi"]), cy, PRIMARY, 2.75, name="فاصل الثقة")
        for e in (r["lo"], r["hi"]):
            _line(s, X(e), cy - 0.1, X(e), cy + 0.1, PRIMARY, 2.0, name="طرف الفاصل")
        _dot(s, X(r["mean"]), cy, 0.2, PRIMARY_DARK, WHITE, name="المتوسط")
        B.textbox(s, px + pw + 0.15, cy - rh / 2 + 0.03, label_w, rh - 0.06,
                  [f"**{r['label']}**  {r.get('sub', '')}"] + ([r["nums"]] if r.get("nums") else []),
                  size=13, anchor="m", line=1.05, after=2)
        if r.get("verdict"):
            fill, col = r.get("vcolors", (PRIMARY_SOFT, PRIMARY_DARK))
            B.pill(s, px - verdict_w - 0.15, cy - 0.22, verdict_w, 0.44, r["verdict"], fill, col, 13)
    axis_x(s, px, pw, bot, xmin, xmax, ticks, d=2)
    if axis_label:
        B.textbox(s, px, bot + 0.36, pw, 0.32, axis_label, size=12, color=MUTED, align="ctr", anchor="t")
    return X


def hbars(s, items, px, py, pw, ph, xmin, xmax, ticks, label_w=2.6, d=2, refs=(), value_fmt=None, size=12,
          bar_frac=0.62, axis_label=None, signed=True):
    """Horizontal bars from 0 (or xmin) with labels at the right. items: [{label, value, color?}]."""
    n = len(items)
    rh = ph / n
    X = lambda val: px + (val - xmin) / (xmax - xmin) * pw  # noqa: E731
    base = X(max(0.0, xmin))
    for t in ticks:
        _line(s, X(t), py, X(t), py + ph, LIGHT, 0.75, name="شبكة")
    for i, it in enumerate(items):
        y = py + i * rh + rh * (1 - bar_frac) / 2
        x0, x1 = sorted((base, X(it["value"])))
        B.box(s, x0, y, max(0.01, x1 - x0), rh * bar_frac, fill=it.get("color", PRIMARY), line=None,
              shape=MSO_SHAPE.RECTANGLE, name="عمود")
        B.textbox(s, px + pw + 0.1, py + i * rh, label_w, rh, it["label"], size=size, anchor="m", line=1.0)
        lab = value_fmt(it["value"]) if value_fmt else f"{it['value']:.3f}"
        lx = x1 + 0.05 if it["value"] >= 0 else x0 - 0.75
        B.textbox(s, lx, py + i * rh, 0.75, rh, LRM + lab.replace("-", MINUS) + LRM, size=size - 1,
                  color=PRIMARY_DARK, bold=True, align="l" if it["value"] >= 0 else "r", anchor="m", line=1.0)
    _line(s, base, py, base, py + ph, GRAY, 1.0, name="الأساس")
    for rv, col, lab in refs:
        _line(s, X(rv), py - 0.05, X(rv), py + ph, col, 1.25, dash=True, name="مرجع")
        if lab:
            B.textbox(s, X(rv) - 0.5, py - 0.36, 1.0, 0.3, lab, size=12, color=col, align="ctr", anchor="b")
    axis_x(s, px, pw, py + ph, xmin, xmax, ticks, d=d, signed=signed)
    if axis_label:
        B.textbox(s, px, py + ph + 0.36, pw, 0.3, axis_label, size=12, color=MUTED, align="ctr", anchor="t")
    return X


def dotrows(s, rows, series, px, py, pw, ph, xmin, xmax, ticks, label_w=3.0, d=2, size=12, axis_label=None):
    """Dot plot: rows [{label, values:{series_key: val}}], series [(key, color, name, hollow)]."""
    n = len(rows)
    rh = ph / n
    X = lambda val: px + (val - xmin) / (xmax - xmin) * pw  # noqa: E731
    for t in ticks:
        _line(s, X(t), py, X(t), py + ph, LIGHT, 0.75, name="شبكة")
    for i, r in enumerate(rows):
        cy = py + (i + 0.5) * rh
        vals = [r["values"][k] for k, *_ in series if k in r["values"]]
        if len(vals) > 1:
            _line(s, X(min(vals)), cy, X(max(vals)), cy, BORDER, 1.5, name="رابط")
        for k, col, _nm, hollow in series:
            if k in r["values"]:
                _dot(s, X(r["values"][k]), cy, 0.17, WHITE if hollow else col, col)
        B.textbox(s, px + pw + 0.1, py + i * rh, label_w, rh, r["label"], size=size, anchor="m", line=1.0,
                  bold=r.get("bold", False), color=r.get("color", PRIMARY_DARK))
    axis_x(s, px, pw, py + ph, xmin, xmax, ticks, d=d, signed=False)
    if axis_label:
        B.textbox(s, px, py + ph + 0.36, pw, 0.3, axis_label, size=12, color=MUTED, align="ctr", anchor="t")
    return X


def legend(s, x, y, entries, size=12):
    """entries: [(color, text, hollow)] laid right to left from x (right edge)."""
    cx = x
    for col, txt, hollow in entries:
        w = 0.55 + 0.11 * len(txt)
        _dot(s, cx - 0.12, y + 0.15, 0.16, WHITE if hollow else col, col)
        B.textbox(s, cx - w, y, w - 0.25, 0.3, txt, size=size, color=MUTED, anchor="m", line=1.0)
        cx -= w + 0.25


def line_chart(s, x, y, w, h, categories, series, ymin=None, ymax=None, number_format="0.00"):
    """Native (data-editable) line chart. series: [(name, values, color, dashed)]."""
    cd = CategoryChartData()
    cd.categories = categories
    for name, vals, *_ in series:
        cd.add_series(name, vals)
    gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    gf.name = "مخطط خطي"
    ch = gf.chart
    ch.font.size = Pt(12)
    ch.font.name = B.FONT
    ch.font.color.rgb = RGBColor.from_string(PRIMARY_DARK)
    ch.has_title = False
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.BOTTOM
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(12)
    for ser, (_n, _v, color, dashed) in zip(ch.plots[0].series, series):
        ser.format.line.color.rgb = RGBColor.from_string(color)
        ser.format.line.width = Pt(2.5)
        ser.smooth = False
        if dashed:
            ser.format.line.dash_style = MSO_LINE.DASH
        ser.marker.style = XL_MARKER_STYLE.CIRCLE
        ser.marker.size = 7
        ser.marker.format.fill.solid()
        ser.marker.format.fill.fore_color.rgb = RGBColor.from_string(WHITE if dashed else color)
        ser.marker.format.line.color.rgb = RGBColor.from_string(color)
    va = ch.value_axis
    if ymin is not None:
        va.minimum_scale = ymin
    if ymax is not None:
        va.maximum_scale = ymax
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor.from_string(LIGHT)
    va.tick_labels.number_format = number_format
    va.tick_labels.number_format_is_linked = False
    va.format.line.fill.background()
    ch.category_axis.format.line.color.rgb = RGBColor.from_string(BORDER)
    return gf


def chips(s, items, y, h, x=MX, w=CW, gap=0.22, size=14, arrows=True, fills=None):
    """Process flow right-to-left: items [(head, body)]."""
    n = len(items)
    aw = 0.28 if arrows else 0
    cw = (w - (n - 1) * (gap + aw)) / n
    for i, (head, body) in enumerate(items):
        xr = x + w - (i + 1) * cw - i * (gap + aw)
        fill = (fills or {}).get(i, CARD)
        B.box(s, xr, y, cw, h, fill=fill, line=BORDER, radius=0.08, name="خطوة")
        B.textbox(s, xr + 0.08, y + 0.06, cw - 0.16, h - 0.12, [f"**{head}**"] + ([body] if body else []),
                  size=size, anchor="t", line=1.05, after=2, align="ctr")
        if arrows and i < n - 1:
            ax = xr - gap / 2 - aw
            a = s.shapes.add_shape(MSO_SHAPE.LEFT_ARROW, Inches(ax), Inches(y + h / 2 - 0.13), Inches(aw),
                                   Inches(0.26))
            a.fill.solid()
            a.fill.fore_color.rgb = RGBColor.from_string(PRIMARY)
            a.line.fill.background()
            a.name = "سهم"
