#!/usr/bin/env python3
"""Progress update for the supervisor: a short slide deck, a very short Word summary, and the e-mail text.

Written for a reader who looks at headings first: every slide and section opens with its finding.
Every result number comes from thesis-latex/generated/ (the values gen_values.py writes from
results/), through deck_lib; nothing here holds a result number.

Usage (from the repository root, after `make -C thesis-latex`):
    python3 scripts/thesis/latex/build_supervisor_update.py
"""
from __future__ import annotations

import datetime as dt
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deck_lib as L  # noqa: E402
from deck_lib import (ACCENT, ACCENT_INK, B, CARD, CW, MUTED, MX, PRIMARY, PRIMARY_DARK, PRIMARY_SOFT,  # noqa: E402
                      RIGHT, WHITE, card, cellnum, chips, raw, stat, strip, table, text, title, v)
import build_defense_deck as DD  # noqa: E402

ROOT = L.ROOT
OUT = ROOT / "deliverables/11-supervisor-update"
TODAY = dt.date.today().isoformat()
FOOT = "مسودة للمراجعة مع المشرف · تقدّم العمل ونتائجه"
META = dict(DD.META, short_title="ماجستير علوم الوب")


def pages(pdf: Path) -> str:
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    return re.search(r"Pages:\s+(\d+)", out).group(1)


THESIS_PDF = ROOT / "deliverables/09-thesis-latex/الأطروحة-LaTeX.pdf"
N_PAGES = pages(THESIS_PDF)
N_REFS = str(len(re.findall(r"\\entry\{", (ROOT / "thesis-latex/build/main.bbl").read_text(encoding="utf-8"))))
N_DECK = f"{len(DD.SLIDES)} + {len(DD.BACKUP)}"


def ci_plain(k):
    return f"{raw(k + '.delta')} [{raw(k + '.lo')}, {raw(k + '.hi')}]"


VERDICTS = [  # (label, key, comparison, verdict)
    ("H1", "H1", "الهجين السلوكي مقابل الشعبية الآنية", "غير حاسمة"),
    ("H2-أ", "H2a", "WRMF بإشارة موزونة مقابل ثنائية", "مؤكَّدة (بهامش)"),
    ("H3", "H3", "GRU-lite مقابل الجيران على السلال (SKNN)", "مدحوضة للتفوق"),
    ("H4-أ", "H4a", "ملامح السلوك مقابل عدّ النقرات (ROC-AUC)", "مدحوضة عملياً"),
]

STAGES = [  # (stage, status, output)
    ("الخطة والدراسة المرجعية", "منجزة", "38 عملاً قُرئت نصوصها، وفجوة مشتقة بمعايير مكتوبة"),
    ("البيانات والتحليل الاستكشافي", "منجز", "OULAD؛ والتحليل أعاد صياغة السؤال"),
    ("الفرضيات والتصميم التجريبي", "منجز ومسجَّل قبل الاختبار", "4 فرضيات رئيسية، وقاعدة حكم وجدول قوة مسبقان"),
    ("التنفيذ والتطوير على 2013", "منجز", "10 خطوط أساس، وهجين، وGRU-lite، ونماذج المتعلمين؛ "
     + raw("sys.tests.ml") + " + " + raw("sys.tests.backend") + " اختبار وحدة"),
    ("التشغيل التأكيدي على 2014", "منجز مرة واحدة، " + raw("run.date"), "4 أحكام، ومخرجات مقفلة ببصمة"),
    ("النظام", "يعمل", "واجهة للمتعلم ولوحة للمدرّس بنمط إعادة التشغيل"),
    ("الأطروحة", "مكتملة (مسودة)", f"7 فصول وملاحق، {N_PAGES} صفحة، {N_REFS} مرجعاً؛ ونسخة Word"),
    ("عرض المناقشة", "مسودة", f"{N_DECK} شريحة (رئيسية + احتياطية)"),
    ("مراجعتك واعتمادك", "بانتظارك", "—"),
]

