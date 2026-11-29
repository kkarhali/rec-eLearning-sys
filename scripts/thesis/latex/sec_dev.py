"""Development (2013) values: exploratory analysis, baselines, signal ablation, hybrid
acceptance, learner analysis, power table, sanity pack. All descriptive (no verdict)."""
import json
import os
import re

import pandas as pd

from _common import (DEV, FRZ, RES, MODEL_AR, MODEL_KEY, RISK_AR, VARIANT_AR, ATTR_AR, GROUP_AR, HYP_KEY, HYP_TEX,
                     agg, check, fci, figdata, fint, fnum, fpct, fsci, m, md_find, md_tables, over_pres, parse_ci,
                     pres, put, put_est, put_num, tabular, ROOT)


def eda():
    src = "results/dev2013/eda_presentations.csv"
    e = pd.read_csv(os.path.join(DEV, "eda_presentations.csv"))
    put("eda.n.pres", str(len(e)), src)
    put("eda.reg", fint(e.registrations.sum()), src)
    put("eda.reg.vle", fint(e.registrations_with_vle.sum()), src)
    tot = pd.read_csv(os.path.join(DEV, "eda_totals.csv")).iloc[0]
    check("eda registrations_with_vle", e.registrations_with_vle.sum(), tot.registrations_with_vle, 0.5)
    put("eda.len.min", str(int(e.length_days.min())), src)
    put("eda.len.max", str(int(e.length_days.max())), src)
    put("eda.items.min", str(int(e.sites_nonnav_E5.min())), src)
    put("eda.items.max", str(int(e.sites_nonnav_E5.max())), src)
    put("eda.density.min", fpct(e.density_full_E5.min()), src)
    put("eda.density.max", fpct(e.density_full_E5.max()), src)
    put("eda.gini.min", fnum(e.gini_item_popularity.min(), 2), src)
    put("eda.gini.max", fnum(e.gini_item_popularity.max(), 2), src)
    put("eda.top20.min", fpct(e.top20pct_items_pair_share.min()), src)
    put("eda.top20.max", fpct(e.top20pct_items_pair_share.max()), src)
    put("eda.nav.min", fpct(e.click_share_E5.min()), src)
    put("eda.nav.max", fpct(e.click_share_E5.max()), src)
    put("eda.nav.total", fpct(tot.click_share_E5), "results/dev2013/eda_totals.csv")
    put("eda.dup.min", fpct(e.dup_group_share.min()), src)
    put("eda.dup.max", fpct(e.dup_group_share.max()), src)
    put("eda.dup.maxrows", str(int(e.dup_group_max_rows.max())), src)
    put("eda.rows.raw", fint(e.raw_rows.sum()), src)
    put("eda.rows.daily", fint(e.daily_rows.sum()), src)
    put("eda.rows.reduction", fpct(1 - e.daily_rows.sum() / e.raw_rows.sum()), src)
    put("eda.withdrawn.min", fpct(e.withdrawn_share.min()), src)
    put("eda.withdrawn.max", fpct(e.withdrawn_share.max()), src)
    put("eda.dates.missing", str(int((e.assessment_dates_missing > 0).sum())), src)
    rows = []
    for r in e.itertuples():
        rows.append([pres(r.presentation), m(fint(r.registrations)), m(fint(r.registrations_with_vle)),
                     m(fpct(r.withdrawn_share)), m(str(int(r.sites_nonnav_E5))), m(fpct(r.click_share_E5)),
                     m(fpct(r.density_full_E5)), m(fnum(r.gini_item_popularity, 2)),
                     m(fpct(r.top20pct_items_pair_share))])
    tabular("eda-presentations", "lrrrrrrrr",
            [["العرض", "التسجيلات", "لها سجلات", r"المنسحبون \%", "الموارد", r"نقر التنقل \%", r"الكثافة \%",
              "جيني", r"أعلى خُمس \%"]], rows, src)

    # test windows
    src = "results/dev2013/eda_windows.csv"
    w = pd.read_csv(os.path.join(DEV, "eda_windows.csv"))
    rows = []
    for excl, tag in [("E5", "e5"), ("none", "none")]:
        for cut in [70, 126, 182]:
            d = w[(w.exclusion == excl) & (w.cut == cut)]
            for col, k in [("repeat_share", "repeat"), ("unreachable_share", "unreach"), ("density_at_t", "dens")]:
                put(f"eda.win.{tag}.{cut}.{k}", fpct(d[col].mean()), src)
                put(f"eda.win.{tag}.{cut}.{k}.min", fpct(d[col].min()), src)
                put(f"eda.win.{tag}.{cut}.{k}.max", fpct(d[col].max()), src)
            if excl == "E5":
                rows.append([m(str(cut))] + [
                    m(f"{fpct(d[c].mean())}\\;[{fpct(d[c].min())}\\text{{--}}{fpct(d[c].max())}]")
                    for c in ("repeat_share", "unreachable_share", "density_at_t")])
    tabular("eda-windows", "cccc",
            [["نقطة القطع $t$", r"حصة الإعادات \%", r"أهداف خارج الكتالوج \%", r"الكثافة عند $t$ \%"]], rows, src)
    e5 = w[w.exclusion == "E5"].groupby("cut").repeat_share.mean()
    nn = w[w.exclusion == "none"].groupby("cut").repeat_share.mean()
    put("eda.repeat.min", fpct(e5.min(), 0), src)
    put("eda.repeat.max", fpct(e5.max(), 0), src)
    put("eda.repeat.pres.max", fpct(w[w.exclusion == "E5"].repeat_share.max(), 0), src)
    put("eda.repeat.none.min", fpct(nn.min()), src)
    put("eda.repeat.none.max", fpct(nn.max()), src)

    # preliminary target-definition check (one presentation, untuned)
    src = "results/dev2013/eda_peer_repro.csv"
    p = pd.read_csv(os.path.join(DEV, "eda_peer_repro.csv"))
    p = p[p.evaluation == "protocol"]
    defs = [("none", "B", "كل الوصول، مع الأنواع التنقلية", "all"),
            ("E5", "B", "كل الوصول، دون الأنواع التنقلية", "nonav"),
            ("E5", "A", "الموارد الجديدة، دون الأنواع التنقلية", "new")]
    rows = []
    for excl, task, label, k in defs:
        d = p[(p.exclusion == excl) & (p.task == task)].set_index("model")
        row = [label, m(str(int(d.catalogue.iloc[0]))), m(fint(d.n_eval.iloc[0]))]
        for mod, mk in [("Pop", "pop"), ("RecentPop14", "rp"), ("ItemKNN", "iknn")]:
            row.append(m(f"{fnum(d.loc[mod, 'HR@10'], 3)}\\,/\\,{fnum(d.loc[mod, 'NDCG@10'], 3)}"))
            put(f"eda.pre.{k}.{mk}.hr", fnum(d.loc[mod, "HR@10"], 3), src)
            put(f"eda.pre.{k}.{mk}.ndcg", fnum(d.loc[mod, "NDCG@10"], 3), src)
        rows.append(row)
    tabular("eda-target", "R{4.2cm}ccccc",
            [["تعريف الهدف", "الكتالوج", "المقيَّمون", "الشعبية الكلية", "الشعبية الآنية", "التصفية بالعناصر"]],
            rows, src)

    # fold properties (test phase) and low-history slice
    src = "results/dev2013/folds.csv"
    f = pd.read_csv(os.path.join(DEV, "folds.csv"))
    cat = f.groupby("presentation").catalogue.mean()
    put("eda.cat.min", str(int(round(cat.min()))), src)
    put("eda.cat.max", str(int(round(cat.max()))), src)
    put("dev.n.evalA", fint(f.n_eval_A.sum()), src)
    share = (f.groupby("presentation").n_eval_A.mean() / f.groupby("presentation").n_window_learners.mean())
    t = md_find(md_tables(os.path.join(DEV, "summary.md")), "الجدول 8: خصائص الطيّات")
    vals = [float(r[t["header"].index("eval_A_share")]) for r in t["rows"]]
    put("eda.evalshare.min", fpct(min(vals)), "results/dev2013/summary.md (table 8)")
    put("eda.evalshare.max", fpct(max(vals)), "results/dev2013/summary.md (table 8)")
    txt = open(os.path.join(DEV, "summary.md"), encoding="utf-8").read()
    mm = re.search(r"حصة الربع الأدنى ≈ ([\d.]+)%، وحصة «< 5 موارد» \(وصف\) ≈ ([\d.]+)%", txt)
    put("eda.cold.share", mm.group(1), "results/dev2013/summary.md (table 6)")
    put("eda.lt5.share", mm.group(2), "results/dev2013/summary.md (table 6)")

    # long-tail curves and activity shares (figure data written by scripts/thesis/eda_figures.py)
    src = "deliverables/06-final-thesis/figures/eda_long_tail.csv"
    lt = pd.read_csv(os.path.join(ROOT, src))
    return lt


