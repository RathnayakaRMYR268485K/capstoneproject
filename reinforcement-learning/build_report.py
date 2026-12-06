"""Builds report.pdf from figures/ and figures/summary.json."""
import json
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle, KeepTogether)

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
S = json.load(open(os.path.join(FIG, "summary.json"), encoding="utf-8"))

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping

_F = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
for name, fn in [("TNR", "times.ttf"), ("TNR-B", "timesbd.ttf"),
                 ("TNR-I", "timesi.ttf"), ("TNR-BI", "timesbi.ttf")]:
    pdfmetrics.registerFont(TTFont(name, os.path.join(_F, fn)))
addMapping("TNR", 0, 0, "TNR"); addMapping("TNR", 1, 0, "TNR-B")
addMapping("TNR", 0, 1, "TNR-I"); addMapping("TNR", 1, 1, "TNR-BI")

ss = getSampleStyleSheet()
body = ParagraphStyle("b", parent=ss["BodyText"], fontName="TNR", fontSize=10.5,
                      leading=13.4, alignment=TA_JUSTIFY, spaceAfter=5)
h1 = ParagraphStyle("h1", parent=ss["Heading2"], fontName="TNR-B", fontSize=12.5,
                    spaceBefore=7, spaceAfter=3)
title = ParagraphStyle("t", parent=ss["Title"], fontName="TNR-B", fontSize=16, spaceAfter=2)
sub = ParagraphStyle("s", parent=body, alignment=TA_CENTER, fontSize=10, textColor=colors.HexColor("#52514e"))
cap = ParagraphStyle("c", parent=body, fontSize=9, leading=11, alignment=TA_JUSTIFY,
                     textColor=colors.HexColor("#333333"))
cell = ParagraphStyle("cell", parent=body, fontSize=9, leading=10.5, alignment=TA_CENTER, spaceAfter=0)


def P(t, st=body):
    return Paragraph(t, st)


def fig(name, width_cm):
    from PIL import Image as PImg
    path = os.path.join(FIG, name)
    w, h = PImg.open(path).size
    return Image(path, width=width_cm * cm, height=width_cm * cm * h / w)


def fmt_eps(lst):
    vals = [x for x in lst if x is not None]
    miss = len(lst) - len(vals)
    s = f"{sum(vals)/len(vals):.0f}" if vals else "never"
    return s + (f" ({miss}/5 never)" if miss and vals else "")


R, B, A = S["reinforce"], S["baseline"], S["a3c"]
TEXT = json.load(open(os.path.join(HERE, "report_text.json"), encoding="utf-8"))

story = [
    P("Policy-Gradient Methods on the MuJoCo Inverted Pendulum", title),
    P("REINFORCE vs. REINFORCE with a state-value baseline vs. A3C", sub),
    Spacer(1, 6),
    P("1. Setup", h1),
    P(TEXT["setup"]),
    P("2. Methods", h1),
    P(TEXT["reinforce"]),
    P(TEXT["baseline"]),
    P(TEXT["a3c"]),
]

hp = [["", "REINFORCE", "REINFORCE + baseline", "A3C"],
      ["Actor net", "4-16-32 tanh, Gaussian\n(mean, softplus std)", "same", "same"],
      ["Critic net", "-", "4-16-32-1 tanh", "4-16-32-1 tanh"],
      ["Optimiser / lr", "AdamW 1e-4", "AdamW 1e-4 (actor),\n1e-3 (critic)", "Shared Adam 5e-4"],
      ["Return target", "MC  G_t", "MC  G_t - V(s_t)", "20-step bootstrapped"],
      ["Update freq.", "every episode", "every episode", "every 20 steps / worker"],
      ["Other", "gamma = 0.99", "gamma = 0.99", "4 workers, entropy 1e-3,\ngrad-clip 40, gamma = 0.99"]]
t = Table([[P(c, cell) if isinstance(c, str) else c for c in row] for row in
           [[x.replace("\n", "<br/>") for x in r] for r in hp]],
          colWidths=[2.6 * cm, 4.2 * cm, 4.4 * cm, 4.6 * cm])
t.setStyle(TableStyle([
    ("LINEABOVE", (0, 0), (-1, 0), 0.8, colors.black),
    ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
    ("LINEBELOW", (0, -1), (-1, -1), 0.8, colors.black),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f0efec")),
    ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
]))
story += [KeepTogether([P("<b>Table 1.</b> Hyper-parameters. All runs: InvertedPendulum-v4, "
                          "5000 episodes, seeds {1, 2, 3, 5, 8}.", cap), t]), Spacer(1, 4)]

story += [P("3. Results", h1),
          KeepTogether([fig("per_method_seeds.png", 17.0),
                        P("<b>Figure 1.</b> Reward vs. episode for each method. Thin lines: "
                          "individual seeds (labelled s1-s8 at the right edge); thick line: "
                          "mean of the five seeds. Curves are 50-episode moving averages; the "
                          "maximum attainable reward is 1000 (episode truncated at 1000 steps).", cap)]),
          Spacer(1, 4),
          KeepTogether([fig("comparison.png", 14.0),
                        P("<b>Figure 2.</b> Mean reward across the five seeds for the three "
                          "methods (50-episode moving average); shaded band = \u00b11 standard "
                          "deviation across seeds.", cap)])]

rows = [["", "REINFORCE", "+ baseline", "A3C"],
        ["Mean reward, last 500 ep.", *[f"{d['last500_mean']:.0f} \u00b1 {d['last500_std_across_seeds']:.0f}" for d in (R, B, A)]],
        ["Mean reward, all 5000 ep.", *[f"{d['auc_mean']:.0f}" for d in (R, B, A)]],
        ["Episodes until avg. \u2265 500", *[fmt_eps(d["episodes_to_avg500"]) for d in (R, B, A)]],
        ["% of last 500 ep. at 1000", *[f"{100*d['frac_last500_at_1000']:.0f}%" for d in (R, B, A)]],
        ["Env. steps / seed (M)", *[f"{sum(d['total_env_steps_per_seed'])/5e6:.2f}" for d in (R, B, A)]],
        ["Wall time / seed (min)", *[f"{sum(d['runtime_s'])/5/60:.1f}" for d in (R, B, A)]]]
t2 = Table([[P(c, cell) for c in r] for r in rows], colWidths=[5.0 * cm, 3.6 * cm, 3.6 * cm, 3.6 * cm])
t2.setStyle(TableStyle([
    ("LINEABOVE", (0, 0), (-1, 0), 0.8, colors.black),
    ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
    ("LINEBELOW", (0, -1), (-1, -1), 0.8, colors.black),
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f0efec")),
    ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
]))
story += [Spacer(1, 4),
          KeepTogether([P("<b>Table 2.</b> Summary over the five seeds (mean \u00b1 std across "
                          "seeds). \"Episodes until avg. \u2265 500\" uses the 50-episode moving "
                          "average and is averaged over the seeds that reached it.", cap), t2]),
          P("4. Discussion", h1)]
story += [P(p) for p in TEXT["discussion"]]
story += [P("5. Conclusion", h1), P(TEXT["conclusion"]),
          P("<i>Code:</i> pendulum_pg.py (all three algorithms), run_all.ps1, plot_results.py, "
            "build_report.py.", cap)]

doc = SimpleDocTemplate(os.path.join(HERE, "report.pdf"), pagesize=A4,
                        leftMargin=2.0 * cm, rightMargin=2.0 * cm,
                        topMargin=1.7 * cm, bottomMargin=1.7 * cm,
                        title="Policy-Gradient Methods on the Inverted Pendulum")
doc.build(story)
print("wrote report.pdf")