CHANGES = [  # (item, plan, done, why)
    ("السؤال", "بناء نظام توصية يحلّل السلوك", "قياس ما يضيفه السلوك فوق الجدول الدراسي",
     "الخُمس الأكثر استعمالاً من الموارد = " + raw("eda.top20.min") + "–" + raw("eda.top20.max") + "% من الأزواج"),
    ("المهمة", "توصية الموارد", "اكتشاف موارد جديدة (المهمة A)",
     "«الأكثر شعبية» تبلغ HR@10 = " + raw("eda.pre.all.pop.hr") + " حين يُعدّ كل وصول، و" + raw("eda.pre.new.pop.hr") + " على الجديد"),
    ("الأدوات", "TensorFlow وKeras وscikit-learn", "numpy وpandas، واختبار تحقق لكل تنفيذ", "لم تُتح في بيئة التنفيذ"),
    ("الشبكات التلافيفية", "مذكورة في الخطة", "استُبعدت", "سلة اليوم غير مرتبة، فلا بنية محلية تلتقطها"),
]

DECISIONS = [  # (point, proposal)
    ("إعادة صياغة السؤال والمهمة A (انحراف عن الخطة)", "اعتمادها كما في الفصل الأول"),
    ("صياغة الأحكام", "«غير حاسمة» لـH1 بنص MDE80، لا «نتيجة سلبية»؛ و«مدحوضة عملياً» لـH4-أ"),
    ("التسجيل المسبق داخلي في المستودع، بلا سجل عام", "يُعلن قيداً في الرسالة"),
    ("النسخة المعتمدة للإيداع", "Word أم LaTeX"),
    ("أعمال متبقية", "تحقق من DOI لبعض المراجع، ومقارنة التنفيذات اليدوية بـscikit-learn على حاسوب آخر"),
    ("موعد جلسة لمناقشة الرسالة", "بحسب وقتك"),
]


# ================================================================== deck
def finish(D, s):
    D.finish(s, None)


def s_title(D):
    s = D.slide(dark=True)
    B.pill(s, RIGHT - 0.95, 0.55, 0.95, 0.42, "SVU", CARD, PRIMARY_DARK, 16)
    B.textbox(s, RIGHT - 9.2, 0.55, 8.1, 0.42, "الجامعة الافتراضية السورية · ماجستير علوم الوب", size=18,
              bold=True, color=WHITE, anchor="m")
    B.pill(s, RIGHT - 4.2, 1.8, 4.2, 0.44, "مسودة للمراجعة مع المشرف", ACCENT, WHITE, 16)
    B.textbox(s, MX + 1.5, 2.45, RIGHT - MX - 1.5, 1.5, META["thesis_title"], size=34, bold=True, color=WHITE,
              line=1.1, name="العنوان")
    B.textbox(s, MX + 1.5, 4.05, RIGHT - MX - 1.5, 0.5, "تقدّم العمل ونتائجه", size=22, color=PRIMARY_SOFT)
    B.textbox(s, MX + 1.5, 5.0, RIGHT - MX - 1.5, 1.0,
              ["كنان محمد قرحالي · إشراف: د. باسل الخطيب", L.ltr(TODAY)], size=18, color=PRIMARY_SOFT, line=1.2, after=4)
    D.finish(s, None, footer=False)


def s_status(D):
    s = D.slide(FOOT)
    y = title(s, "الحالة: العمل التجريبي منجز، والأطروحة مكتملة بانتظار مراجعتك")
    rows = [[a, b, c] for a, b, c in STAGES]
    table(s, MX, y, CW, ["المرحلة", "الحالة", "المخرج"], rows, weights=[2.6, 2.6, 6.0], size=14, row_h=0.5,
          head_h=0.45, hl=(len(rows) - 1,))
    finish(D, s)


def s_changes(D):
    s = D.slide(FOOT)
    y = title(s, "تغيّر السؤال بعد التحليل الاستكشافي، فتغيّرت المهمة والخصم", tag="تطوير")
    rows = [[a, b, c, d] for a, b, c, d in CHANGES]
    table(s, MX, y, CW, ["البند", "الخطة", "المنفَّذ", "السبب"], rows, weights=[1.6, 2.8, 3.2, 4.4], size=14,
          row_h=0.72, head_h=0.45)
    strip(s, y + 3.55, 0.72, "والخصم في الفرضية الأولى صار الشعبية الآنية، لأنها وحدها بقيت عالية على الموارد الجديدة (HR@10 = "
          + v("eda.pre.new.rp.hr") + ").", size=15)
    finish(D, s)


