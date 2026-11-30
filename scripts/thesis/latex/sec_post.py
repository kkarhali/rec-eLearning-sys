"""Post-hoc analyses (results/posthoc/), inference complements, serving benchmark and test counts.
Everything from results/posthoc/ is post-hoc: outside the Holm family, uncorrected p, no verdict."""
import json
import os
import re

import pandas as pd

from _common import (BENCH, CONF, DEV, POST, ROOT, HYP_KEY, HYP_TEX, MODEL_AR, VALS, check, fci, figdata, fint, fnum,
                     fpct, m, put, put_est, put_num, tabular)

NP = {"n": 0}       # number of uncorrected post-hoc p-values exported to the thesis
PRES = "presentation"
COURSE = "course (D-31 robustness, table 5-8-هـ)"


def rows_of(fname):
    return pd.read_csv(os.path.join(POST, fname))


def est(df, comparison, year, unit=PRES, cut=None):
    d = df[(df.comparison == comparison) & (df.year == year) & (df.unit == unit)]
    if cut is not None:
        d = d[d.cut.astype(str) == str(cut)]
    assert len(d) == 1, (comparison, year, unit, cut, len(d))
    return d.iloc[0]


def reg(prefix, r, src, with_p=True):
    put_est(prefix, src, r["mean"], r["ci_lo"], r["ci_hi"], r["p_signflip_uncorrected"] if with_p else None,
            r["n_pos"], r["n_units"])
    if with_p:
        NP["n"] += 1


def cell(r):
    return [m(fnum(r["mean"], 4, True)), fci(r["ci_lo"], r["ci_hi"]), m(fnum(r["p_signflip_uncorrected"], 4)),
            m(f"{int(r['n_pos'])}/{int(r['n_units'])}")]