def baselines():
    src = "results/dev2013/summary.md"
    tabs = md_tables(os.path.join(DEV, "summary.md"))
    base = pd.read_csv(os.path.join(DEV, "baselines.csv"))
    gru = pd.read_csv(os.path.join(DEV, "gru.csv"))
    both = pd.concat([base, gru], ignore_index=True)
    allA = both[(both.slice == "all")]
    metrics = [("NDCG@10", "ndcg"), ("HR@10", "hr"), ("P@10", "p10"), ("R@10", "r10"), ("MRR@10", "mrr"),
               ("Coverage@10", "cov"), ("PopBias@10", "pop")]
    lev = {}
    for task in ["A", "B"]:
        t = md_find(tabs, "الجدول 1: المهمة A" if task == "A" else "الجدول 2: المهمة B")
        for r in t["rows"]:
            model = r[0]
            sl = allA[(allA.task == task) & (allA.model == model)]
            for col, k in metrics:
                st = over_pres(sl, col)
                mean, sd = st["mean"].iloc[0], st["std"].iloc[0]
                shown = float(r[t["header"].index(col)].split("±")[0])
                check(f"dev {task} {model} {col} vs summary.md", round(mean, 3), shown, 6e-4)
                key = f"dev.{task}.{MODEL_KEY[model]}.{k}"
                put_num(key, mean, "results/dev2013/baselines.csv, gru.csv", 4 if k == "ndcg" else 3)
                if k == "ndcg":
                    put_num(key + ".sd", sd, "results/dev2013/baselines.csv, gru.csv", 4)
                    put_num(key + ".3", mean, "results/dev2013/baselines.csv, gru.csv", 3)
                    lev[(task, model)] = (mean, sd)
    # differences against recent popularity (descriptive, 9 presentations)
    t = md_find(tabs, "الجدول 5: الفرق في NDCG@10")
    diffs = {}
    for r in t["rows"]:
        mean, lo, hi, _ = parse_ci(r[1] + " " + r[2])
        p = float(r[4])
        npos = int(r[5].split("/")[0])
        diffs[r[0]] = (mean, lo, hi, p, npos)
        put_est(f"dev.A.{MODEL_KEY[r[0]]}.vsRP", src + " (table 5)", mean, lo, hi, p, npos, d=3)
    order = [mk for mk in MODEL_AR if ("A", mk) in lev]
    order.sort(key=lambda k: -lev[("A", k)][0])
    rows = []
    for mk in order:
        k = MODEL_KEY[mk]
        g = lambda s: m(fnum(float(__import__("_common").VALS[f"dev.A.{k}.{s}"][0]), 3))
        row = [MODEL_AR[mk], m(f"{fnum(lev[('A', mk)][0], 3)} \\pm {fnum(lev[('A', mk)][1], 3)}"),
               g("hr"), g("mrr"), g("cov")]
        if mk in diffs:
            d = diffs[mk]
            row += [m(fnum(d[0], 3, True)), fci(d[1], d[2], 3), m(f"{d[4]}/9")]
        else:
            row += ["---", "---", "---"]
        rows.append(row)
    tabular("dev-models", "lccccccc",
            [["النموذج", r"\ndcg", r"\hrk", r"\en{MRR@10}", "التغطية",
              r"الفرق عن الآنية", r"فاصل \pct{95}", r"$\Delta_p>0$"]], rows, src + ", baselines.csv, gru.csv")

    # low-history quartile and optimism gap
    t = md_find(tabs, "الجدول 6: شريحة البدء البارد")
    for r in t["rows"]:
        put(f"dev.A.{MODEL_KEY[r[0]]}.cold", fnum(float(r[1]), 3), src + " (table 6)")
        put(f"dev.A.{MODEL_KEY[r[0]]}.top", fnum(float(r[3]), 3), src + " (table 6)")
    t = md_find(tabs, "الجدول 6-ب: فجوة التفاؤل")
    gaps = [float(r[3]) for r in t["rows"]]
    put("dev.gap.min", fnum(min(gaps), 3, True), src + " (table 6-b)")
    put("dev.gap.max", fnum(max(gaps), 3, True), src + " (table 6-b)")
    # seed variability of the stochastic models
    t = md_find(tabs, "الجدول 1: المهمة A")
    for r in t["rows"]:
        if r[-1] != "—":
            put(f"dev.A.{MODEL_KEY[r[0]]}.seedsd", fnum(float(r[-1]), 4), src + " (table 1)")
    # chosen settings (mode over 27 folds)
    t = md_find(tabs, "الجدول 7: الإعدادات المختارة")
    for r in t["rows"]:
        if r[0] == "A" and r[1] in ("B3_RecentPop", "B5_SKNN"):
            put(f"dev.cfg.{MODEL_KEY[r[1]]}.mode", r[2].replace("_", r"\_"), src + " (table 7)")
            put(f"dev.cfg.{MODEL_KEY[r[1]]}.count", r[3].split("/")[0], src + " (table 7)")
    return lev