def s_design(D):
    s = D.slide(FOOT)
    y = title(s, "التصميم: كل اختيار على 2013، واختبار واحد مسجَّل مسبقاً على 2014")
    colw = (CW - 0.3) / 2
    card(s, RIGHT - colw, y, colw, 3.1, "الفرضيات الرئيسية",
         ["H1: الهجين السلوكي مقابل الشعبية الآنية (NDCG@10)",
          "H2-أ: WRMF بإشارة سلوكية موزونة مقابل ثنائية",
          "H3: الشبكة المتكررة GRU-lite مقابل الجيران على السلال",
          "H4-أ: ملامح السلوك مقابل عدّ النقرات في التنبؤ بالتعثر"], size=15)
    card(s, MX, y, colw, 3.1, "البروتوكول وقاعدة الحكم",
         ["قطع زمني واحد لكل المتعلمين، وترتيب على الكتالوج الكامل، وميزانية ضبط واحدة (" + v("frz.budget") + " إعداداً).",
          "الوحدة العرض (n = " + v("frz.n.conf") + ")؛ bootstrap-t عنقودي؛ تصحيح هولم للأربع.",
          "مؤكَّدة إذا بلغ متوسط الفرق δ = " + v("frz.delta") + "، واستبعد الفاصل الصفر، وp بعد هولم < 0.05."],
         size=15, head_color=ACCENT)
    strip(s, y + 3.3, 0.66, "عروض 2014 محجوبة في الشيفرة حتى التشغيل التأكيدي، ومخرجاته مقفلة ببصمة تشفيرية.", size=15)
    finish(D, s)


def s_results(D):
    s = D.slide(FOOT)
    y = title(s, "النتائج: فرضية مؤكَّدة من أربع، ولا تفوق على الشعبية الآنية", tag="تأكيدي")
    rows = [[h, comp, cellnum(ci_plain("conf." + k)), cellnum(raw(f"conf.{k}.pholm")), vd] for h, k, comp, vd in VERDICTS]
    table(s, MX, y, CW, ["الفرضية", "المقارنة", "متوسط الفرق [فاصل 95%]", "p بعد هولم", "الحكم"], rows,
          weights=[1.0, 4.0, 3.5, 1.4, 2.0], size=14, row_h=0.55, head_h=0.45, hl=(1,))
    text(s, MX, y + 2.85, CW, 0.9,
         ["H1 غير حاسمة: لا يكشف التصميم بقوة 80% أثراً أصغر من MDE80 = " + v("mde.H1") + ".",
          "H4-أ: موجب ودال، لكنه دون أصغر أثر ذي قيمة عملية مسجل، فمدحوضة عملياً."], size=14, color=MUTED)
    strip(s, y + 3.85, 0.66, "NDCG@10 على 2014: الشعبية الآنية " + v("conf.A.RP.ndcg.3") + "، والهجين " + v("conf.A.HYB.ndcg.3")
          + "، و" + L.ltr("SKNN " + raw("conf.A.SKNN.ndcg.3")) + "، و" + L.ltr("GRU-lite " + raw("conf.A.GRU.ndcg.3"))
          + "، و" + L.ltr("WRMF " + raw("conf.A.WRMF.ndcg.3")) + ".", size=15)
    finish(D, s)


def s_meaning(D):
    s = D.slide(FOOT)
    y = title(s, "ما تعنيه النتائج: معرفة ما يفعله المتعلمون مجتمعين الآن أقوى ما في البيانات")
    w3 = (CW - 0.44) / 3
    items = [
        ("التخصيص فوق الجدول", "لم يتقدم الهجين على الشعبية الآنية؛ وأقصى ما قد يكون أضافه نحو " + L.pct("conf.H1.hi.rel") + " من مستواها."),
        ("ترجيح السلوك", "يحسّن WRMF في العروض الثلاثة عشر كلها، وأكثر الأثر من الحداثة؛ لكن WRMF يبقى دون نصف الشعبية الآنية."),
        ("تحليل المتعلمين", "ملامح السلوك تضيف قليلاً إلى عدّ النقرات؛ والملامح الأكاديمية والإدارية هي ما يرفع التنبؤ ("
         + v("conf.sec.m2m1.delta") + ")."),
    ]
    for i, (h, b) in enumerate(items):
        card(s, RIGHT - (i + 1) * w3 - i * 0.22, y, w3, 2.2, h, b, size=15)
    strip(s, y + 2.45, 0.7, "**الخلاصة العملية:** ابدأ بالشعبية الآنية، واطلب من أي نموذج أعقد أن يتقدم عليها على فترة لم تُستعمل في اختياره.",
          size=15)
    strip(s, y + 3.35, 0.82, "**الحدود:** مجموعة بيانات واحدة؛ وتقييم على سجلات تاريخية، فلا أثر تعليمي مقيس؛ وهجين واحد اختارته قاعدة قبول فيها خلل؛ "
          "ومقارنة H3 غير متكافئة في المعلومة.", kind="amber", size=14)
    finish(D, s)