def posthoc():
    # ---------------------------------------------------------- recent popularity + basket neighbours
    s1 = "results/posthoc/a4_1_recentpop_sknn.csv"
    a41 = rows_of("a4_1_recentpop_sknn.csv")
    c_rp = "HYB_B3+SKNN − B3_RecentPop (H1 inference)"
    c_nom = "HYB_B3+SKNN nominal grid − B3_RecentPop"
    c_hyb = "HYB_B3+SKNN − HYB* (frozen)"
    t_h1 = []
    for y in (2013, 2014):
        yy = str(y)[2:]
        r = est(a41, c_rp, y)
        reg(f"post.rpsknn.{yy}.vsRP", r, s1)
        reg(f"post.rpsknn.{yy}.vsRP.course", est(a41, c_rp, y, COURSE), s1)
        rn = est(a41, c_nom, y)
        reg(f"post.rpsknn.{yy}.nom", rn, s1)
        put(f"post.rpsknn.{yy}.nom.nzero", str(int(rn["n_zero"])), s1)
        put(f"post.rpsknn.{yy}.nom.nneg", str(int(rn["n_neg"])), s1)
        rh = est(a41, c_hyb, y)
        reg(f"post.rpsknn.{yy}.vsHYB", rh, s1)
        t_h1.append((y, "هجين الشعبية الآنية والجيران $-$ الشعبية الآنية", r))
        t_h1.append((y, "النسخة نفسها دون أرضية $-$ الشعبية الآنية", rn))
        t_h1.append((y, "هجين الشعبية الآنية والجيران $-$ الهجين المجمَّد", rh))

    # ---------------------------------------------------------- neighbours without the recency restriction
    s2 = "results/posthoc/a4_2_sknn_all.csv"
    a42 = rows_of("a4_2_sknn_all.csv")
    c_gru = "GRU_lite − B5_SKNN_Mall (H3 inference, M = None)"
    c_drop = "B5_SKNN_Mall − B5_SKNN (locked, M = 1000)"
    t_h3 = []
    for y in (2013, 2014):
        yy = str(y)[2:]
        r = est(a42, c_gru, y)
        reg(f"post.sknnall.{yy}.gru", r, s2)
        rd = est(a42, c_drop, y)
        reg(f"post.sknnall.{yy}.drop", rd, s2)
        put_num(f"post.sknnall.{yy}.drop.abs", abs(rd["mean"]), s2, 4)
        t_h3.append((y, r"الجيران دون قصر $-$ الجيران بالصيغة المجمَّدة", rd))
        t_h3.append((y, r"\grulite{} $-$ الجيران دون قصر", r))
    s8 = "results/posthoc/a8_h3_by_cut.csv"
    a8 = rows_of("a8_h3_by_cut.csv")
    dat = "cut locked13 mall13 locked14 mall14\n"
    for cut in (70, 126, 182):
        vals = []
        for y in (2013, 2014):
            yy = str(y)[2:]
            rl = est(a8, "GRU_lite − B5_SKNN (locked, M = 1000)", y, PRES, cut)
            rm = est(a8, "GRU_lite − B5_SKNN_Mall (M = None)", y, PRES, cut)
            reg(f"post.h3cut.{yy}.c{cut}.locked", rl, s8)
            reg(f"post.h3cut.{yy}.c{cut}.mall", rm, s8)
            vals += [rl["mean"], rm["mean"]]
        dat += f"{cut} " + " ".join(f"{v:.6f}" for v in vals) + "\n"
    figdata("h3-by-cut", dat, s8)

    # ---------------------------------------------------------- "personalisation gain" without the restriction
    s6 = "results/posthoc/a6_personalization_mall.csv"
    a6 = rows_of("a6_personalization_mall.csv")
    a12 = rows_of("a12_symmetric_info.csv")
    s12 = "results/posthoc/a12_symmetric_info.csv"
    c_gain = "HYB_Mall − (7) alone [personalisation gain, analogue of row (c)]"
    c_lock = "locked (c) HYB* − (7) alone [personalisation gain]"
    c_nomg = "HYB_Mall nominal grid − (7) alone [personalisation gain without the floor]"
    c_mrp = "HYB_Mall − B3_RecentPop [H1 pair]"
    t_pers = []
    for y in (2013, 2014):
        yy = str(y)[2:]
        rl = est(a6, c_lock, y)
        reg(f"post.pers.{yy}.locked", rl, s6, with_p=False)
        rg = est(a6, c_gain, y)
        reg(f"post.pers.{yy}.mall", rg, s6)
        reg(f"post.pers.{yy}.mall.course", est(a6, c_gain, y, COURSE), s6)
        rr = est(a6, c_mrp, y)
        reg(f"post.pers.{yy}.mall.vsRP", rr, s6)
        rn = est(a12, c_nomg, y)
        put_num(f"post.pers.{yy}.mall.nom.delta", rn["mean"], s12, 4, True)
        put(f"post.pers.{yy}.mall.nom.npos", str(int(rn["n_pos"])), s12)
        t_pers.append((y, "بالجيران المجمَّدين (قصر على أحدث السلال)", rl))
        t_pers.append((y, "بالجيران دون قصر، مع الأرضية", rg))
    w6 = rows_of("a6_personalization_mall_weights.csv")
    for r in w6.itertuples():
        if r.model.startswith("HYB_Mall nominal grid") and json.loads(r.weights)[1] == 0:
            put(f"post.pers.{str(r.year)[2:]}.mall.nom.dropped", str(int(r.n_folds)),
                "results/posthoc/a6_personalization_mall_weights.csv")
    w5 = rows_of("a5_nonpersonal_weights_counts.csv")
    for r in w5.itertuples():
        if json.loads(r.weights_B3_C6)[1] == 0:
            put(f"post.np.{str(r.year)[2:]}.rponly", str(int(r.n_folds)), "results/posthoc/a5_nonpersonal_weights_counts.csv")
            put(f"post.np.{str(r.year)[2:]}.folds", str(int(r.n_folds_total)), "results/posthoc/a5_nonpersonal_weights_counts.csv")

    # ---------------------------------------------------------- leave-one-presentation-out selection
    s10 = "results/posthoc/a10_selection_loo_stats.csv"
    a10 = rows_of("a10_selection_loo_stats.csv")
    r_loo = est(a10, "LOO-selected hybrid − B3_RecentPop (held-out presentation)", 2013)
    reg("post.loo", r_loo, s10)
    reg("post.loo.course", est(a10, "LOO-selected hybrid − B3_RecentPop (held-out presentation)", 2013, COURSE), s10)
    loo = rows_of("a10_selection_loo.csv")
    put("post.loo.same", str(int(loo.same_as_frozen.sum())), "results/posthoc/a10_selection_loo.csv")
    put("post.loo.iter", str(len(loo)), "results/posthoc/a10_selection_loo.csv")

    # ---------------------------------------------------------- GRU-lite given the recent-popularity signal
    s11 = "results/posthoc/a11_h3_equal_info.csv"
    a11 = rows_of("a11_h3_equal_info.csv")
    c1 = "GRU_eqinfo − B5_SKNN (locked) [equal-information H3 control]"
    c2 = "GRU_eqinfo − GRU_lite (locked)"
    c3 = "GRU_eqinfo − B3_RecentPop (locked)"
    c4 = "GRU_eqinfo − HYB_B3+SKNN (floor) [both see recent popularity]"
    c5 = "B3_RecentPop − B5_SKNN (locked)"
    for y in (2013, 2014):
        yy = str(y)[2:]
        r1 = est(a11, c1, y)
        reg(f"post.grurp.{yy}.vsSKNN", r1, s11)
        r2 = est(a11, c2, y)
        reg(f"post.grurp.{yy}.vsGRU", r2, s11)
        r3 = est(a11, c3, y)
        reg(f"post.grurp.{yy}.vsRP", r3, s11)
        r4 = est(a12, c4, y)
        reg(f"post.grurp.{yy}.vsRPSKNN", r4, s12)
        r5 = est(a12, c5, y)
        reg(f"post.rp.{yy}.vsSKNN", r5, s12)
        t_h3.append((y, r"\grulite{} بمدخل الشعبية الآنية $-$ الجيران المجمَّدون", r1))
        t_h3.append((y, r"\grulite{} بمدخل الشعبية الآنية $-$ \grulite", r2))
        t_h3.append((y, r"\grulite{} بمدخل الشعبية الآنية $-$ الشعبية الآنية", r3))
        t_h3.append((y, r"\grulite{} بمدخل الشعبية الآنية $-$ هجين الشعبية الآنية والجيران", r4))
        t_h3.append((y, r"الشعبية الآنية $-$ الجيران المجمَّدون", r5))

    def table(name, items, src):
        rows, mids = [], []
        for y in (2013, 2014):
            sub = [(lab, r) for (yy, lab, r) in items if yy == y]
            if rows:
                mids.append(len(rows))
            for i, (lab, r) in enumerate(sub):
                rows.append([m(str(y)) if i == 0 else "", lab] + cell(r))
        tabular(name, "cR{6.6cm}cccc",
                [["السنة", "المقارنة", r"$\dbar$", r"فاصل \pct{95}", "$p$", r"$\Delta_p>0$"]], rows, src,
                midrules=tuple(mids))
    table("post-h1", t_h1, s1)
    order3 = [r"الجيران دون قصر $-$ الجيران بالصيغة المجمَّدة", r"\grulite{} $-$ الجيران دون قصر",
              r"الشعبية الآنية $-$ الجيران المجمَّدون", r"\grulite{} بمدخل الشعبية الآنية $-$ \grulite",
              r"\grulite{} بمدخل الشعبية الآنية $-$ الجيران المجمَّدون",
              r"\grulite{} بمدخل الشعبية الآنية $-$ الشعبية الآنية",
              r"\grulite{} بمدخل الشعبية الآنية $-$ هجين الشعبية الآنية والجيران"]
    t_h3.sort(key=lambda t: (t[0], order3.index(t[1])))
    table("post-h3", t_h3, s2 + ", a11_h3_equal_info.csv, a12_symmetric_info.csv")
    table("post-pers", t_pers, s6)

    # ---------------------------------------------------------- levels under different information conditions
    lv = {}
    p41 = rows_of("a4_1_recentpop_sknn_per_presentation.csv")
    p42 = rows_of("a4_2_sknn_all_per_presentation.csv")
    p11 = rows_of("a11_h3_equal_info_per_presentation.csv")
    p6 = rows_of("a6_personalization_mall_per_presentation.csv")
    for y in (2013, 2014):
        yy = str(y)[2:]
        lv[(y, "SKNNall")] = p42[p42.year == y].B5_SKNN_Mall.mean()
        lv[(y, "GRU")] = p42[p42.year == y].GRU_lite.mean()
        lv[(y, "SKNN")] = p42[p42.year == y].B5_SKNN_locked.mean()
        lv[(y, "RP")] = p41[p41.year == y].B3_RecentPop.mean()
        lv[(y, "RPSKNN")] = p41[p41.year == y]["HYB_B3+SKNN"].mean()
        lv[(y, "HYB")] = p41[p41.year == y]["HYB*_locked"].mean()
        lv[(y, "GRURP")] = p11[p11.year == y].GRU_eqinfo.mean()
        lv[(y, "C7")] = p6[p6.year == y].C7_alone.mean()
        src = "results/posthoc/*_per_presentation.csv"
        for k in ("SKNNall", "RPSKNN", "GRURP", "C7"):
            put_num(f"post.lvl.{yy}.{k}", lv[(y, k)], src, 4)
            put_num(f"post.lvl.{yy}.{k}.3", lv[(y, k)], src, 3)
    check("posthoc RP 2014 level vs locked", lv[(2014, "RP")], float(VALS["conf.A.RP.ndcg"][0]), 6e-5)
    check("posthoc SKNN 2014 level vs locked", lv[(2014, "SKNN")], float(VALS["conf.A.SKNN.ndcg"][0]), 6e-5)
    check("posthoc GRU 2014 level vs locked", lv[(2014, "GRU")], float(VALS["conf.A.GRU.ndcg"][0]), 6e-5)
    check("posthoc HYB 2014 level vs locked", lv[(2014, "HYB")], float(VALS["conf.A.HYB.ndcg"][0]), 6e-5)
    check("posthoc C7 2014 = accept-only hybrid", lv[(2014, "C7")], float(VALS["conf.A.HYBacc.ndcg"][0]), 6e-5)
    pop13, pop14 = float(VALS["dev.A.Pop.ndcg"][0]), float(VALS["conf.A.Pop.ndcg"][0])
    ladder = [("Pop", "الشعبية الكلية", "جماعية، كل التاريخ", pop13, pop14),
              ("SKNNall", "الجيران على السلال دون قصر", "أقران مشابهون، كل التاريخ", lv[(2013, "SKNNall")], lv[(2014, "SKNNall")]),
              ("GRU", r"\grulite", "تاريخ المتعلم وحده عند التنبؤ", lv[(2013, "GRU")], lv[(2014, "GRU")]),
              ("SKNN", "الجيران على السلال (المجمَّد)", "أقران مشابهون، أحدث السلال", lv[(2013, "SKNN")], lv[(2014, "SKNN")]),
              ("C7", "شعبية العنقود", "جماعية آنية داخل العنقود", lv[(2013, "C7")], lv[(2014, "C7")]),
              ("RP", "الشعبية الآنية", "جماعية آنية", lv[(2013, "RP")], lv[(2014, "RP")]),
              ("HYB", "الهجين المجمَّد", "شعبية العنقود مع الجيران", lv[(2013, "HYB")], lv[(2014, "HYB")]),
              ("RPSKNN", "هجين الشعبية الآنية والجيران", "جماعية آنية مع الجيران", lv[(2013, "RPSKNN")], lv[(2014, "RPSKNN")]),
              ("GRURP", r"\grulite{} بمدخل الشعبية الآنية", "تاريخ المتعلم مع الجماعية الآنية", lv[(2013, "GRURP")], lv[(2014, "GRURP")])]
    rows, dat = [], "idx key dev conf\n"
    posthoc_keys = {"SKNNall", "RPSKNN", "GRURP"}
    for i, (k, name, info, a, b) in enumerate(ladder):
        rows.append([name + (r"\textsuperscript{$\dagger$}" if k in posthoc_keys else ""), info, m(fnum(a, 4)), m(fnum(b, 4))])
        dat += f"{i} {k} {a:.6f} {b:.6f}\n"
    tabular("post-ladder", "R{5.6cm}R{5.2cm}cc",
            [["النموذج", "المعلومة التي يرتّب بها", r"\ndcg{} (2013)", r"\ndcg{} (2014)"]], rows,
            "results/conf2014 (locked), results/dev2013, results/posthoc/*_per_presentation.csv")
    figdata("ladder", dat, "results/conf2014 (locked), results/dev2013, results/posthoc/*_per_presentation.csv")

    # ---------------------------------------------------------- companion metrics of the frozen hybrid (post-hoc)
    c43 = rows_of("a4_3_companion_metrics.csv")
    s43 = "results/posthoc/a4_3_companion_metrics.csv"
    h14 = c43[(c43.year == 2014) & (c43.model == "HYB*")].iloc[0]
    check("post-hoc HYB* 2014 NDCG vs locked", h14["NDCG@10"], float(VALS["conf.A.HYB.ndcg"][0]), 6e-5)
    comp = {}
    for col, k in [("HR@10", "hr"), ("MRR@10", "mrr"), ("Coverage@10", "cov"), ("PopBias@10", "pop")]:
        put_num(f"conf.A.HYB.{k}", h14[col], s43, 3)
        comp[k] = h14[col]
    return comp


