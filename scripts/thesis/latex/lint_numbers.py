#!/usr/bin/env python3
"""Lint for the LaTeX thesis (decision D-137): no number typed by hand in the prose.

Every decimal number, and every integer written with a thousands separator, must sit inside one of the
provenance macros:

    \\val{key} \\rawval{key} \\vci{key} \\vpct{key}   value generated from results/ by gen_values.py
    \\lit{x}                                       value quoted from a cited publication
    \\dsg{x}                                       registered design constant (threshold, grid, cut point)
    \\ex{x}                                        illustrative number of a worked example (appendix B)

Ignored: comments, generated/ (machine-written), TikZ pictures (layout coordinates only; figure data come from
generated/figdata), dimensions, file names and identifiers inside \\code, \\en, \\pres, \\cite, \\label, \\ref.

The lint also rejects internal decision codes (D-48 ...) and two wordings the registered framing forbids.

Usage:  python3 scripts/thesis/latex/lint_numbers.py        (exit status 1 if anything is found)
"""
import glob
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
THESIS = os.path.join(ROOT, "thesis-latex")
FILES = sorted(glob.glob(os.path.join(THESIS, "chapters", "*.tex")) + glob.glob(os.path.join(THESIS, "front", "*.tex"))
               + glob.glob(os.path.join(THESIS, "appendices", "*.tex")))

PROVENANCE = ("val", "rawval", "vci", "vpct", "lit", "dsg", "ex")
OPAQUE = ("code", "en", "pres", "cite", "label", "ref", "eqref", "tabref", "figref", "secref", "appref", "chref",
          "eqnref", "input", "gentable", "includegraphics", "vspace", "hspace", "setstretch", "rule", "texttt",
          "addcontentsline", "markboth", "setlength", "renewcommand", "setcounter", "pageref", "hyperref")
DIM = re.compile(r"-?\d+(?:\.\d+)?\s*(?:cm|mm|pt|em|ex|in|bp|sp)\b|-?\d*\.\d+\s*\\(?:linewidth|textwidth|columnwidth|baselineskip)")
# ASCII classes on purpose: an Arabic prefix glued to a number (و0.57، بـ0.02) must not hide it
DECIMAL = re.compile(r"(?<![A-Za-z0-9_.\\])\d+\.\d+(?![A-Za-z0-9_.])")
THOUSANDS = re.compile(r"(?<![A-Za-z0-9_.])\d{1,3}(?:\{,\}|,)\d{3}(?![0-9])")
DECISION = re.compile(r"(?<![A-Za-z])D-\d+")
FORBIDDEN = ("نتيجة سلبية", "شبه مدحوضة")


def blank(text, a, b):
    """Replace text[a:b] by spaces, keeping newlines so that line numbers survive."""
    return text[:a] + re.sub(r"[^\n]", " ", text[a:b]) + text[b:]


def strip_comments(text):
    return re.sub(r"(?<!\\)%[^\n]*", lambda m: " " * len(m.group(0)), text)


def strip_env(text, env):
    pat = re.compile(r"\\begin\{" + env + r"\}.*?\\end\{" + env + r"\}", re.S)
    for m in list(pat.finditer(text))[::-1]:
        text = blank(text, m.start(), m.end())
    return text


def strip_macro_args(text, names):
    """Blank the (possibly nested) brace argument(s) and optional argument of each named macro."""
    pat = re.compile(r"\\(" + "|".join(names) + r")(?![A-Za-z])")
    pos = 0
    while True:
        m = pat.search(text, pos)
        if not m:
            return text
        i = m.end()
        while i < len(text) and text[i] in " \t":
            i += 1
        if i < len(text) and text[i] == "[":
            j = text.find("]", i)
            if j != -1:
                text = blank(text, i, j + 1)
                i = j + 1
        n_args = 0
        while i < len(text) and text[i] == "{" and n_args < 2:
            depth, j = 0, i
            while j < len(text):
                if text[j] == "{" and text[j - 1] != "\\":
                    depth += 1
                elif text[j] == "}" and text[j - 1] != "\\":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            text = blank(text, i, j + 1)
            i = j + 1
            n_args += 1
            if m.group(1) not in ("rule", "addcontentsline", "setlength", "renewcommand", "setcounter", "hyperref"):
                break
        pos = m.end()


def strip_colspecs(text):
    """Blank the column specification of tabular-like environments."""
    pat = re.compile(r"\\begin\{(?:tabular|longtable|tabularx|array)\}")
    for m in list(pat.finditer(text))[::-1]:
        i = m.end()
        if i < len(text) and text[i] == "{":
            depth, j = 0, i
            while j < len(text):
                if text[j] == "{":
                    depth += 1
                elif text[j] == "}":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            text = blank(text, i, j + 1)
    return text


def main():
    problems = []
    for path in FILES:
        raw = open(path, encoding="utf-8").read()
        text = strip_comments(raw)
        prose = text                         # for wording checks: comments removed, everything else kept
        text = strip_env(text, "tikzpicture")
        text = strip_macro_args(text, PROVENANCE + OPAQUE)
        text = strip_colspecs(text)
        text = DIM.sub(lambda m: " " * len(m.group(0)), text)
        rel = os.path.relpath(path, ROOT)
        for rx, what in ((DECIMAL, "bare decimal"), (THOUSANDS, "bare number with thousands separator")):
            for m in rx.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                problems.append(f"{rel}:{line}: {what}: {m.group(0)}")
        for m in DECISION.finditer(prose):
            line = prose.count("\n", 0, m.start()) + 1
            problems.append(f"{rel}:{line}: internal decision code in the text: {m.group(0)}")
        for w in FORBIDDEN:
            for m in re.finditer(re.escape(w), prose):
                line = prose.count("\n", 0, m.start()) + 1
                problems.append(f"{rel}:{line}: wording excluded by the registered framing: {w}")
    if problems:
        print("\n".join(problems))
        print(f"\n{len(problems)} problem(s) in {len(FILES)} files")
        sys.exit(1)
    print(f"lint OK: {len(FILES)} files, no hand-typed decimal, no decision code, no excluded wording")


if __name__ == "__main__":
    main()
