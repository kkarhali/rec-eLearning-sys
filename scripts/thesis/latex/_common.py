"""Shared helpers for the LaTeX thesis generators (scripts/thesis/latex/).

Every number that reaches thesis-latex/ passes through put()/table(): it is read from
a file under results/ (read-only) or from a file generated from it, and its source is
recorded next to it in generated/VALUES.md.
"""
import os
import re
from collections import OrderedDict

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
RES = os.path.join(ROOT, "results")
CONF = os.path.join(RES, "conf2014")
DEV = os.path.join(RES, "dev2013")
POST = os.path.join(RES, "posthoc")
FRZ = os.path.join(RES, "frozen")
BENCH = os.path.join(RES, "serving_bench")
THESIS = os.path.join(ROOT, "thesis-latex")
OUT = os.path.join(THESIS, "generated")
TAB = os.path.join(OUT, "tables")
FIG = os.path.join(OUT, "figdata")

VALS = OrderedDict()      # key -> (tex, source)
CHECKS = []               # cross-check log
TABLES = OrderedDict()    # name -> (tex, source)
FIGDATA = OrderedDict()   # name -> (text, source)

KEY_RE = re.compile(r"^[A-Za-z0-9.]+$")

# ---------------------------------------------------------------- display names
MODEL_AR = OrderedDict([
    ("B3_RecentPop", "الشعبية الآنية"),
    ("HYB*", "الهجين المجمَّد"),
    ("HYB_nominal_floor", "الهجين بالأرضية الاسمية"),
    ("HYB_accept_only", "الهجين بقاعدة القبول وحدها"),
    ("C7_ClusterPop", "شعبية العنقود"),
    ("B5_SKNN", "الجيران على السلال"),
    ("GRU_lite", r"\grulite"),
    ("B8_PersonalRepeat", "الإعادة الشخصية"),
    ("B6_Markov", "سلسلة ماركوف"),
    ("B4_ItemKNN", "التصفية بالعناصر"),
    ("B7_WRMF", r"\en{WRMF}"),
    ("B10_EASE", r"\en{EASE}"),
    ("B2_Pop", "الشعبية الكلية"),
    ("B9_CBF", "التصفية بالمحتوى"),
    ("C6_AssessProx", "قرب التقييم"),
    ("B1_Random", "الترتيب العشوائي"),
])
MODEL_KEY = {
    "B1_Random": "Rand", "B2_Pop": "Pop", "B3_RecentPop": "RP", "B4_ItemKNN": "IKNN",
    "B5_SKNN": "SKNN", "B6_Markov": "MK", "B7_WRMF": "WRMF", "B8_PersonalRepeat": "PR",
    "B9_CBF": "CBF", "B10_EASE": "EASE", "GRU_lite": "GRU", "HYB*": "HYB",
    "HYB_accept_only": "HYBacc", "HYB_nominal_floor": "HYBnom", "C7_ClusterPop": "C7",
    "C6_AssessProx": "C6",
}
HYP_KEY = {"H1": "H1", "H2-a": "H2a", "H3": "H3", "H4-a": "H4a"}
HYP_TEX = {"H1": r"\Hone", "H2-a": r"\Htwoa", "H3": r"\Hthree", "H4-a": r"\Hfoura"}
RISK_AR = OrderedDict([
    ("majority", "الفئة الغالبة"),
    ("M0", r"$M_0$: مجموع النقرات"),
    ("M1", r"$M_1$: ملامح السلوك"),
    ("M2", r"$M_2$: السلوك والملامح الأكاديمية"),
    ("CART_M2", r"\en{CART} على ملامح $M_2$"),
])
VARIANT_AR = OrderedDict([
    ("L0", r"$L_0$ ثنائية"),
    ("L1", r"$L_1$ عدد الأيام"),
    ("L2", r"$L_2$ الأيام مع الحداثة"),
    ("L3", r"$L_3$ مع الشدة المطبَّعة بالنوع"),
    ("Wstar", r"$W^{*}$ العائلة الموزونة"),
])
ATTR_AR = {"gender": "الجنس", "disability": "الإعاقة", "imd_band": "مؤشر الحرمان", "age_band": "الفئة العمرية"}
GROUP_AR = {"F": "أنثى", "M": "ذكر", "N": "لا", "Y": "نعم", "0-35": r"\LR{0--35}", "35-55": r"\LR{35--55}",
            "55<=": "55 فأكثر"}


# ---------------------------------------------------------------- number formatting
def fnum(x, d=4, sign=False):
    """Fixed-point number as TeX math text (ASCII minus; typeset in math mode)."""
    x = float(x)
    s = f"{abs(x):.{d}f}"
    if x != 0 and float(s) == 0:          # never print a non-zero value as 0.0000
        s = f"{abs(x):.{d + 1}f}"
    if x < 0:
        return "-" + s
    return ("+" + s) if sign else s


def fint(n):
    return f"{int(round(float(n))):,}".replace(",", "{,}")