def course_persistence():
    """Descriptive check added for the LaTeX edition (decision D-146): does the course-level H1 difference seen on
    the 2013 test windows recur in 2014? Computed from existing result files only -- no raw 2014 read, no model run:
    per-presentation HYB* - B3 on 2013 (results/dev2013/hybrid.csv, baselines.csv) and the locked per-presentation
    differences of 2014. No p-value is exported: six courses cannot carry a test."""
    import numpy as np
    h = pd.read_csv(os.path.join(DEV, "hybrid.csv"))
    b = pd.read_csv(os.path.join(DEV, "baselines.csv"))
    hy = h[(h.model == "HYB*") & (h.task == "A")].groupby("presentation")["NDCG@10"].mean()
    rp = (b[(b.model == "B3_RecentPop") & (b.task == "A") & (b.slice == "all")]
          .groupby(["presentation", "cut"])["NDCG@10"].mean().groupby("presentation").mean())
    d13 = hy - rp
    check("course persistence: 2013 mean reproduces dev.H1.delta", d13.mean(), float(VALS["dev.H1.delta"][0]), 6e-5)
    d14 = pd.read_csv(os.path.join(CONF, "per_presentation.csv")).set_index("presentation")["H1"]
    c13 = d13.groupby(d13.index.str[:3]).mean()
    c14 = d14.groupby(d14.index.str[:3]).mean()
    check("course persistence: 2014 course mean reproduces conf.H1.course.delta", c14.mean(),
          float(VALS["conf.H1.course.delta"][0]), 6e-5)
    both = sorted(set(c13.index) & set(c14.index))
    r = float(np.corrcoef(c13[both].values, c14[both].values)[0, 1])
    src = ("results/dev2013/hybrid.csv, baselines.csv; results/conf2014/per_presentation.csv (locked); "
           "descriptive, added for the LaTeX edition (D-146)")
    put("post.cp.n", str(len(both)), src)
    put_num("post.cp.r", r, src, 2)
    put("post.cp.same", str(int(sum((c13[c] > 0) == (c14[c] > 0) for c in both))), src)
    rows = [[f"\\pres{{{c}}}", m(fnum(c13[c], 4, True)), m(fnum(c14[c], 4, True))] for c in both]
    rows += [[f"\\pres{{{c}}}", "---", m(fnum(c14[c], 4, True))] for c in sorted(set(c14.index) - set(c13.index))]
    tabular("post-course", "lcc", ["المقرر", "متوسط الفرق في عروض 2013", "متوسط الفرق في عروض 2014"], rows, src)