def s_system(D):
    s = D.slide(FOOT)
    y = title(s, "النظام يعمل، ويعيد إنتاج كل رقم في الرسالة بأمر واحد", tag="تطوير")
    w4 = (CW - 0.66) / 4
    tiles = [(raw("sys.tests.ml") + " / " + raw("sys.tests.backend"), "اختبار وحدة: خط التجارب / الخدمة"),
             ("10", "خطوط أساس، مع الهجين وGRU-lite ونماذج المتعلمين"),
             (raw("sys.warm.median.min") + "–" + raw("sys.warm.median.max"), "وسيط الاستجابة بعد التسخين (مللي ثانية)"),
             (raw("sys.cold.rec.first") + " ث", "أول طلب ليوم غير مسخَّن: فوق الحد")]
    for i, (val, lab) in enumerate(tiles):
        stat(s, RIGHT - (i + 1) * w4 - i * 0.22, y, w4, 1.6, val, lab, color=ACCENT if i == 3 else PRIMARY, vsize=26)
    card(s, MX, y + 1.85, CW, 1.7, None,
         ["• محرّك واحد يحسب التوصية وتفسيرها بدوال خط التجارب نفسها، فما يراه المستخدم هو ما قُيّم.",
          "• المتعلم لا يرى درجة الخطر؛ ودرجة المدرّس «نسبية غير معايَرة».",
          "• لم يستعمل النظامَ متعلمون ولا مدرّسون بعد."], size=15)
    finish(D, s)


def s_thesis(D):
    s = D.slide(FOOT)
    y = title(s, "الأطروحة مكتملة: سبعة فصول وملاحق، بنسختي LaTeX وWord")
    chips(s, [("1 المقدمة", "السؤال والفرضيات"), ("2 الدراسة المرجعية", "38 عملاً والفجوة"),
              ("3 المنهجية", "البيانات والبروتوكول وقاعدة الحكم"), ("4 التصميم", "المعمارية والواجهة")],
          y, 1.3, size=14, arrows=False)
    chips(s, [("5 النتائج", "التطوير والتأكيد واللاحق"), ("6 المناقشة", "القراءة الجامعة والقيود"),
              ("7 الخاتمة", "الأجوبة والعمل المستقبلي"), ("الملاحق", "المصفوفة والنص المسجل والتفاصيل")],
          y + 1.5, 1.3, size=14, arrows=False)
    w3 = (CW - 0.44) / 3
    for i, (val, lab) in enumerate([(N_PAGES, "صفحة (نسخة LaTeX)"), (N_REFS, "مرجعاً"), (N_DECK, "شريحة عرض المناقشة")]):
        stat(s, RIGHT - (i + 1) * w3 - i * 0.22, y + 3.05, w3, 1.3, val, lab, vsize=24)
    finish(D, s)


def s_decisions(D):
    s = D.slide(FOOT)
    y = title(s, "نقاط تحتاج قرارك")
    rows = [[f"{i}. {a}", b] for i, (a, b) in enumerate(DECISIONS, 1)]
    table(s, MX, y, CW, ["النقطة", "ما أقترحه"], rows, weights=[5.0, 6.0], size=15, row_h=0.6, head_h=0.45,
          hl=(len(rows) - 1,))
    finish(D, s)


SLIDES = [s_title, s_status, s_changes, s_design, s_results, s_meaning, s_system, s_thesis, s_decisions]


# ================================================================== Word summary (Markdown → build_docx.py)
def md_table(head, rows, widths):
    """Pipe table; the dash counts set the relative column widths (pandoc), and a long line makes it full width."""
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("-" * (4 * w) for w in widths) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def u(s):
    """A Latin or numeric unit kept left-to-right and on one line inside Arabic text."""
    return "\u202a" + s.replace(" ", "\u00a0") + "\u202c"


