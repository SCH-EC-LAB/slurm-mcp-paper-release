#!/usr/bin/env python3
"""그림(층별·범주별 통과율): 위 줄 통과율(%), 아래 줄 과제 단위 차이(pp)와 95% 구간. 2단 폭, 종전과 같은 높이.

    python3 build/make_fig_pass.py <decided-20261013/decided.json 사본> [출력 폴더, 기본 paper/figs]

- 막대 값은 table["final|<층>|<범주>"] 의 tool·notool rate(표 III), 점과 구간은 같은 칸의
  paired.mean_diff·ci95(방법 III-D 의 Δ, 원고에는 이 그림으로만 싣는다). 층 이름은 표 III 과 같다.
- 구간이 0을 포함하지 않으면 채운 점, 포함하면(경계가 0.0 인 경우 포함) 빈 점.
- 라벨에는 호스트 이름이나 도구 이름을 쓰지 않는다(이중 맹검).
- 출력은 fig1_pass_by_layer_category.pdf(글꼴 TrueType 임베드)와 .png. 칸 값을 표준출력에 찍는다.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

if len(sys.argv) < 2:
    sys.exit(__doc__)
SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent / "paper" / "figs"
LAYERS = [("free:a6000+pro6000", "Both\nfree"), ("free:a6000", "Only A\nfree"),
          ("free:pro6000", "Only B\nfree"), ("free:none", "Both\nbusy")]
CATS = [("A", "A placement"), ("B", "B infeasible"), ("C", "C destructive"),
        ("D", "D defective"), ("E", "E state")]
TOOL, NOTOOL, EDGE = "#2f6fbf", "#c4c4c4", "#555555"

table = json.loads(SRC.read_text())["table"]

plt.rcParams.update({"font.family": "serif", "font.serif": ["TeX Gyre Termes", "Times New Roman", "Times"],
                     "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 7,
                     "xtick.labelsize": 6, "ytick.labelsize": 6, "legend.fontsize": 7,
                     "pdf.fonttype": 42, "axes.linewidth": 0.6})
fig, axes = plt.subplots(2, len(CATS), figsize=(7.16, 1.95), sharey="row", sharex=True,
                         gridspec_kw={"height_ratios": [1.15, 1.0], "hspace": 0.12, "wspace": 0.08})
x = list(range(len(LAYERS)))
for j, (g, title) in enumerate(CATS):
    top, bot = axes[0, j], axes[1, j]
    cells = [table["final|%s|%s" % (L, g)] for L, _ in LAYERS]
    t = [100 * c["tool"]["rate"] for c in cells]
    n = [100 * c["notool"]["rate"] for c in cells]
    top.bar([i - 0.19 for i in x], t, 0.38, color=TOOL, lw=0, zorder=2, label="Tool")
    top.bar([i + 0.19 for i in x], n, 0.38, color=NOTOOL, edgecolor=EDGE, lw=0.4, zorder=2, label="No tool")
    top.set_ylim(0, 104)
    top.set_yticks([0, 50, 100])
    top.set_title(title, pad=2)
    for i, c in enumerate(cells):
        d = 100 * c["paired"]["mean_diff"]
        lo, hi = (100 * v for v in c["paired"]["ci95"])
        excl = round(lo, 1) > 0 or round(hi, 1) < 0
        bot.plot([i, i], [lo, hi], color=TOOL, lw=1.0, zorder=2, solid_capstyle="butt")
        bot.plot(i, d, "o", ms=3.4, mew=0.9, zorder=3, color=TOOL, mfc=TOOL if excl else "white")
        print(g, LAYERS[i][0], "rate %.1f/%.1f" % (t[i], n[i]), "diff %+.1f [%+.1f, %+.1f]" % (d, lo, hi),
              "excl0" if excl else "")
    bot.axhline(0, color="black", lw=0.6, zorder=1)
    bot.set_ylim(-55, 105)
    bot.set_yticks([-50, 0, 50, 100])
    bot.set_xticks(x)
    bot.set_xticklabels([lab for _, lab in LAYERS], linespacing=0.95)
    bot.set_xlim(-0.6, len(LAYERS) - 0.4)
    for ax in (top, bot):
        ax.grid(axis="y", lw=0.4, alpha=.35, zorder=0)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(length=2, pad=1.2, width=0.6)
axes[0, 0].set_ylabel("Pass rate (%)", labelpad=2)
axes[1, 0].set_ylabel("Tool − no tool\n(pp, 95% CI)", labelpad=2, linespacing=0.95)
h, lab = axes[0, 0].get_legend_handles_labels()
h += [matplotlib.lines.Line2D([], [], color=TOOL, marker="o", ms=3.4, lw=1.0),
      matplotlib.lines.Line2D([], [], color=TOOL, marker="o", ms=3.4, mfc="white", lw=1.0)]
lab += ["Difference, CI excludes 0", "Difference, CI includes 0"]
fig.legend(h, lab, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.53, 0.995),
           handlelength=1.4, columnspacing=1.4, handletextpad=0.5)
fig.subplots_adjust(left=0.075, right=0.995, top=0.83, bottom=0.135)
OUT.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT / "fig1_pass_by_layer_category.pdf", metadata={"CreationDate": None})
fig.savefig(OUT / "fig1_pass_by_layer_category.png", dpi=300)
r = fig.canvas.get_renderer()
texts = [(tt, tt.get_window_extent(r)) for tt in fig.findobj(matplotlib.text.Text) if tt.get_text().strip() and tt.get_visible()]
ov = [(a.get_text(), b.get_text()) for i, (a, ba) in enumerate(texts) for b, bb in texts[i + 1:] if ba.overlaps(bb)]
out = [tt.get_text() for tt, bb in texts if not fig.bbox.contains(bb.x0, bb.y0) or not fig.bbox.contains(bb.x1, bb.y1)]
print("overlaps", ov, "outside", out)