def sknn_pool():
    """How often the registered tuning picked the recency-restricted neighbour pool (M = 1000) for B5_SKNN.
    Read from the config column of the baselines files (2014: locked); descriptive, not a post-hoc run."""
    for key, d_, tag in (("dev", DEV, "results/dev2013/baselines.csv"), ("conf", CONF, "results/conf2014/baselines.csv (locked)")):
        b = pd.read_csv(os.path.join(d_, "baselines.csv"))
        d = b[(b.model == "B5_SKNN") & (b.task == "A") & (b.slice == "all")].drop_duplicates(["presentation", "cut"])
        mm = d.config.str.extract(r"M=([^;]+)")[0]
        put(f"{key}.sknn.folds", str(len(d)), tag)
        put(f"{key}.sknn.m1000", str(int((mm == "1000").sum())), tag)


def access_log():
    """Counts of the entries of results/access_log.jsonl (every read of a 2014 file appends a line)."""
    src = "results/access_log.jsonl"
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "results", "access_log.jsonl"), encoding="utf-8") if l.strip()]
    full = sum(1 for r in rows if r.get("event") == "confirmatory_full_read")
    post = sum(1 for r in rows if r.get("event") == "posthoc_read")
    put("log.n", str(len(rows)), src)
    put("log.full", str(full), src)
    put("log.posthoc", str(post), src)
    put("log.ids", str(len(rows) - full - post), src)
    put("log.first", min(r["time"] for r in rows)[:10], src)
    put("log.last", max(r["time"] for r in rows)[:10], src)