def ablation(conf_ab=None):
    """Signal ablation on development; returns per-presentation frame for reuse."""
    src = "results/dev2013/ablation_signals.csv"
    a = pd.read_csv(os.path.join(DEV, "ablation_signals.csv"))
    a = a[(a.slice == "all") & (a.task == "A")]
    s = agg(a, "NDCG@10", ("model", "variant"))
    tabs = md_tables(os.path.join(DEV, "summary.md"))
    out = {}
    for model, tag in [("B7_WRMF", "**B7_WRMF**"), ("B4_ItemKNN", "**B4_ItemKNN**")]:
        t = md_find(tabs, tag)
        l0 = s[(s.model == model) & (s.variant == "L0")].set_index("presentation")["NDCG@10"]
        for r in t["rows"]:
            var = r[0]
            x = s[(s.model == model) & (s.variant == var)].set_index("presentation")["NDCG@10"]
            check(f"dev ablation {model} {var}", round(x.mean(), 4), float(r[1].split("±")[0]), 6e-5)
            k = f"dev.sig.{MODEL_KEY[model]}.{var}"
            put_num(k, x.mean(), src, 4)
            put_num(k + ".3", x.mean(), src, 3)
            if var != "L0":
                mean, lo, hi, p = parse_ci(r[2])
                check(f"dev ablation diff {model} {var}", round((x - l0).mean(), 4), mean, 6e-5)
                put_est(k + ".d", "results/dev2013/summary.md (ablation)", (x - l0).mean(), lo, hi, p,
                        int(((x - l0) > 0).sum()))
            out[(model, var)] = x
    return out