def fpct(x, d=1):
    """Fraction -> percentage figure without the % sign."""
    return f"{100 * float(x):.{d}f}"


def m(s):
    return f"${s}$"


def fci(lo, hi, d=4):
    return m(f"[{fnum(lo, d, True)},\\;{fnum(hi, d, True)}]")


def fsci(x, d=1):
    """Scientific notation a x 10^b."""
    mant, exp = f"{float(x):.{d}e}".split("e")
    return f"{mant}\\times10^{{{int(exp)}}}"


def pres(p):
    return r"\pres{" + str(p).replace("_", r"\_") + "}"


# ---------------------------------------------------------------- registry
def put(key, tex, src):
    assert KEY_RE.match(key), f"bad key {key!r}"
    assert key not in VALS, f"duplicate key {key}"
    VALS[key] = (str(tex), src)


def put_num(key, x, src, d=4, sign=False):
    put(key, fnum(x, d, sign), src)


def put_est(prefix, src, mean, lo=None, hi=None, p=None, npos=None, n=None, d=4):
    """Register an estimate: .delta (signed), .lo/.hi (signed), .p, .npos, .n"""
    put_num(prefix + ".delta", mean, src, d, True)
    if lo is not None and not pd.isna(lo):
        put_num(prefix + ".lo", lo, src, d, True)
        put_num(prefix + ".hi", hi, src, d, True)
    if p is not None and not pd.isna(p):
        put_num(prefix + ".p", p, src, 4)
    if npos is not None and not pd.isna(npos):
        put(prefix + ".npos", str(int(npos)), src)
    if n is not None and not pd.isna(n):
        put(prefix + ".n", str(int(n)), src)


def check(label, a, b, tol=5e-5):
    ok = abs(float(a) - float(b)) <= tol
    CHECKS.append(f"{'OK ' if ok else 'BAD'} {label}: {a} vs {b}")
    if not ok:
        raise SystemExit(f"cross-check failed: {label}: {a} vs {b}")


def tabular(name, colspec, header, rows, src, midrules=(), note=None):
    """Register a booktabs tabular. header: list of cells or list of rows; rows: list of lists."""
    lines = [f"% generated by scripts/thesis/latex/gen_values.py -- do not edit. Source: {src}",
             f"\\begin{{tabular}}{{{colspec}}}", "\\toprule"]
    hdr = header if header and isinstance(header[0], (list, tuple)) else [header]
    for h in hdr:
        lines.append(" & ".join(h) + r" \\")
    lines.append("\\midrule")
    for i, r in enumerate(rows):
        if i in midrules:
            lines.append("\\midrule")
        lines.append(" & ".join(str(c) for c in r) + r" \\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    assert name not in TABLES, name
    TABLES[name] = ("\n".join(lines) + "\n", src)


def figdata(name, text, src):
    assert name not in FIGDATA, name
    FIGDATA[name] = (text, src)


# ---------------------------------------------------------------- aggregation
def agg(df, value, by=("model",)):
    """Mean over seeds within (presentation, cut), then over cuts -> one value per presentation."""
    by = list(by)
    a = df.groupby(by + ["presentation", "cut"], dropna=False)[value].mean().reset_index()
    return a.groupby(by + ["presentation"], dropna=False)[value].mean().reset_index()


def over_pres(df, value, by=("model",)):
    return agg(df, value, by).groupby(list(by), dropna=False)[value].agg(["mean", "std", "count"])


def md_tables(path):
    """Parse every pipe table of a Markdown file.

    Each table carries as context the text lines that precede it since the previous table
    or heading (the heading itself included)."""
    out, ctx, cur = [], "", None
    for line in open(path, encoding="utf-8").read().splitlines():
        s = line.strip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if cur is None:
                cur = {"ctx": ctx, "header": cells, "rows": []}
            elif set("".join(cells)) <= set("-: "):
                continue
            else:
                cur["rows"].append(cells)
        else:
            if cur is not None:
                out.append(cur)
                cur = None
                ctx = ""
            if s.startswith("#"):
                ctx = s
            elif s:
                ctx = (ctx + "\n" + s) if ctx else s
    if cur is not None:
        out.append(cur)
    return out


def md_find(tables, needle):
    hits = [t for t in tables if needle in t["ctx"]]
    assert len(hits) == 1, f"{needle!r}: {len(hits)} tables"
    return hits[0]


CI_RE = re.compile(r"([+\-−]?[\d.]+)\s*\[([+\-−]?[\d.]+),\s*([+\-−]?[\d.]+)\](?:,\s*p\s*=\s*([\d.]+))?")


def parse_ci(cell):
    """'+0.0409 [+0.0121, +0.0627], p = 0.0078' -> (mean, lo, hi, p)"""
    mm = CI_RE.search(cell.replace("−", "-"))
    assert mm, cell
    return tuple(float(g) if g is not None else None for g in mm.groups())