def noexclusion(pp):
    """Bootstrap-t interval and sign-flip p of the H1 difference in the 'no exclusion' sensitivity (D-155).

    Computed here, for the LaTeX edition, from the phase-2 file results/conf2014/sensitivity_none.csv with the
    frozen functions of src/ml/stats.py (B = 10,000, seed 0): no raw data is read and no model is run. The same
    call must first reproduce the locked H1 interval from per_presentation.csv.
    """
    import sys
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from src.ml import stats as S
    import sec_conf
    order = sorted(pp.presentation)
    locked = S.compare(pp.set_index("presentation").loc[order, "H1"].values)
    for k, tag in (("mean", "delta"), ("ci_lo", "lo"), ("ci_hi", "hi")):
        check(f"stats.compare reproduces the locked H1 {tag}", locked[k],
              float(VALS[f"conf.H1.{tag}"][0].replace("{", "").replace("}", "")), tol=5e-5)
    d, _ = sec_conf.hyp_deltas(pd.read_csv(os.path.join(CONF, "sensitivity_none.csv")))
    x = d["H1"].loc[order]
    r = S.compare(x.values)
    src = ("results/conf2014/sensitivity_none.csv (phase 2); interval and p computed by this generator with "
           "src/ml/stats.py, post-hoc for the LaTeX edition (D-155), p uncorrected")
    put_est("post.none.H1", src, r["mean"], r["ci_lo"], r["ci_hi"], r["p"], int((x > 0).sum()), len(x))
    check("no-exclusion H1 mean equals the sensitivity table", r["mean"],
          float(VALS["conf.sens.none.H1"][0].replace("{", "").replace("}", "")), tol=5e-5)
    NP["n"] += 1