def hybrid():
    src = "results/dev2013/hybrid_acceptance.md"
    tabs = md_tables(os.path.join(DEV, "hybrid_acceptance.md"))
    t = md_find(tabs, "المكوّنات منفردة")
    single = {}
    for r in t["rows"]:
        single[r[1]] = float(r[2])
        put(f"dev.comp.{MODEL_KEY[r[1]]}", fnum(float(r[2]), 4), src)
        put(f"dev.comp.{MODEL_KEY[r[1]]}.3", fnum(float(r[2]), 3), src)
    put("dev.comp.gap.C7.RP", fnum(single["C7_ClusterPop"] - single["B3_RecentPop"], 3), src)
    t = md_find(tabs, "الجولة 1")
    names = {"(1)": "B3_RecentPop", "(2)": "B7_WRMF", "(3)": "B4_ItemKNN", "(4)": "B5_SKNN", "(5)": "B9_CBF",
             "(6)": "C6_AssessProx"}
    rows = []
    for r in t["rows"]:
        mk = names[r[0][:3]]
        lift = float(r[1])
        lo = r[2].replace("−", "-")
        hi = r[3].replace("−", "-")
        deg = r[4] == "نعم"
        k = f"dev.acc.{MODEL_KEY[mk]}"
        put(k + ".lift", fnum(lift, 4, True), src)
        tex_lo = r"-\infty" if "∞" in lo else fnum(float(lo), 4, True)
        tex_hi = r"+\infty" if "∞" in hi else fnum(float(hi), 4, True)
        put(k + ".lo", tex_lo, src)
        put(k + ".hi", tex_hi, src)
        rows.append([MODEL_AR[mk], m(fnum(single[mk], 3)), m(fnum(lift, 4, True)),
                     m(f"[{tex_lo},\\;{tex_hi}]") + (" (منحلّ)" if deg else ""), "يُرفض"])
        assert r[6] == "يُرفض"
    put("dev.acc.n.degenerate", str(sum(1 for r in t["rows"] if r[4] == "نعم")), src)
    tabular("dev-acceptance", "lcccc",
            [["المرشح", "أداؤه منفرداً", "متوسط الرفع", r"فاصل \pct{95}", "القرار"]], rows, src)

    t = md_find(tabs, "الهجين على نوافذ اختبار 2013")
    lab = {"HYB* (أرضية": "HYB", "HYB (بالقبول": "HYBacc", "HYB بالأرضية الاسمية": "HYBnom"}
    for r in t["rows"]:
        for pfx, k in lab.items():
            if r[0].startswith(pfx):
                put(f"dev.A.{k}.ndcg", fnum(float(r[1]), 4), src)
                put(f"dev.A.{k}.ndcg.3", fnum(float(r[1]), 3), src)
                put(f"dev.A.{k}.val", fnum(float(r[2]), 4), src)
                put(f"dev.A.{k}.gap", fnum(float(r[3]), 4, True), src)
    meta = json.load(open(os.path.join(DEV, "hybrid_meta.json")))
    msrc = "results/dev2013/hybrid_meta.json"
    check("dev HYB ndcg", meta["hyb_ndcg"], 0.5609, 6e-5)
    put_num("dev.A.HYB.ndcg.sd", pd.read_csv(os.path.join(DEV, "hybrid.csv")).query(
        "model == 'HYB*' and task == 'A'").groupby("presentation")["NDCG@10"].mean().std(), "results/dev2013/hybrid.csv")
    h1 = meta["H1"]
    put_est("dev.H1", msrc, h1["mean"], h1["ci_lo"], h1["ci_hi"], h1["p"], h1["n_pos"], h1["n"])
    h3 = meta["H3"]
    put_est("dev.H3", msrc, h3["mean"], h3["ci_lo"], h3["ci_hi"], h3["p"], None, h3["n"])
    for tag, k in [("cold_q1", "cold"), ("top_q4", "top")]:
        d = meta["H4b"][tag]
        put_est(f"dev.h4b.{k}", msrc, d["mean"], d["ci_lo"], d["ci_hi"], d["p"], None, d["n"])
    dec = pd.read_csv(os.path.join(DEV, "h1_decomposition.csv"))
    for r in dec.itertuples():
        put_est(f"dev.dec.{r.component[1]}", "results/dev2013/h1_decomposition.csv", r.mean, r.ci_lo, r.ci_hi, r.p,
                r.n_pos, r.n)
    # task B of the frozen hybrid on development
    t = md_find(tabs, "المهمة B (D-57")
    for r in t["rows"]:
        if r[0] == "HYB*":
            put("dev.B.HYB.ndcg", fnum(float(r[1]), 4), src)
            put("dev.B.HYB.ndcg.3", fnum(float(r[1]), 3), src)
    # weights chosen on the 27 development folds
    hy = pd.read_csv(os.path.join(DEV, "hybrid.csv")).query("model == 'HYB*' and task == 'A'")
    cnt = hy.weights.value_counts()
    for w, c in cnt.items():
        w0 = json.loads(w)[0]
        put(f"dev.hybw.{int(round(100 * w0))}", str(int(c)), "results/dev2013/hybrid.csv")
    nom = pd.read_csv(os.path.join(DEV, "hybrid.csv")).query("model == 'HYB_nominal_floor' and task == 'A'")
    put("dev.hybnom.zero", str(int((nom.weights.apply(lambda w: json.loads(w)[1]) == 0).sum())),
        "results/dev2013/hybrid.csv")
    put("dev.hybnom.folds", str(len(nom)), "results/dev2013/hybrid.csv")
    return dec