def summary_md():
    vt = md_table(["الفرضية", "المقارنة", "متوسط الفرق [فاصل 95%]", "p بعد هولم", "الحكم"],
                  [[h, c, u(ci_plain("conf." + k)), raw(f"conf.{k}.pholm"), vd] for h, k, c, vd in VERDICTS],
                  [4, 6, 12, 4, 4])
    decisions = DECISIONS[:-1] + [("بيان الإفصاح عن استعمال أدوات الذكاء الاصطناعي في صدر الأطروحة", "مراجعته واعتماده"),
                                  DECISIONS[-1]]
    return f"""# ملخص تقدّم الرسالة ونتائجها

**{META['thesis_title']}** · كنان محمد قرحالي · إشراف: د. باسل الخطيب · مسودة للاطلاع، {TODAY}

## الخلاصة

- اكتمل العمل التجريبي والأطروحة (سبعة فصول وملاحق)، وهي مسودة بانتظار مراجعتك.
- السؤال بعد التحليل الاستكشافي: ما الذي يضيفه تحليل سلوك المتعلم إلى توصية الموارد فوق ما يمليه الجدول الدراسي؟
- التشغيل التأكيدي على {raw('frz.n.conf')} عرضاً من 2014: فرضية مؤكَّدة من أربع.
- الهجين السلوكي لم يتفوق على الشعبية الآنية؛ وترجيح السلوك يحسّن WRMF، وأكثر أثره من الحداثة.
- في آخر الملخص نقاط تحتاج قرارك.

## 1. ما تغيّر عن الخطة

{md_table(["البند", "الخطة", "المنفَّذ", "السبب"], [list(r) for r in CHANGES], [3, 5, 6, 9])}

والخصم في الفرضية الأولى صار الشعبية الآنية، لأنها وحدها بقيت عالية على الموارد الجديدة ({u('HR@10 = ' + raw('eda.pre.new.rp.hr'))}). الأرقام من التحليل الاستكشافي لعروض التطوير (2013).

## 2. مراحل العمل وحالتها

{md_table(["المرحلة", "الحالة", "المخرج"], [list(r) for r in STAGES], [5, 4, 9])}

## 3. المنهجية

- البيانات: OULAD، سبعة مقررات في 22 عرضاً؛ {raw('frz.n.dev')} عروض من 2013 لكل اختيار وضبط، و{raw('frz.n.conf')} عرضاً من 2014 لاختبار واحد.
- التمثيل: سلال أيام، وإشارة سلوكية متداخلة (حدوث، ثم عدد الأيام، ثم الحداثة، ثم الشدة).
- البروتوكول: قطع زمني واحد لكل المتعلمين، وترتيب على الكتالوج الكامل، وميزانية ضبط واحدة لكل النماذج.
- قاعدة الحكم مسجلة قبل الاختبار: مؤكَّدة إذا بلغ متوسط الفرق {u('δ = ' + raw('frz.delta'))}، واستبعد فاصل bootstrap-t العنقودي الصفر، وكانت p بعد هولم دون 0.05.
- النماذج: عشرة خطوط أساس، وهجين اختارته قاعدة قبول مسجلة، وشبكة GRU-lite، ونماذج لتحليل المتعلمين؛ كلها منفَّذة بـnumpy وpandas.

## 4. النتائج

{vt}

- H1 غير حاسمة: لا يكشف التصميم بقوة 80% أثراً أصغر من {u('MDE80 = ' + raw('mde.H1'))}.
- H4-أ: موجب ودال، لكنه دون أصغر أثر ذي قيمة عملية مسجل، فمدحوضة عملياً.
- NDCG@10 على 2014: الشعبية الآنية {raw('conf.A.RP.ndcg.3')}، والهجين {raw('conf.A.HYB.ndcg.3')}، و{u('SKNN ' + raw('conf.A.SKNN.ndcg.3'))}، و{u('GRU-lite ' + raw('conf.A.GRU.ndcg.3'))}، و{u('WRMF ' + raw('conf.A.WRMF.ndcg.3'))}.

## 5. ما تعنيه النتائج

- **التخصيص فوق الجدول:** لم يتقدم الهجين على الشعبية الآنية؛ وأقصى ما قد يكون أضافه نحو {raw('conf.H1.hi.rel')}% من مستواها.
- **ترجيح السلوك:** يحسّن WRMF في العروض الثلاثة عشر كلها، وأكثر الأثر من الحداثة؛ لكن WRMF يبقى دون نصف الشعبية الآنية.
- **تحليل المتعلمين:** ملامح السلوك تضيف قليلاً إلى عدّ النقرات؛ والملامح الأكاديمية والإدارية هي ما يرفع التنبؤ ({raw('conf.sec.m2m1.delta')}).
- **الخلاصة العملية:** ابدأ بالشعبية الآنية، واطلب من أي نموذج أعقد أن يتقدم عليها على فترة لم تُستعمل في اختياره.
- **لا تدّعي الرسالة** تفوّق النظام على أقوى خط أساس، ولا أثراً تعليمياً، ولا تعميماً خارج OULAD.

## 6. القيود الرئيسية

- مجموعة بيانات واحدة من مؤسسة واحدة، وتقييم على سجلات تاريخية.
- قاعدة قبول الهجين كالت بمكيالين، وحدّ وزن أرضية التخصيص قُرّر بعد نتائج التطوير.
- مقارنة H3 غير متكافئة في المعلومة: الجيران يرون سلال الأقران الحديثة، والشبكة لا تراها.
- التنفيذات اليدوية لم تُقارن بمكتبات مرجعية.

## 7. نقاط تحتاج قرارك

{chr(10).join(f"{i}. **{a}:** {b}." for i, (a, b) in enumerate(decisions, 1))}

## 8. الملفات

- الأطروحة كاملة: PDF من نسخة LaTeX ({N_PAGES} صفحة)، ونسخة Word.
- عرض التقدم: {len(SLIDES)} شرائح (PDF).
- الشيفرة والنتائج في المستودع، وكل رقم في الرسالة يعاد إنتاجه بأمر واحد.
"""