def inference():
    src = "results/posthoc/defense_stats.json"
    d = json.load(open(os.path.join(POST, "defense_stats.json")))
    rows, rows_c = [], []
    for h, k in HYP_KEY.items():
        put_num(f"post.{k}.icc", d["within_course_corr"][h], src, 2)
        b = d["bonferroni_98_75"][h]
        put_num(f"post.{k}.fwer.lo", b["lo"], src, 4, True)
        put_num(f"post.{k}.fwer.hi", b["hi"], src, 4, True)
        put_num(f"post.{k}.course.p1", d["course_level"][h]["p_one_sided"], src, 4)
        check(f"course-level p {h}", d["course_level"][h]["p_two_sided"], float(VALS[f"conf.{k}.course.p"][0]), 6e-5)
        s = d["sigma"]["per_hypothesis"][h]
        put_num(f"mde.{k}.sigma.lo", s["sigma_ci95"][0], src, 4)
        put_num(f"mde.{k}.sigma.hi", s["sigma_ci95"][1], src, 4)
        put_num(f"mde.{k}.lo", s["mde80_at_ci"][0], src, 4)
        put_num(f"mde.{k}.hi", s["mde80_at_ci"][1], src, 4)
        put_num(f"post.{k}.sigma14", d["sigma"]["sigma_conf2014"][h], src, 4)
        g = lambda key: VALS[key][0]
        rows.append([HYP_TEX[h],
                     m(f"[{g(f'conf.{k}.lo')},\\;{g(f'conf.{k}.hi')}]"),
                     m(f"[{g(f'conf.{k}.pct.lo')},\\;{g(f'conf.{k}.pct.hi')}]"),
                     m(f"[{g(f'conf.{k}.t.lo')},\\;{g(f'conf.{k}.t.hi')}]"),
                     m(f"[{g(f'post.{k}.fwer.lo')},\\;{g(f'post.{k}.fwer.hi')}]")])
        rows_c.append([HYP_TEX[h], m(g(f"conf.{k}.course.delta")),
                       m(f"[{g(f'conf.{k}.course.lo')},\\;{g(f'conf.{k}.course.hi')}]"),
                       m(g(f"conf.{k}.course.p")), m(fnum(d["within_course_corr"][h], 2))])
    src_r = ("results/conf2014/verdicts.csv (locked), intervals_appendix.csv, sensitivity_other.csv (phase 2); " + src)
    tabular("conf-robust-pres", "lcccc",
            [["الفرضية", r"\bst{} \pct{95} (المسجَّل)", r"مئيني \pct{95}", r"فاصل $t$ \pct{95}",
              r"\bst{} \pct{98.75}"]], rows, src_r)
    tabular("conf-robust-course", "lcccc",
            [["الفرضية", r"$\dbar$", r"\bst{} \pct{95}", "$p$", "ارتباط عرضَي المقرر"]], rows_c, src_r)
    put_num("post.course.pmin2", d["course_level"]["min_p_two_sided"], src, 4)
    put_num("post.course.pmin2x4", d["course_level"]["min_p_two_sided_x4"], src, 4)
    put_num("post.course.pmin1", d["course_level"]["min_p_one_sided"], src, 4)
    put_num("post.course.pmin1x4", d["course_level"]["min_p_one_sided_x4"], src, 4)
    for name, k in [("recent_pop_preliminary_FFF_2013J", "pre"), ("recent_pop_dev2013", "dev"),
                    ("recent_pop_conf2014", "conf"), ("auc_M0_conf2014", "auc")]:
        put(f"post.delta.share.{k}", f"{d['delta_share'][name]['share_pct']:.1f}", src)
    cov = d["coverage_n13"]
    rows = []
    for name, ar, k in [("normal", "طبيعي", "normal"), ("lognormal_s0.75", "لوغاريتمي طبيعي (ملتوٍ)", "lognorm"),
                        ("gamma_k2", "غاما بمعامل شكل 2 (ملتوٍ)", "gamma"),
                        ("contaminated_10pct_x4", r"طبيعي ملوَّث بعُشر من القيم المتطرفة", "contam")]:
        c = cov[name]
        rows.append([ar, m(fnum(c["bootstrap_t"], 3)), m(fnum(c["percentile"], 3)), m(fnum(c["t"], 3))])
        put_num(f"post.cov.{k}.bt", c["bootstrap_t"], src, 3)
        put_num(f"post.cov.{k}.pct", c["percentile"], src, 3)
    put("post.cov.bt.min", fnum(min(cov[n]["bootstrap_t"] for n in cov if isinstance(cov[n], dict)), 2), src)
    put("post.cov.bt.max", fnum(max(cov[n]["bootstrap_t"] for n in cov if isinstance(cov[n], dict)), 2), src)
    tabular("post-coverage", "lccc",
            [["توزيع الفروق", r"\bst{} (المسجَّل)", "المئيني", r"فاصل $t$"]], rows, src)

    # sensitivity of the verdicts to delta: the registered rule re-applied to the locked numbers
    s7 = "results/posthoc/a7_delta_sensitivity.csv"
    a7 = pd.read_csv(os.path.join(POST, "a7_delta_sensitivity.csv"))
    a7 = a7[a7.analysis == "main confirmatory pair"]
    lab = {"confirmed": "مؤكَّدة", "inconclusive": "غير حاسمة", "refuted": "مدحوضة عملياً"}
    rows = []
    for h, k in HYP_KEY.items():
        row = [HYP_TEX[h]]
        for dl in (0.015, 0.02, 0.025):
            v = a7[(a7.hypothesis == h) & (abs(a7.delta - dl) < 1e-9)].verdict.iloc[0]
            row.append("مدحوضة للتفوق" if (h == "H3" and v == "refuted") else lab[v])
            put(f"post.dsens.{k}.d{int(round(dl * 1000))}", v, s7)
        rows.append(row)
    tabular("post-delta", "lccc",
            [["الفرضية", r"$\delta=0.015$", r"$\delta=0.02$ (المسجَّلة)", r"$\delta=0.025$"]], rows, s7)
    scan = pd.read_csv(os.path.join(POST, "a7_delta_scan.csv"))
    h1 = scan[(scan.hypothesis == "H1") & (scan.verdict == "refuted")].iloc[0]
    put("post.dsens.H1.flip", fnum(h1.delta_from, 4), "results/posthoc/a7_delta_scan.csv")
    # change points of the other verdicts on the same scan (grid step 0.0005), decision D-155
    sc = "results/posthoc/a7_delta_scan.csv"

    def seg(h, v):
        d = scan[(scan.hypothesis == h) & (scan.verdict == v)]
        assert len(d) == 1, (h, v, len(d))
        return d.iloc[0]
    put("post.dsens.H4a.conf.to", fnum(seg("H4-a", "confirmed").delta_to, 4), sc)
    put("post.dsens.H4a.inc.from", fnum(seg("H4-a", "inconclusive").delta_from, 4), sc)
    put("post.dsens.H4a.inc.to", fnum(seg("H4-a", "inconclusive").delta_to, 4), sc)
    put("post.dsens.H4a.ref.from", fnum(seg("H4-a", "refuted").delta_from, 4), sc)
    put("post.dsens.H3.inc.to", fnum(seg("H3", "inconclusive").delta_to, 4), sc)
    put("post.dsens.H3.ref.from", fnum(seg("H3", "refuted").delta_from, 4), sc)
    put("post.dsens.H2a.conf.to", fnum(seg("H2-a", "confirmed").delta_to, 4), sc)
    put("post.dsens.scan.from", fnum(scan.delta_from.min(), 3), sc)
    put("post.dsens.scan.to", fnum(scan.delta_to.max(), 2), sc)
    put("post.np", str(NP["n"]), "count of post-hoc uncorrected p-values exported by this generator")