def learners():
    src = "results/dev2013/learner_h4a_summary.csv"
    s = pd.read_csv(os.path.join(DEV, "learner_h4a_summary.csv"))
    lab = {"M1 − M0": "m1m0", "M2 − M1": "m2m1", "M2 − M0": "m2m0"}
    for r in s[s.overlap_excluded].itertuples():
        k = f"dev.risk.d{r.cut}.{lab[r.comparison]}"
        put_est(k, src, r.delta, r.ci_lo, r.ci_hi, r.p, r.presentations_delta_pos, d=4)
        put_num(k + ".delta.3", r.delta, src, 3, True)
    meta = json.load(open(os.path.join(DEV, "learner_meta.json")))
    msrc = "results/dev2013/learner_meta.json"
    put("dev.risk.rows", fint(meta["rows_day56"]), msrc)
    put("dev.risk.overlap.rows", fint(meta["overlap_rows_day56"]), msrc)
    put("dev.risk.overlap.ids", fint(meta["overlap_ids"]), msrc)
    for k, v in meta["youden_thresholds_day56"].items():
        put(f"frz.youden.{k}", fnum(v, 4), msrc)
    auc = pd.read_csv(os.path.join(DEV, "learner_auc.csv"))
    a = auc[(auc.cut == 56) & (auc.overlap_excluded)]
    put("dev.risk.rate", fpct((a[a.model == "M1"].risk_rate * a[a.model == "M1"].n).sum() / a[a.model == "M1"].n.sum()),
        "results/dev2013/learner_auc.csv")
    rows = []
    cols = ["ROC_AUC", "PR_AUC", "Brier", "balanced_accuracy", "F1", "FNR", "FPR"]
    for mk in RISK_AR:
        d = a[a.model == mk].groupby("presentation")[cols].mean().mean()
        row = [RISK_AR[mk]]
        for c in cols:
            if pd.isna(d[c]):
                row.append("---")
            else:
                row.append(m(fnum(d[c], 3)))
                put(f"dev.risk.{mk.replace('_', '')}.{c.replace('_', '').lower()}", fnum(d[c], 3),
                    "results/dev2013/learner_auc.csv")
        rows.append(row)
    tabular("dev-risk", "lccccccc",
            [["النموذج", r"\en{ROC-AUC}", r"\en{PR-AUC}", r"\en{Brier}", "الدقة المتوازنة", r"\en{F1}", r"\en{FNR}",
              r"\en{FPR}"]], rows, "results/dev2013/learner_auc.csv")
    cl = pd.read_csv(os.path.join(DEV, "learner_clusters.csv"))
    per = cl.groupby("presentation").agg(k=("k", "first"), stable=("stable", "first"), sil=("silhouette_k", "first"),
                                         ari=("ari_k", "first"))
    csrc = "results/dev2013/learner_clusters.csv"
    put("dev.clu.k.min", str(int(per.k.min())), csrc)
    put("dev.clu.k.max", str(int(per.k.max())), csrc)
    put("dev.clu.sil.min", fnum(per.sil.min(), 2), csrc)
    put("dev.clu.sil.max", fnum(per.sil.max(), 2), csrc)
    put("dev.clu.stable", str(int(per.stable.sum())), csrc)
    put("dev.clu.unstable", str(int((~per.stable).sum())), csrc)
    f = pd.read_csv(os.path.join(DEV, "learner_fairness.csv"))
    fsrc = "results/dev2013/learner_fairness.csv"
    for r in f.itertuples():
        g = {"F": "f", "M": "m", "55<=": "age55", "0-35": "age0", "35-55": "age35"}.get(r.group)
        if g:
            put(f"dev.fair.{g}.fnr", fnum(r.FNR, 2), fsrc)
            put(f"dev.fair.{g}.auc", fnum(r.ROC_AUC, 2), fsrc)
            put(f"dev.fair.{g}.n", fint(r.n), fsrc)


