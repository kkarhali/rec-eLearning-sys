#!/usr/bin/env python3
"""Typeset the literature comparison matrix (appendix A of the LaTeX thesis) from the Word-edition
source, mechanically, so that no figure quoted from a reference is retyped by hand.

Source : docs/working/06-thesis/appendix-A-comparison-matrix.md  (four Markdown tables keyed by the
         Word-edition reference number: 1/3 venue-domain-data-method, 2/3 signals-metrics-best
         result, 3/3 limitation-relevance-axis, and the venue credibility judgments)
Output : thesis-latex/generated/appA-matrix.tex, which defines three macros used by
         thesis-latex/appendices/appA-literature-matrix.tex:
           \\AppAMatrixA  (tab:app-matrix)    venue, domain, data, method family
           \\AppAMatrixB  (tab:app-matrix-b)  signals, metrics, best reported result, limitation, relevance
           \\AppACred     (tab:app-cred)      venue credibility judgments, grouped, with their basis

Conventions enforced here (and re-checked on the output, see `leftover`):
  * every number copied from a reference goes inside \\lit{}; ranges inside \\lrnum{};
  * every Latin token goes inside \\en{} (left-to-right, Latin font);
  * [n] of the Word edition becomes \\cite{key} through refkeys.KEY.
Rows are ordered by first author so that the order means something under the LaTeX edition's
citation numbering (which differs from the Word edition's).

Deliberate departures from the source, each marked OVERRIDE below:
  * [22]: the source says the venue could not be identified; the bibliography of this edition
    identifies it (decision D-141). The judgment «غير محقَّق» is kept, the wording is reconciled.
  * [48]: the two best figures belong to two model variants; the variants are named, as in
    table tab:lit-xuetangx of chapter 2.
  * [10]: «0.4534 / 0.2018 / 0.2618» under the metrics «Hit/MRR/NDCG@10» is written as three
    explicit pairs, so that the pairing does not depend on reading order in a right-to-left table.
  * terminology of this edition: «عيّنة سالبة» (D-140); "the analyst" is not personified.
  * the axis column (أ–هـ) of table 3/3 is not typeset: the axes organised chapter 2 of the Word
    edition and are not used in this edition (set AXIS = True to bring the column back).
  * the bibliographic-verification notes of table 4 and the closing paragraph on references outside
    the matrix describe the Word edition's reference list; three of them no longer hold for
    references.bib, so they are left out.

Usage:  python3 scripts/thesis/latex/gen_appendix_a.py [--check]
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
from refkeys import ANALYSED, KEY  # noqa: E402

SRC = os.path.join(ROOT, "docs", "working", "06-thesis", "appendix-A-comparison-matrix.md")
OUT = os.path.join(ROOT, "thesis-latex", "generated", "appA-matrix.tex")
AXIS = False

# ----------------------------------------------------------------------------- parsing


def parse(path):
    """Return {table_no: {ref_no: [cells after the # column]}} for the four source tables."""
    tables, cur = {}, None
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\*\*جدول أ-(\d):", line)
        if m:
            cur = int(m.group(1))
            tables[cur] = {}
            continue
        m = re.match(r"\|\s*(\d+)\s*\|(.*)\|\s*$", line)
        if m and cur:
            cells = [c.strip() for c in m.group(2).split("|")]
            n = int(m.group(1))
            assert n not in tables[cur], (cur, n)
            tables[cur][n] = cells
    assert sorted(tables) == [1, 2, 3, 4], sorted(tables)
    width = {1: 5, 2: 3, 3: 3, 4: 4}
    for t, rows in tables.items():
        assert sorted(rows) == sorted(ANALYSED), (t, sorted(set(ANALYSED) ^ set(rows)))
        assert all(len(c) == width[t] for c in rows.values()), t
    return tables


# ----------------------------------------------------------------------------- cell text -> LaTeX

NUM = r"\d+(?:,\d{3})*(?:\.\d+)?%?"
W = r"(?:[A-Za-z][A-Za-z0-9²]*|\d+[A-Za-z][A-Za-z0-9]*)"          # MAE, F1, GRU4Rec, 30Music
PART = rf"(?:{W}|\d+[A-Za-z]*)"                                     # also 100K, 2013J, 10
WORD = rf"{W}(?:[-_/@+]{PART})*\.?"                                 # TF-IDF, P/R@k, NDCG@10, Front.
PHRASE = rf"{WORD}(?: {WORD})*(?: \({WORD}(?: {WORD})*\))?"         # IEEE Access, ISI (IIETA)
TOKEN = re.compile(
    rf"(?P<cite>\[\d+\])"
    rf"|(?P<assign>{WORD} ?[=<>] ?{NUM})"
    rf"|(?P<slash>{NUM}(?: / {NUM})+)"
    rf"|(?P<range>{NUM}–{NUM})"
    rf"|(?P<prod>{NUM} × {NUM})"
    rf"|(?P<phrase>{PHRASE})"
    rf"|(?P<num>{NUM})"
)


def num(s):
    """A bare number as it must appear inside math: 82,536 -> 82{,}536 ; 95.23% -> 95.23\\%."""
    return s.replace(",", "{,}").replace("%", r"\%")


def latin(s):
    """Latin text inside \\en{}: escape, and let long metric lists break after a slash."""
    s = s.replace("_", r"\_").replace("&", r"\&").replace("²", r"\textsuperscript{2}")
    return s.replace("/", r"/\allowbreak ")


def _token(m):
    kind, s = m.lastgroup, m.group(0)
    if kind == "cite":
        return r"\cite{%s}" % KEY[int(s[1:-1])]
    if kind == "assign":
        a = re.fullmatch(rf"({WORD}) ?([=<>]) ?({NUM})", s)
        name, op, val = a.groups()
        if name == "p":                                   # a p-value: math italics
            return r"$p %s \lit{%s}$" % (op, num(val))
        return r"\mbox{\en{%s %s \lit{%s}}}" % (latin(name), op, num(val))     # never broken at the sign
    if kind == "slash":                                   # one left-to-right group keeps the order
        return r"\lit{%s}" % r"\,/\,".join(num(x) for x in s.split(" / "))
    if kind == "range":
        a, b = s.split("–")
        return r"\lrnum{\lit{%s}–\lit{%s}}" % (num(a), num(b))
    if kind == "prod":
        a, b = s.split(" × ")
        return r"\lit{%s \times %s}" % (num(a), num(b))
    if kind == "phrase":
        return "$t$" if s == "t" else r"\en{%s}" % latin(s)
    return r"\lit{%s}" % num(s)


def tex(cell):
    out = TOKEN.sub(_token, cell).replace("×", r"$\times$")
    bad = leftover(out)
    assert not bad, f"unwrapped Latin or digits {bad!r} in: {cell!r} -> {out!r}"
    return out


def _skip_group(s, i):
    """s[i] is '{': return the index just after its matching '}'."""
    depth = 0
    while True:
        depth += {"{": 1, "}": -1}.get(s[i], 0)
        i += 1
        if depth == 0:
            return i


def leftover(s):
    """Latin letters or digits that are outside \\en{}, \\lit{}, \\lrnum{}, \\cite{} and $...$."""
    s = s.replace(r"\mbox{", "{")                       # a box is not a wrapper: look inside it
    rest, i = [], 0
    while i < len(s):
        m = re.match(r"\\(?:en|lit|lrnum|cite|tabref|code)\{", s[i:])
        if m:
            i = _skip_group(s, i + m.end() - 1)
        elif s[i] == "$":
            i = s.index("$", i + 1) + 1
        else:
            rest.append(s[i])
            i += 1
    return "".join(re.findall(r"[A-Za-z0-9]+", "".join(rest)))


# ----------------------------------------------------------------------------- overrides
# (table, reference number, column index after #) -> replacement source text, converted by tex()
# unless it starts with "TEX:" (then it is taken as LaTeX and only checked).
OVERRIDE = {
    # [22] venue identified by the bibliographic verification of this edition (D-141)
    (1, 22, 1): "TEX:سلسلة \\en{LNEE}، المجلد \\lrnum{997} (ورقة مؤتمر؛ حُدّد وعاؤها لاحقاً)",
    (4, 22, 2): "TEX:لا \\en{DOI} ولا بيانات تحكيم في النص؛ وحُدّد وعاؤه في تحقق ببليوغرافي لاحق "
                "(سلسلة \\en{LNEE}، المجلد \\lrnum{997}) دون أن يُعاد تقدير الحكم",
    # [48] the two figures are those of two variants (tab:lit-xuetangx)
    (2, 48, 2): "TEX:\\mbox{\\en{HR@10 = \\lit{0.7968}}} (\\en{HRL+NAIS})؛ "
                "\\mbox{\\en{NDCG@10 = \\lit{0.5273}}} (\\en{HRL+NASR})",
    # [10] the three figures are paired with their metrics instead of relying on the order of two cells
    (2, 10, 2): "Hit@10 = 0.4534، MRR@10 = 0.2018، NDCG@10 = 0.2618",
    # terminology of this edition (D-140)
    (2, 48, 1): "HR/NDCG عند 5 و10 (الهدف بين 99 عيّنة سالبة)",
    (3, 48, 0): "ترتيب بين عيّنات سالبة؛ ملفات قصيرة",
    # the extraction was not done by a person called "the analyst" (see sec:lit-method)
    (4, 33, 2): "الوعاء موثوق؛ ووُسم المحتوى في بطاقة الاستخلاص «مقبول بحذر» لتباينات داخلية "
                "وفقرات لا تخص المجال",
    (4, 34, 2): "الوعاء موثوق؛ ووُسم المحتوى في بطاقة الاستخلاص «مقبول بحذر» لتصميم تجريبي يثير الشك",
    # "not found in any source" means the sources that were searched
    (4, 20, 2): "معرّف DOI المطبوع في الورقة غير مكتمل؛ ولم يُعثر على الوعاء في المصادر المبحوثة",
}


def cell(tables, t, n, col):
    s = OVERRIDE.get((t, n, col), tables[t][n][col])
    if s.startswith("TEX:"):
        s = s[4:]
        assert not leftover(s), s
        return s
    return tex(s)


# ----------------------------------------------------------------------------- tables

def label(tables, n, bibyear):
    """«Name year [cite]». The year is the bibliography's (they differ only for [22])."""
    name, year = [x.strip() for x in tables[1][n][0].split("،")]
    if year != bibyear[n]:
        assert n == 22, (n, year, bibyear[n])              # OVERRIDE: 2022 in the source, 2023 in the .bib
        year = bibyear[n]
    return name, int(year), r"\en{%s %s \cite{%s}}" % (name, year, KEY[n])


def bib_years():
    bib = open(os.path.join(ROOT, "thesis-latex", "references.bib"), encoding="utf-8").read()
    years = {}
    for n in ANALYSED:
        m = re.search(r"@\w+\{" + re.escape(KEY[n]) + r",.*?\n\}", bib, flags=re.S)
        assert m, KEY[n]
        years[n] = re.search(r"year\s*=\s*\{(\d{4})\}", m.group(0)).group(1)
    return years


def col(width, latin=False):
    """A paragraph column. Lines of a right-to-left paragraph are mirrored, so \raggedright is what
    sets Arabic text flush right; the Latin label column is set flush left."""
    return r">{\footnotesize\%s\arraybackslash}p{%scm}" % ("raggedleft" if latin else "raggedright", width)


def longtable(widths, caption, short, lab, header, body, source):
    spec = "@{}" + "".join(col(w, latin=(i == 0)) for i, w in enumerate(widths)) + "@{}"
    head = " & ".join(header) + r" \\"
    return "\n".join([
        r"{\frenchspacing\setlength{\LTpost}{0pt}",
        r"\begin{longtable}{%s}" % spec,
        r"\caption[%s]{%s}\label{%s}\\" % (short, caption, lab),
        r"\toprule", head, r"\midrule", r"\endfirsthead",
        r"\caption[]{\emph{(تابع)}}\\",
        r"\toprule", head, r"\midrule", r"\endhead",
        r"\bottomrule", r"\endfoot",
        *body,
        r"\end{longtable}",
        r"\source{%s}}" % source,
    ])


JUDGMENTS = ["موثوق", "مقبول بحذر", "مشكوك", "غير محقَّق"]
EXPECTED = {"موثوق": 18, "مقبول بحذر": 15, "مشكوك": 1, "غير محقَّق": 4}     # tab:lit-corpus, chapter 2
CARDS = r"بطاقات الاستخلاص (\mbox{\code{docs/working/research-lit-\{A,B,C\}.md}})"


def build():
    tables = parse(SRC)
    years = bib_years()
    labels = {n: label(tables, n, years) for n in ANALYSED}
    order = sorted(ANALYSED, key=lambda n: (labels[n][0].lower(), labels[n][1]))

    # --- matrix, part 1
    wa = ["1.9", "2.25", "2.45", "3.8", "3.4"]
    ha = ["العمل", "الوعاء", "المجال", "البيانات", "عائلة الطريقة"]
    rows_a = []
    for n in order:
        c = [labels[n][2]] + [cell(tables, 1, n, k) for k in (1, 2, 3, 4)]
        if AXIS:
            c.append(cell(tables, 3, n, 2))
        rows_a.append(" & ".join(c) + r" \\")
    if AXIS:
        wa, ha = ["1.9", "2.1", "2.2", "3.5", "3.1", "0.7"], ha + ["المحور"]
    part_a = longtable(
        wa,
        "مصفوفة المقارنة (1): وعاء كل عمل من الأعمال الثمانية والثلاثين ومجاله وبياناته وعائلة طريقته",
        "مصفوفة المقارنة (1): الوعاء والمجال والبيانات والطريقة", "tab:app-matrix", ha, rows_a,
        CARDS + "؛ الأحجام كما أوردها المؤلفون.")

    # --- matrix, part 2
    wb = ["1.85", "2.3", "2.4", "3.15", "2.35", "1.45"]
    hb = ["العمل", "إشارات السلوك", "المقاييس", "أفضل نتيجة أوردها المؤلفون", "أهم قيد", "الصلة"]
    rows_b = []
    for n in order:
        c = [labels[n][2]] + [cell(tables, 2, n, k) for k in (0, 1, 2)] + [cell(tables, 3, n, k) for k in (0, 1)]
        rows_b.append(" & ".join(c) + r" \\")
    part_b = longtable(
        wb,
        "مصفوفة المقارنة (2): إشارات السلوك والمقاييس وأفضل نتيجة كما أوردها المؤلفون، وأهم قيد، "
        "وتقدير الصلة بموضوع الرسالة",
        "مصفوفة المقارنة (2): الإشارات والمقاييس والنتيجة والقيد والصلة", "tab:app-matrix-b", hb, rows_b,
        CARDS + r"؛ الأرقام كما أوردها المؤلفون، كلٌّ ببروتوكوله، ولا تُقارن عبر الصفوف (\secref{sec:lit-eval}).")

    # --- credibility, grouped by judgment
    groups = {j: [] for j in JUDGMENTS}
    for n in order:
        j = tables[4][n][1].replace(" (وعاءً)", "")
        groups[j].append(n)
    counts = {j: len(v) for j, v in groups.items()}
    assert counts == EXPECTED, counts
    wc = ["3.5", "10.7"]
    rows_c = []
    for j in JUDGMENTS:
        if rows_c:
            rows_c.append(r"\addlinespace[3pt]")
        rows_c.append(r"\multicolumn{2}{@{}%s@{}}{\textbf{%s} (%d)} \\*" % (col("14.2"), j, counts[j]))
        rows_c.append(r"\addlinespace[1pt]")
        for n in groups[j]:
            rows_c.append(labels[n][2] + " & " + cell(tables, 4, n, 2) + r" \\")
    part_c = longtable(
        wc, "أحكام مصداقية أوعية النشر للأعمال الثمانية والثلاثين وأساس كل حكم",
        "أحكام مصداقية الأوعية وأساسها", "tab:app-cred", ["العمل", "أساس الحكم"], rows_c,
        r"سجل مصداقية المراجع (\mbox{\code{docs/working/research-credibility.md}}) وبطاقات الاستخلاص.")

    return "\n".join([
        "% generated by scripts/thesis/latex/gen_appendix_a.py -- do not edit.",
        "% Source: docs/working/06-thesis/appendix-A-comparison-matrix.md (converted mechanically;",
        "% the few departures from the source are listed in the generator's docstring).",
        r"\newcommand{\AppAMatrixA}{%", part_a, "}",
        r"\newcommand{\AppAMatrixB}{%", part_b, "}",
        r"\newcommand{\AppACred}{%", part_c, "}",
        "",
    ]), counts


def main():
    check = "--check" in sys.argv
    text, counts = build()
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    if old != text:
        if check:
            raise SystemExit("out of date: " + os.path.relpath(OUT, ROOT))
        with open(OUT, "w", encoding="utf-8") as f:
            f.write(text)
    print("appendix A: 38 works;", "، ".join(f"{j} {c}" for j, c in counts.items()) + ";",
          "up to date" if old == text else "written " + os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
