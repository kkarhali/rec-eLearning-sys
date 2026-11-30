"""Confirmatory (2014) values and tables. results/conf2014/ is locked and read-only:
this module only reads it. Phase-1 files are covered by LOCK; phase-2 files by commit 86c0885."""
import hashlib
import json
import os
import re
from collections import Counter

import pandas as pd

from _common import (CONF, DEV, MODEL_AR, MODEL_KEY, RISK_AR, VARIANT_AR, ATTR_AR, GROUP_AR, HYP_KEY, HYP_TEX, VALS,
                     agg, check, fci, figdata, fint, fnum, fpct, m, over_pres, pres, put, put_est, put_num, tabular)

VERDICT_AR = {"confirmed": "مؤكَّدة", "inconclusive": "غير حاسمة", "refuted": "مدحوضة عملياً",
              "refuted_reverse": "مدحوضة عكسياً"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def run_meta():
    src = "results/conf2014/run_meta.json, LOCK"
    meta = json.load(open(os.path.join(CONF, "run_meta.json")))
    lock = json.load(open(os.path.join(CONF, "LOCK")))
    # integrity of the locked files as they sit in this checkout
    bad = [f for f, h in lock["files"].items() if sha256(os.path.join(CONF, f)) != h]
    assert not bad, f"locked files differ from LOCK: {bad}"
    assert sha256(os.path.join(CONF, "verdicts.csv")) == lock["verdicts_csv_sha256"]
    put("run.locked.files", str(len(lock["files"])), src)
    put("run.lock.sha", sha256(os.path.join(CONF, "LOCK"))[:8], src)
    put("run.commit", meta["commit"][:7], src)
    put("run.phase1.min", fnum(meta["phase1_seconds"] / 60, 1), src)
    put("run.phase2.min", fnum(meta["phase2_seconds"] / 60, 1), src)
    put("run.total.min", fnum(meta["wall_seconds"] / 60, 1), src)
    put("run.date", meta["date"].split(" ")[0], src)
    put("run.lock.time", lock.get("time", "").replace("T", " "), src)
    assert meta["status"] == "completed" and meta["raw_md5_match_frozen"]
    dev = open(os.path.join(CONF, "deviations.md"), encoding="utf-8").read()
    assert "لا شيء" in dev
    return lock


def folds():
    src = "results/conf2014/folds.csv"
    f = pd.read_csv(os.path.join(CONF, "folds.csv"))
    put("conf.n.folds", str(len(f)), src)
    put("conf.n.evalA", fint(f.n_eval_A.sum()), src)
    put("conf.n.evalB", fint(f.n_eval_B.sum()), src)
    put("conf.cat.min", str(int(f.catalogue.min())), src)
    put("conf.cat.max", str(int(f.catalogue.max())), src)
    put("conf.density.min", fpct(f.density.min()), src)
    put("conf.density.max", fpct(f.density.max()), src)
    put("conf.unreach.max", fpct(f.unreachable_share.max()), src)
    rows = []
    for p, d in f.groupby("presentation"):
        rows.append([pres(p), m(f"{int(d.catalogue.min())}\\text{{--}}{int(d.catalogue.max())}"),
                     m(fpct(d.density.mean())), m(fint(d.n_eval_A.sum())), m(fint(d.n_eval_B.sum())),
                     m(fpct(d.unreachable_share.max()))])
    rows.append(["المجموع أو المدى", m(f"{int(f.catalogue.min())}\\text{{--}}{int(f.catalogue.max())}"),
                 m(f"{fpct(f.density.min())}\\text{{--}}{fpct(f.density.max())}"), m(fint(f.n_eval_A.sum())),
                 m(fint(f.n_eval_B.sum())), m(fpct(f.unreachable_share.max()))])
    tabular("conf-folds", "lC{1.9cm}C{1.7cm}C{2.4cm}C{2.2cm}C{2.9cm}",
            [["العرض", "حجم الكتالوج", r"متوسط الكثافة \%", "المقيَّمون: الموارد الجديدة", "المقيَّمون: أي وصول",
              r"أعلى حصة أهداف خارج الكتالوج \%"]], rows, src, midrules=(len(rows) - 1,))
    hyb = json.load(open(os.path.join(CONF, "hybrid_2014.json")))
    cnt = Counter(round(w["B5_SKNN"], 2) for w in hyb["weights_by_fold"].values())
    assert sum(cnt.values()) == len(f)
    for w, c in cnt.items():
        put(f"conf.hybw.sknn{int(round(100 * w))}", str(c), "results/conf2014/hybrid_2014.json")


def verdicts():
    src = "results/conf2014/verdicts.csv (locked)"
    v = pd.read_csv(os.path.join(CONF, "verdicts.csv"))
    pp = pd.read_csv(os.path.join(CONF, "per_presentation.csv"))
    alt = pd.read_csv(os.path.join(CONF, "intervals_appendix.csv")).set_index("hypothesis")
    rows = []
    for r in v.itertuples():
        k = "conf." + HYP_KEY[r.hypothesis]
        check(f"per_presentation mean {r.hypothesis}", pp[r.hypothesis].mean(), r.mean_delta, 2e-6)
        put_est(k, src, r.mean_delta, r.ci_lo, r.ci_hi, r.p, r.n_delta_pos, r.n)
        put_num(k + ".pholm", r.p_holm, src, 4)
        put_num(k + ".pmargin", r.p_margin, src, 4)
        put_num(k + ".sd", pp[r.hypothesis].std(), "results/conf2014/per_presentation.csv (locked)", 4)
        put_num(k + ".pct.lo", alt.loc[r.hypothesis, "percentile_lo"], "results/conf2014/intervals_appendix.csv", 4, True)
        put_num(k + ".pct.hi", alt.loc[r.hypothesis, "percentile_hi"], "results/conf2014/intervals_appendix.csv", 4, True)
        put_num(k + ".t.lo", alt.loc[r.hypothesis, "t_lo"], "results/conf2014/intervals_appendix.csv", 4, True)
        put_num(k + ".t.hi", alt.loc[r.hypothesis, "t_hi"], "results/conf2014/intervals_appendix.csv", 4, True)
        assert str(r.degenerate) == "False"
        verdict = VERDICT_AR[r.verdict]
        if r.hypothesis == "H3":
            assert r.verdict == "refuted"
            verdict = "مدحوضة للتفوق"
        if str(r.confirmed_with_margin) == "True":
            verdict += " (بهامش)"
        rows.append([HYP_TEX[r.hypothesis], m(fnum(r.mean_delta, 4, True)), fci(r.ci_lo, r.ci_hi), m(fnum(r.p, 4)),
                     m(fnum(r.p_holm, 4)), m(f"{r.n_delta_pos}/{r.n}"), verdict])
    tabular("conf-verdicts", "lccccc>{\\raggedleft\\arraybackslash}p{3.1cm}",
            [["الفرضية", r"$\dbar$", r"فاصل \bst{} \pct{95}", "$p$", r"$p_{\mathrm{Holm}}$", r"$\Delta_p>0$", "الحكم"]],
            rows, src)
    h1 = v.set_index("hypothesis").loc["H1"]
    assert h1.D48_text.strip().endswith("MDE80 = 0.0375")
    put("conf.H1.hi.excess", fnum(h1.ci_hi - h1.delta, 4), src)
    put("conf.H1.hi.rel", fpct(h1.ci_hi / 0.569816, 1), src + "; results/conf2014/summary.md")

    # per presentation
    src = "results/conf2014/per_presentation.csv (locked)"
    hyps = ["H1", "H2-a", "H3", "H4-a"]
    rows = [[pres(r["presentation"])] + [m(fnum(r[h], 4, True)) for h in hyps] for _, r in pp.iterrows()]
    rows.append([r"$\Delta_p>0$"] + [m(f"{int((pp[h] > 0).sum())}/{len(pp)}") for h in hyps])
    rows.append(["المتوسط"] + [m(fnum(pp[h].mean(), 4, True)) for h in hyps])
    tabular("conf-perpres", "lcccc",
            [["العرض", r"\Hone", r"\Htwoa", r"\Hthree", r"\Hfoura{} (\en{AUC})"]], rows, src,
            midrules=(len(pp),))
    for h in hyps:
        put(f"conf.{HYP_KEY[h]}.pp.min", fnum(pp[h].min(), 4, True), src)
        put(f"conf.{HYP_KEY[h]}.pp.max", fnum(pp[h].max(), 4, True), src)
    dat = "idx pres H1 H2a H3 H4a\n"
    for i, r in pp.iterrows():
        dat += f"{i + 1} {r['presentation'].replace('_', '-')} " + " ".join(f"{r[h]:.6f}" for h in hyps) + "\n"
    figdata("conf-perpres", dat, src)
    dat = "y hyp mean lo hi\n"
    for i, r in enumerate(v.itertuples()):
        dat += f"{len(v) - i} {HYP_KEY[r.hypothesis]} {r.mean_delta:.6f} {r.ci_lo:.6f} {r.ci_hi:.6f}\n"
    figdata("conf-forest", dat, "results/conf2014/verdicts.csv (locked)")

    po = pd.read_csv(os.path.join(CONF, "per_origin.csv"))
    for r in po.itertuples():
        put_num(f"conf.{HYP_KEY[r.hypothesis]}.cut{r.cut}", r.mean_delta, "results/conf2014/per_origin.csv (locked)", 4, True)
    return v, pp


def decomposition(dev_dec):
    src = "results/conf2014/h1_decomposition.csv (locked); results/dev2013/h1_decomposition.csv"
    dec = pd.read_csv(os.path.join(CONF, "h1_decomposition.csv"))
    lab = {"a": "الهجين المجمَّد $-$ هجين غير شخصي (الشعبية الآنية وقرب التقييم)",
           "b": "شعبية العنقود منفردة $-$ الشعبية الآنية",
           "c": "الهجين المجمَّد $-$ شعبية العنقود منفردة",
           "d": "الهجين بالأرضية الاسمية $-$ الشعبية الآنية"}
    rows = []
    dv = {r.component[1]: r for r in dev_dec.itertuples()}
    for r in dec.itertuples():
        k = r.component[1]
        put_est(f"conf.dec.{k}", "results/conf2014/h1_decomposition.csv (locked)", r.mean, r.ci_lo, r.ci_hi, r.p,
                r.n_pos, r.n)
        d = dv[k]
        rows.append([lab[k], m(fnum(d.mean, 4, True)), fci(d.ci_lo, d.ci_hi), m(f"{d.n_pos}/{d.n}"),
                     m(fnum(r.mean, 4, True)), fci(r.ci_lo, r.ci_hi), m(f"{r.n_pos}/{r.n}")])
    tabular("conf-decomp", "R{4.3cm}cccccc",
            [["", r"\multicolumn{3}{c}{التطوير 2013}", r"\multicolumn{3}{c}{التأكيد 2014}"],
             ["المقارنة", r"$\dbar$", r"فاصل \pct{95}", r"$\Delta_p>0$", r"$\dbar$", r"فاصل \pct{95}", r"$\Delta_p>0$"]],
            rows, src)
    ac = pd.read_csv(os.path.join(CONF, "ablation_components.csv"))
    for r, k in zip(ac.itertuples(), ["noC7", "noSKNN"]):
        s2 = "results/conf2014/ablation_components.csv (phase 2)"
        put_num(f"conf.abl.{k}.ndcg", getattr(r, "_2"), s2, 4)
        put_est(f"conf.abl.{k}", s2, r.delta_full_minus_without, r.ci_lo, r.ci_hi, r.p)
    h4b = pd.read_csv(os.path.join(CONF, "h4b.csv"))
    for r, k in zip(h4b.itertuples(), ["cold", "top"]):
        put_est(f"conf.h4b.{k}", "results/conf2014/h4b.csv (locked)", r.mean, r.ci_lo, r.ci_hi, r.p, None, r.n)


def signal_ablation(dev_ab):
    src = "results/conf2014/ablation_signals.csv (phase 2); results/dev2013/ablation_signals.csv"
    a = pd.read_csv(os.path.join(CONF, "ablation_signals.csv"))
    a = a[(a.slice == "all") & (a.task == "A")]
    s = agg(a, "NDCG@10", ("model", "variant"))
    rows, dat = [], "level idx wrmf13 wrmf14 iknn13 iknn14\n"
    lines = {}
    for model in ["B7_WRMF", "B4_ItemKNN"]:
        l0 = s[(s.model == model) & (s.variant == "L0")].set_index("presentation")["NDCG@10"]
        for var in VARIANT_AR:
            x = s[(s.model == model) & (s.variant == var)].set_index("presentation")["NDCG@10"]
            k = f"conf.sig.{MODEL_KEY[model]}.{var}"
            put_num(k, x.mean(), src, 4)
            put_num(k + ".3", x.mean(), src, 3)
            x13 = dev_ab[(model, var)]
            l013 = dev_ab[(model, "L0")]
            lines.setdefault(var, {})[model] = (x13.mean(), x.mean())
            if var == "L0":
                rows.append([MODEL_AR[model], VARIANT_AR[var], m(fnum(x13.mean(), 4)), "---", m(fnum(x.mean(), 4)),
                             "---", "---"])
            else:
                d = x - l0
                put_num(k + ".d.delta", d.mean(), src, 4, True)
                put(k + ".d.npos", str(int((d > 0).sum())), src)
                put(k + ".d.rel", fpct(d.mean() / l0.mean(), 0), src)
                rows.append(["", VARIANT_AR[var], m(fnum(x13.mean(), 4)), m(fnum((x13 - l013).mean(), 4, True)),
                             m(fnum(x.mean(), 4)), m(fnum(d.mean(), 4, True)), m(f"{int((d > 0).sum())}/{len(d)}")])
    v = pd.read_csv(os.path.join(CONF, "verdicts.csv")).set_index("hypothesis")
    check("H2-a = WRMF Wstar - L0", float(VALS["conf.sig.WRMF.Wstar.d.delta"][0]), v.loc["H2-a", "mean_delta"], 6e-5)
    tabular("conf-ablation", "llccccc",
            [["", "", r"\multicolumn{2}{c}{التطوير 2013}", r"\multicolumn{3}{c}{التأكيد 2014}"],
             ["النموذج", "مستوى الإشارة", r"\ndcg", r"$\Delta$ عن $L_0$", r"\ndcg", r"$\Delta$ عن $L_0$",
              r"$\Delta_p>0$"]], rows, src, midrules=(5,))
    for i, var in enumerate(VARIANT_AR):
        w, k = lines[var]["B7_WRMF"], lines[var]["B4_ItemKNN"]
        dat += f"{var} {i} {w[0]:.6f} {w[1]:.6f} {k[0]:.6f} {k[1]:.6f}\n"
    figdata("ablation", dat, src)


def risk():
    src = "results/conf2014/h4a_auc.csv (locked)"
    auc = pd.read_csv(os.path.join(CONF, "h4a_auc.csv"))
    a = auc[auc.cut == 56]
    cols = ["ROC_AUC", "PR_AUC", "Brier", "balanced_accuracy", "F1", "FNR", "FPR"]
    rows = []
    for mk in RISK_AR:
        d = a[a.model == mk].groupby("presentation")[cols].mean().mean()
        row = [RISK_AR[mk]]
        for c in cols:
            if pd.isna(d[c]):
                row.append("---")
            else:
                dd = 4 if c in ("ROC_AUC", "PR_AUC", "Brier") else 3
                row.append(m(fnum(d[c], dd)))
                put(f"conf.risk.{mk.replace('_', '')}.{c.replace('_', '').lower()}", fnum(d[c], dd), src)
        rows.append(row)
    put("conf.risk.n", fint(a[a.model == "M1"].n.sum()), src)
    put("conf.risk.rate", fpct((a[a.model == "M1"].risk_rate * a[a.model == "M1"].n).sum() / a[a.model == "M1"].n.sum()), src)
    tabular("conf-risk", "lccccccc",
            [["النموذج", r"\en{ROC-AUC}", r"\en{PR-AUC}", r"\en{Brier}", "الدقة المتوازنة", r"\en{F1}", r"\en{FNR}",
              r"\en{FPR}"]], rows, src)
    sc = pd.read_csv(os.path.join(CONF, "secondary.csv"))
    lab = {"M2 − M1 (AUC, day 56)": ("m2m1", r"$M_2-M_1$، اليوم 56"),
           "M2 − M0 (AUC, day 56)": ("m2m0", r"$M_2-M_0$، اليوم 56"),
           "CART_M2 − M0 (AUC, day 56)": ("cartm0", r"\en{CART}$(M_2)-M_0$، اليوم 56"),
           "M1 − M0 (AUC, day 28)": ("m1m0d28", r"$M_1-M_0$، اليوم 28"),
           "M1 − M0 (AUC, day 112)": ("m1m0d112", r"$M_1-M_0$، اليوم 112")}
    rows = []
    s2 = "results/conf2014/secondary.csv (locked)"
    for r in sc.itertuples():
        key = r.comparison.replace("H4-a secondary ", "")
        if key in lab:
            k, ar = lab[key]
            put_est(f"conf.sec.{k}", s2, r.mean, r.ci_lo, r.ci_hi, r.p)
            rows.append([ar, m(fnum(r.mean, 4, True)), fci(r.ci_lo, r.ci_hi), m(fnum(r.p, 4))])
        if "CCC unseen-course slice" in r.comparison:
            model = r.comparison.split("slice, ")[1].replace(" mean AUC", "")
            put(f"conf.ccc.{model.replace('_', '')}", fnum(r.mean, 4), s2)
    assert sc[sc.comparison == "H2-b"].status.iloc[0].startswith("not applicable")
    tabular("conf-risk-secondary", "lccc",
            [["المقارنة", r"$\dbar$ في \en{AUC}", r"فاصل \pct{95}", "$p$ غير مصحَّحة"]], rows, s2)
    roc = pd.read_csv(os.path.join(CONF, "figures", "fig5_roc.csv"))
    return roc


def models():
    src = "results/conf2014/baselines.csv, gru.csv, hybrid.csv (locked); summary.md"
    base = pd.read_csv(os.path.join(CONF, "baselines.csv"))
    gru = pd.read_csv(os.path.join(CONF, "gru.csv"))
    hy = pd.read_csv(os.path.join(CONF, "hybrid.csv"))
    summ = open(os.path.join(CONF, "summary.md"), encoding="utf-8").read()
    srow = {}
    for line in summ.split("## H4-أ")[0].splitlines():
        mm = re.match(r"\|\s*([AB])\s*\|\s*(\S+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+|nan)\s*\|", line)
        if mm:
            srow[(mm.group(1), mm.group(2))] = (float(mm.group(3)), float(mm.group(4)), float(mm.group(5)))
    comp = [("HR@10", "hr"), ("MRR@10", "mrr"), ("Coverage@10", "cov"), ("PopBias@10", "pop")]
    out = {}
    for task in ["A", "B"]:
        for model in MODEL_AR:
            if (task, model) not in srow:
                continue
            if model.startswith("HYB"):
                sl = hy[(hy.task == task) & (hy.model == model)].copy()
                sl["seed"] = 0
            else:
                s0 = gru if model == "GRU_lite" else base
                sl = s0[(s0.task == task) & (s0.model == model) & (s0.slice == "all")]
            st = over_pres(sl, "NDCG@10")
            mean, sd = st["mean"].iloc[0], st["std"].iloc[0]
            check(f"conf {task} {model} NDCG@10 vs summary.md", round(mean, 4), srow[(task, model)][0], 1e-4)
            k = f"conf.{task}.{MODEL_KEY[model]}"
            put_num(k + ".ndcg", mean, src, 4)
            put_num(k + ".ndcg.sd", sd, src, 4)
            put_num(k + ".ndcg.3", mean, src, 3)
            vals = {}
            for c, ck in comp:
                if c in sl.columns and sl[c].notna().any():
                    vals[ck] = over_pres(sl, c)["mean"].iloc[0]
                    put_num(f"{k}.{ck}", vals[ck], src, 3)
            out[(task, model)] = (mean, sd, vals)
    return out


def models_table(conf, dev_lev, post_comp):
    """All models on task A: development vs confirmation. Hybrid companion metrics are post-hoc."""
    src = ("results/conf2014/baselines.csv, gru.csv, hybrid.csv (locked); results/dev2013/*; "
           "results/posthoc/a4_3_companion_metrics.csv for the hybrid's companion metrics")
    devh = {"HYB*": "dev.A.HYB.ndcg", "HYB_accept_only": "dev.A.HYBacc.ndcg", "HYB_nominal_floor": "dev.A.HYBnom.ndcg"}
    order = sorted([mk for (t, mk) in conf if t == "A"], key=lambda mk: -conf[("A", mk)][0])
    rows, dat = [], "idx model dev conf\n"
    for i, mk in enumerate(order):
        mean, sd, vals = conf[("A", mk)]
        if mk in devh:
            dv = float(VALS[devh[mk]][0])
        else:
            dv = dev_lev[("A", mk)][0]
        if mk == "HYB*":
            vals = dict(vals, **post_comp)
        cell = lambda k: m(fnum(vals[k], 3)) if k in vals else "---"
        rows.append([MODEL_AR[mk], m(fnum(dv, 4)), m(f"{fnum(mean, 4)} \\pm {fnum(sd, 4)}"), cell("hr"), cell("mrr"),
                     cell("cov"), cell("pop")])
        dat += f"{i} {MODEL_KEY[mk]} {dv:.6f} {mean:.6f}\n"
    tabular("conf-models", "lcccccc",
            [["النموذج", r"\ndcg{} (2013)", r"\ndcg{} (2014)", r"\hrk", r"\en{MRR@10}", "التغطية", "انحياز الشعبية"]],
            rows, src)
    figdata("models", dat, src)
    order = sorted([mk for (t, mk) in conf if t == "B"], key=lambda mk: -conf[("B", mk)][0])
    rows = []
    for mk in order:
        mean, sd, vals = conf[("B", mk)]
        cell = lambda k: m(fnum(vals[k], 3)) if k in vals else "---"
        rows.append([MODEL_AR[mk], m(f"{fnum(mean, 4)} \\pm {fnum(sd, 4)}"), cell("hr"), cell("mrr"), cell("cov")])
    tabular("conf-models-B", "lcccc",
            [["النموذج", r"\ndcg{} (2014)", r"\hrk", r"\en{MRR@10}", "التغطية"]], rows,
            "results/conf2014/baselines.csv, gru.csv, hybrid.csv (locked)")


def hyp_deltas(df):
    """Per-presentation differences of the three recommendation hypotheses from a sensitivity file."""
    df = df[((df.slice == "all") | df.slice.isna()) & (df.task == "A")].copy()
    df["seed"] = df["seed"].fillna(0)

    def per(model, source=None, variant=None):
        d = df[df.model == model]
        if source is not None:
            d = d[d.source == source]
        if variant is not None:
            d = d[d.variant == variant]
        return agg(d, "NDCG@10").set_index("presentation")["NDCG@10"]
    out = {"H1": per("HYB*", "hybrid") - per("B3_RecentPop", "baselines"),
           "H2-a": per("B7_WRMF", "h2a_pair", "Wstar") - per("B7_WRMF", "h2a_pair", "L0"),
           "H3": per("GRU_lite", "gru") - per("B5_SKNN", "baselines")}
    return out, {"RP": per("B3_RecentPop", "baselines").mean(), "HYB": per("HYB*", "hybrid").mean()}


def sensitivity(pp):
    src = "results/conf2014/sensitivity_E4.csv, sensitivity_none.csv (phase 2)"
    main = {h: pp.set_index("presentation")[h] for h in ["H1", "H2-a", "H3"]}
    cell = lambda s: m(f"{fnum(s.mean(), 4, True)}\\;({int((s > 0).sum())}/{len(s)})")
    rows = [["الاستبعاد المسجَّل (خمسة أنواع)", m(VALS["conf.A.RP.ndcg"][0]), m(VALS["conf.A.HYB.ndcg"][0])] +
            [cell(main[h]) for h in main]]
    for fname, label, k in [("sensitivity_E4.csv", r"إعادة النوع \code{page} إلى الكتالوج", "e4"),
                            ("sensitivity_none.csv", "دون أي استبعاد", "none")]:
        d, lvl = hyp_deltas(pd.read_csv(os.path.join(CONF, fname)))
        rows.append([label, m(fnum(lvl["RP"], 4)), m(fnum(lvl["HYB"], 4))] + [cell(d[h]) for h in ["H1", "H2-a", "H3"]])
        put_num(f"conf.sens.{k}.RP", lvl["RP"], src, 4)
        put_num(f"conf.sens.{k}.HYB", lvl["HYB"], src, 4)
        for h in d:
            put_num(f"conf.sens.{k}.{HYP_KEY[h]}", d[h].mean(), src, 4, True)
            put(f"conf.sens.{k}.{HYP_KEY[h]}.npos", str(int((d[h] > 0).sum())), src)
    tabular("conf-exclusion", "R{4.4cm}ccccc",
            [["تعريف الاستبعاد", "الشعبية الآنية", "الهجين المجمَّد", r"فرق \Hone", r"فرق \Htwoa", r"فرق \Hthree"]],
            rows, src)
    so = pd.read_csv(os.path.join(CONF, "sensitivity_other.csv"))
    s2 = "results/conf2014/sensitivity_other.csv (phase 2)"
    for r in so.itertuples():
        if r.analysis.startswith("course-level"):
            k = f"conf.{HYP_KEY[r.hypothesis]}.course"
            put_est(k, s2, r.mean, r.ci_lo, r.ci_hi, r.p)
            put_num(k + ".pct.hi", r.pct_hi, s2, 4, True)
            put_num(k + ".pct.lo", r.pct_lo, s2, 4, True)
        elif r.analysis.startswith("nominal floor"):
            put_est("conf.sens.nominal", s2, r.mean, r.ci_lo, r.ci_hi, r.p)
        elif r.analysis == "H4-a full training":
            put_est("conf.sens.fulltrain", s2, r.mean, r.ci_lo, r.ci_hi, r.p)
        elif r.analysis == "H4-a deployable training":
            put_est("conf.sens.deploy", s2, r.mean, r.ci_lo, r.ci_hi, r.p)
    # sampled-negatives protocol
    ps = pd.read_csv(os.path.join(CONF, "protocol_sampled.csv"))
    ps["seed"] = 0
    samp = over_pres(ps, "HR@10_sampled20")["mean"]
    s3 = "results/conf2014/protocol_sampled.csv (phase 2)"
    rows = []
    rank = samp.sort_values(ascending=False)
    for model in rank.index:
        k = MODEL_KEY[model]
        put_num(f"conf.samp.{k}", samp[model], s3, 3)
        full = VALS[f"conf.A.{k}.hr"][0] if f"conf.A.{k}.hr" in VALS else None
        rows.append((model, samp[model], full))
    put("conf.samp.min", fnum(samp.min(), 3), s3)
    put("conf.samp.max", fnum(samp.max(), 3), s3)
    return rows


def fairness():
    src = "results/conf2014/fairness.csv (phase 2)"
    f = pd.read_csv(os.path.join(CONF, "fairness.csv"))
    rec = f[(f.part == "recommendation") & (f.metric == "NDCG@10")]
    rows_r, rows_c, prev = [], [], None
    mids = []
    order = ["gender", "disability", "age_band", "imd_band"]
    g_rp = rec[rec.model == "B3_RecentPop"].set_index(["attribute", "group"])
    g_hy = rec[rec.model == "HYB*"].set_index(["attribute", "group"])
    clf = f[(f.part != "recommendation") & (f.model == "M1")].set_index(["attribute", "group"])
    for attr in order:
        groups = [g for (a, g) in g_rp.index if a == attr]
        if attr == "imd_band":
            groups = [g for g in groups if g in ("0-10%", "90-100%")]
        for g in groups:
            first = prev != attr
            if prev is not None and first:
                mids.append(len(rows_r))
            prev = attr
            a, b = g_rp.loc[(attr, g)], g_hy.loc[(attr, g)]
            c = clf.loc[(attr, g)]
            gl = GROUP_AR.get(g, {"0-10%": "الأشد حرماناً (العُشر الأدنى)", "90-100%": "الأقل حرماناً (العُشر الأعلى)"}.get(g, g))
            name = ATTR_AR[attr] if first else ""
            rows_r.append([name, gl, m(fint(a.n)), m(fnum(a.value, 3)) + " " + fci_plain(a.ci_lo, a.ci_hi),
                           m(fnum(b.value, 3)) + " " + fci_plain(b.ci_lo, b.ci_hi)])
            rows_c.append([name, gl, m(fint(c.n)), m(fnum(c.FNR, 3)) + " " + fci_plain(c.FNR_ci_lo, c.FNR_ci_hi),
                           m(fnum(c.FPR, 3)) + " " + fci_plain(c.FPR_ci_lo, c.FPR_ci_hi)])
            gk = {"F": "f", "M": "m", "N": "nodis", "Y": "dis", "0-35": "age0", "35-55": "age35", "55<=": "age55",
                  "0-10%": "imd0", "90-100%": "imd90"}[g]
            put(f"conf.fair.{gk}.n", fint(a.n), src)
            put(f"conf.fair.{gk}.rp", fnum(a.value, 3), src)
            put(f"conf.fair.{gk}.hyb", fnum(b.value, 3), src)
            put(f"conf.fair.{gk}.fnr", fnum(c.FNR, 3), src)
            put(f"conf.fair.{gk}.fpr", fnum(c.FPR, 3), src)
            put(f"conf.fair.{gk}.clf.n", fint(c.n), src)
    tabular("conf-fairness-rec", "llccc",
            [["السمة", "المجموعة", "العدد", "الشعبية الآنية", "الهجين المجمَّد"]], rows_r, src, midrules=tuple(mids))
    tabular("conf-fairness-clf", "llccc",
            [["السمة", "المجموعة", "العدد", "معدل السلب الكاذب", "معدل الإيجاب الكاذب"]], rows_c, src,
            midrules=tuple(mids))


def fci_plain(lo, hi, d=3):
    return m(f"[{fnum(lo, d)},\\,{fnum(hi, d)}]")