def power():
    src = "results/dev2013/mde80.json (frozen; sha256 in results/frozen/freeze03_config.json)"
    mde = json.load(open(os.path.join(DEV, "mde80.json")))
    pair = {"H1": "الهجين المجمَّد $-$ الشعبية الآنية", "H2-a": r"\en{WRMF} بالإشارة الموزونة $-$ الثنائية",
            "H3": r"\grulite{} $-$ الجيران على السلال", "H4-a": r"\en{AUC}$(M_1)-$\en{AUC}$(M_0)$"}
    rows = []
    for d in mde:
        k = "mde." + HYP_KEY[d["hypothesis"]]
        put_num(k, d["MDE80"], src, 4)
        put_num(k + ".sigma", d["sigma_dev"], src, 4)
        put_num(k + ".ratio", d["MDE80_over_delta"], src, 2)
        put_num(k + ".pw1", d["power_at_delta"], src, 2)
        put_num(k + ".pw15", d["power_at_1.5delta"], src, 2)
        put_num(k + ".pw2", d["power_at_2delta"], src, 2)
        rows.append([HYP_TEX[d["hypothesis"]], pair[d["hypothesis"]], m(fnum(d["sigma_dev"], 4)),
                     m(fnum(d["MDE80"], 4)), m(fnum(d["MDE80_over_delta"], 2)), m(fnum(d["power_at_delta"], 2)),
                     m(fnum(d["power_at_1.5delta"], 2)), m(fnum(d["power_at_2delta"], 2))])
    tabular("mde", "lR{3.9cm}cccccc",
            [["الفرضية", "الزوج", r"$\sigma$", r"\mde", r"\mde$/\delta$", r"القوة عند $\delta$", r"عند $1.5\delta$",
              r"عند $2\delta$"]], rows, src)