def system():
    src = "results/serving_bench/cold.json, warm.json, precomputed.json"
    b = {k: json.load(open(os.path.join(BENCH, f"{k}.json"))) for k in ("cold", "warm", "precomputed")}
    row = lambda st, ep: [r for r in b[st]["rows"] if r["endpoint"] == ep][0]
    ms = lambda x: fnum(x, 1) if x < 1000 else fint(x)
    rows = []
    for st, ar in [("cold", "دون تسخين"), ("warm", "بعد التسخين")]:
        for ep, ear in [("recommendations", "قائمة التوصيات"), ("explanations", "تفسير توصية"),
                        ("instructor/overview", "النظرة العامة للمدرّس"), ("instructor/learners", "جدول المتعلمين")]:
            r = row(st, ep)
            rows.append([ar if ep == "recommendations" else "", ear, m(ms(r["first_ms"])), m(ms(r["median_ms"])),
                         m(ms(r["max_ms"]))])
    tabular("serving", "llccc",
            [["حال الخادم", "المسار", "الطلب الأول", "وسيط العشرين التالية", "أقصاها"]], rows, src, midrules=(4,))
    put("sys.cold.rec.first", fnum(row("cold", "recommendations")["first_ms"] / 1000, 1), src)
    put("sys.warm.rec.median", fnum(row("warm", "recommendations")["median_ms"], 1), src)
    med = [r["median_ms"] for r in b["warm"]["rows"]]
    put("sys.warm.median.min", fnum(min(med), 1), src)
    put("sys.warm.median.max", fnum(max(med), 1), src)
    put("sys.warm.max", fnum(max(r["max_ms"] for r in b["warm"]["rows"]), 1), src)
    put("sys.warm.seconds", fnum(b["warm"]["meta"]["server_health_at_start"]["warm"]["seconds"], 0), src)
    for st, k in [("cold", "cold"), ("precomputed", "pre")]:
        rec = [r["first_ms"] / 1000 for r in b[st]["cold_days"] if r["endpoint"] == "recommendations"]
        ov = [r["first_ms"] / 1000 for r in b[st]["cold_days"] if r["endpoint"] == "instructor/overview"]
        put(f"sys.{k}.rec.min", fnum(min(rec), 1), src)
        put(f"sys.{k}.rec.max", fnum(max(rec), 1), src)
        put(f"sys.{k}.ov.min", fnum(min(ov), 1), src)
        put(f"sys.{k}.ov.max", fnum(max(ov), 1), src)
        put(f"sys.{k}.rec.days", str(len(rec)), src)
        put(f"sys.{k}.ov.days", str(len(ov)), src)
    put("sys.bench.day", str(b["warm"]["meta"]["day"]), src)
    put("sys.bench.n", str(b["warm"]["meta"]["n"]), src)
    put("sys.bench.cpus", str(b["warm"]["meta"]["cpu_count"]), src)
    put("sys.bench.date", b["warm"]["meta"]["date"][:10], src)

    # test counts: number of test functions in the two suites (static count of the sources)
    def count(d):
        n = 0
        for root, _, files in os.walk(os.path.join(ROOT, d)):
            for f in files:
                if f.startswith("test_") and f.endswith(".py"):
                    n += len(re.findall(r"^\s+def test_\w+", open(os.path.join(root, f), encoding="utf-8").read(), flags=re.M))
        return n
    put("sys.tests.ml", str(count("src/ml/tests")), "static count of test functions in src/ml/tests")
    put("sys.tests.backend", str(count("src/backend/tests")), "static count of test functions in src/backend/tests")