EMAIL = f"""**الموضوع:** رسالة الماجستير: ملخص التقدم والنتائج للاطلاع

حضرة الدكتور باسل الخطيب المحترم،

تحية طيبة، وبعد،

أضع بين يديك ما أُنجز في رسالتي «{META['thesis_title']}»:

- اكتمل التنفيذ والتشغيل التأكيدي على بيانات 2014: فرضية مؤكَّدة من أربع (ترجيح الإشارة السلوكية يحسّن تحليل المصفوفات)، والهجين السلوكي لم يتفوق على الشعبية الآنية.
- اكتملت مسودة الأطروحة بفصولها السبعة، ومعها النظام المنفَّذ.
- في المرفقات ملخص قصير وعرض من {len(SLIDES)} شرائح؛ والنقاط التي تحتاج قرارك في آخر كل منهما.

أتطلع إلى مناقشتها معك في الوقت الذي تراه مناسباً، وإلى ملاحظاتك لإغناء محتوى الرسالة ومضمونها.

مع التقدير،
كنان محمد قرحالي

**المرفقات:** ملخص-الأطروحة.docx · عرض-التقدم.pdf · (اختياري) الأطروحة كاملة PDF
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    D = L.Deck(META)
    for f in SLIDES:
        f(D)
    D.prs.core_properties.subject = "تقدّم العمل ونتائجه — مسودة للمراجعة مع المشرف"
    D.prs.save(OUT / "عرض-التقدم.pptx")
    with tempfile.TemporaryDirectory() as td:
        md = Path(td) / "summary.md"
        md.write_text(re.sub(r"\d{4}-\d{2}-\d{2}", lambda m: u(m.group()), summary_md()), encoding="utf-8")
        subprocess.run([sys.executable, str(ROOT / "scripts/build_docx.py"), str(OUT / "ملخص-الأطروحة.docx"), str(md),
                        "--no-cover", "--no-toc", "--body-pt", "12", "--title", "ملخص تقدّم الرسالة ونتائجها"], check=True)
    (OUT / "نص-البريد.md").write_text(EMAIL, encoding="utf-8")
    print(f"written {OUT}: {len(SLIDES)} slides, summary docx, e-mail text; {len(L.USED)} value keys")


if __name__ == "__main__":
    main()