def sanity():
    src = "results/dev2013/gru_sanity.json"
    s = json.load(open(os.path.join(DEV, "gru_sanity.json")))
    put("gru.s1", fsci(s["S1"]["max_rel_err"], 1), src)
    put("gru.s2.excess", fnum(s["S2"]["mean_L_minus_H"], 4), src)
    put("gru.s2.hr", fnum(s["S2"]["train_HR@10"], 2), src)
    put("gru.s2.first", fnum(s["S2_first_run_colliding_prefixes"]["mean_L_minus_H"], 3), src)
    put("gru.s3.tv", fnum(s["S3"]["mean_TV"], 3), src)
    put("gru.s3.gru", fnum(s["S3"]["NDCG@10_gru"], 3), src)
    put("gru.s3.markov", fnum(s["S3"]["NDCG@10_markov"], 3), src)
    put("gru.s4.first", fnum(s["S4"]["train_loss"][0], 3), src)
    put("gru.s4.last", fnum(s["S4"]["train_loss"][-1], 3), src)
    put("gru.s5.sd", fnum(s["S5"]["sd"], 4), src)
    put("gru.s6.tests", str(s["S6"]["tests_run"]), src)
    put("gru.speed", fint(round(s["S4"]["positions_per_second"], -2)), src)
    t = md_find(md_tables(os.path.join(DEV, "summary.md")), "حساسية d_h = 128")
    for r in t["rows"]:
        p = r[0].split("_")[0]
        put(f"gru.cap.{p}.h64", fnum(float(r[1]), 3), "results/dev2013/summary.md (capacity sensitivity)")
        put(f"gru.cap.{p}.h128", fnum(float(r[2]), 3), "results/dev2013/summary.md (capacity sensitivity)")
    txt = open(os.path.join(DEV, "summary.md"), encoding="utf-8").read()
    mm = re.search(r"الوسيط (\d+) \(المدى (\d+)–(\d+)\)؛ الهدف المختار `next-new` في (\d+)/(\d+)", txt)
    put("gru.epochs.median", mm.group(1), "results/dev2013/summary.md")
    put("gru.epochs.max", mm.group(3), "results/dev2013/summary.md")
    put("gru.target.new", mm.group(4), "results/dev2013/summary.md")
    put("gru.target.folds", mm.group(5), "results/dev2013/summary.md")


def frozen():
    src = "results/frozen/freeze03_config.json"
    c = json.load(open(os.path.join(FRZ, "freeze03_config.json")))
    put("frz.delta", fnum(c["inference"]["delta_ndcg10"], 2), src)
    put("frz.B", fint(c["inference"]["bootstrap_B"]), src)
    put("frz.budget", str(c["budget_settings"]), src)
    put("frz.horizon", str(c["horizon_days"]), src)
    put("frz.n.dev", str(len(c["presentations"]["development"])), src)
    put("frz.n.conf", str(len(c["presentations"]["confirmatory"])), src)
    put("frz.commit", c["git_commit_when_written"][:7], src)
    for k in ("B4_ItemKNN", "B5_SKNN", "B7_WRMF", "B9_CBF"):
        put(f"frz.space.{MODEL_KEY[k]}", fint(c["model_spaces"][k]["full_space_size"]), src)
    rp = json.load(open(os.path.join(DEV, "repro_meta.json")))
    put("repro.minutes", fnum(rp["wall_seconds"] / 60, 1), "results/dev2013/repro_meta.json")
    put("repro.steps", str(len(rp["steps"])), "results/dev2013/repro_meta.json")
    put("repro.commit", rp["commit"][:7], "results/dev2013/repro_meta.json")
    diff = open(os.path.join(DEV, "repro_diff.md"), encoding="utf-8").read()
    n_same = len(re.findall(r"\| مطابق \|", diff))
    n_all = len(re.findall(r"^\| `", diff, flags=re.M))
    assert rp["identical"] and n_same == n_all, (n_same, n_all)
    put("repro.files", str(n_all), "results/dev2013/repro_diff.md")
    b = open(os.path.join(RES, "budget_summary.md"), encoding="utf-8").read()
    mm = re.search(r"\*\*المجموع المسجَّل\*\* \| \| \*\*([\d.]+)\*\* \(([\d.]+) ساعة\)", b)
    put("dev.cpu.hours", mm.group(2), "results/budget_summary.md")
