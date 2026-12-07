#!/usr/bin/env python3
"""그림(연구 설계): 위는 관찰 기간 타임라인(창 1·서버실 이전·창 2, 표 V 의 S1~S7), 아래는 RQ 별 자료→분석→산출.
2단 폭(174 mm), 데이터 입력 없음.

    /usr/bin/python3 build/make_fig_design.py [출력 폴더, 기본 paper/figs]

- 시각은 원고 III-B·IV-C·IV-D·표 V 의 값(현지 시각). 통제 비교는 원고에 종료 시각만 있어 끝 표시만 그린다.
- S3/S4 경계는 계정마다 다르므로(수정판 도착) 한 막대로 그린다.
- 흑백 인쇄용: 이전 기간은 빗금, 결함 기간은 진한 채움, 자료는 점선·분석은 실선·산출은 굵은 테두리.
- 출력은 fig_design.pdf(글꼴 TrueType 임베드)와 .png(300 dpi). 글자 겹침·상자 밖 글자를 표준출력에 찍는다.
"""
import datetime as dt
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "paper" / "figs"
W, H = 6.85, 3.55
FS = 8
INK, MUTED = "#1a1a1a", "#4d4d4d"
WIN_FC, DEFECT_FC, Q_FC = "#dce8f6", "#e8743b", "#eeeeee"

plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "font.size": FS, "pdf.fonttype": 42, "ps.fonttype": 42, "hatch.linewidth": 0.5})
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")
boxed = []


def text(x, y, s, patch=None, ha="center", va="center", color=INK, weight="normal", **kw):
    t = ax.text(x, y, s, ha=ha, va=va, color=color, fontsize=FS, fontweight=weight, zorder=5,
                **{"linespacing": 1.15, **kw})
    if patch is not None:
        boxed.append((t, patch))
    return t


def box(x, y, w, h, fc, ec=INK, lw=0.8, ls="-", hatch=None, r=0.03):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, ls=ls,
                       hatch=hatch, zorder=2)
    ax.add_patch(p)
    return p


def arrow(a, b, ls="-"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=8, lw=0.9, ls=ls, color=INK, zorder=4,
                                 shrinkA=0, shrinkB=0))


# ---------------- top: timeline ----------------
T0, T1 = dt.datetime(2026, 9, 9, 12), dt.datetime(2026, 10, 11, 6)
X0, X1 = 0.62, 6.78


def X(t):
    return X0 + (X1 - X0) * (t - T0).total_seconds() / (T1 - T0).total_seconds()


def T(s):
    return dt.datetime.strptime("2026-" + s, "%Y-%m-%d %H:%M")


w1a, w1b, w2a, cut = T("09-10 16:23"), T("10-01 13:51"), T("10-06 21:10"), T("10-10 23:22")
s2a, s2b, s6b, cmp_end = T("09-10 21:38"), T("09-12 16:33"), T("10-08 09:05"), T("10-10 00:10")

OBS_Y, SEG_Y, BH = 3.12, 2.76, 0.24


def bar(a, b, y, fc, label=None, hatch=None, ec=INK, lw=0.7):
    p = Rectangle((X(a), y), X(b) - X(a), BH, fc=fc, ec=ec, lw=lw, hatch=hatch, zorder=2)
    ax.add_patch(p)
    if label:
        t = text((X(a) + X(b)) / 2, y + BH / 2, label, p)
        if hatch:
            t.set_bbox(dict(fc="white", ec="none", pad=0.5))
    return p


text(0.08, OBS_Y + BH / 2, "Windows", ha="left")
text(0.08, SEG_Y + BH / 2, "Segments", ha="left")
bar(w1a, w1b, OBS_Y, WIN_FC, "Window 1")
bar(w1b, w2a, OBS_Y, "white", "Server-room move", hatch="////")
bar(w2a, cut, OBS_Y, WIN_FC, "Window 2")
for t, s in [(w1a, "09-10 16:23"), (w1b, "10-01 13:51"), (w2a, "10-06 21:10"), (cut, "10-10 23:22")]:
    ax.plot([X(t)] * 2, [OBS_Y + BH, OBS_Y + BH + 0.05], color=INK, lw=0.7, zorder=3)
text(X(w1a), OBS_Y + BH + 0.06, "09-10 16:23", ha="left", va="bottom")
text(X(w1b), OBS_Y + BH + 0.06, "10-01 13:51", ha="center", va="bottom")
text(X(w2a), OBS_Y + BH + 0.06, "10-06 21:10", ha="right", va="bottom")
text(X(cut), OBS_Y + BH + 0.06, "10-10 23:22", ha="right", va="bottom")

bar(w1a, s2a, SEG_Y, "white")
text(X(w1a) - 0.03, SEG_Y + BH / 2, "S1", ha="right")
bar(s2a, s2b, SEG_Y, DEFECT_FC, "S2")
bar(s2b, w1b, SEG_Y, "white", "S3 → S4 (boundary: max(end of S2, account arrival))")
bar(w1b, w2a, SEG_Y, "white", "S5", hatch="////")
bar(w2a, s6b, SEG_Y, "white", "S6")
bar(s6b, cut, SEG_Y, "white", "S7")

AX_Y = 2.56
ax.plot([X0, X1], [AX_Y, AX_Y], color=INK, lw=0.7, zorder=3)
for d in (dt.datetime(2026, 9, 10), dt.datetime(2026, 9, 15), dt.datetime(2026, 9, 20), dt.datetime(2026, 9, 25),
          dt.datetime(2026, 9, 30), dt.datetime(2026, 10, 5), dt.datetime(2026, 10, 10)):
    ax.plot([X(d)] * 2, [AX_Y, AX_Y - 0.04], color=INK, lw=0.7, zorder=3)
    text(X(d), AX_Y - 0.06, d.strftime("%m-%d"), va="top")
# defect-period times and the comparison's end marker
text(X(s2a), AX_Y + 0.03, "S2 = defect period, 09-10 21:38 to 09-12 16:33", ha="left", va="bottom")
ax.plot([X(cmp_end)], [AX_Y + 0.08], marker="v", ms=5, color=INK, zorder=4, clip_on=False)
text(X(cmp_end) - 0.07, AX_Y + 0.08, "Controlled comparison: collection ended 10-10 00:10", ha="right", va="center")
ax.plot([X(cmp_end)] * 2, [AX_Y, AX_Y + 0.05], color=INK, lw=0.7, zorder=3)

# ---------------- bottom: research questions ----------------
LX = 0.62
CW, GAP = (W - LX - 0.05 - 2 * 0.1) / 3, 0.1
ROWS = {"q": (1.82, 0.47), "data": (1.3, 0.42), "ana": (0.58, 0.62), "out": (0.04, 0.44)}
STYLE = {"q": dict(fc=Q_FC, lw=0.8), "data": dict(fc="white", lw=0.9, ls=(0, (3, 2))),
         "ana": dict(fc="white", lw=0.8), "out": dict(fc=WIN_FC, lw=1.6)}
for key, lab in [("data", "Data"), ("ana", "Analysis"), ("out", "Output")]:
    y, h = ROWS[key]
    text(0.08, y + h / 2, lab, ha="left")
COLS = [
    {"q": "RQ1  Were the deployed tool's\nplacement decisions right?",
     "data": "Decision log, Slurm accounting,\nDCGM (window 1); injected\nconcurrent submissions",
     "ana": "Audit: 190 natural decisions (63\ncard-choosing, 127 queue) + 104\noperator test previews reported\nseparately; submission memory\noff vs. on (80 rounds)",
     "out": "State-view accuracy and\nno-regret rate; stacked\nrounds, memory off vs. on"},
    {"q": "RQ2  Where does the measured\npass-rate difference over the same\nmodel without the tool come from?",
     "data": "40 tasks × 4 cluster-state layers;\ntool vs. no tool, same task grader\n(3,672 graded trials)",
     "ana": "Paired differences by category\nand layer; decision-log verdict\nvs. task grader",
     "out": "Difference by category, also\nre-graded under the policy-neutral\nrule; failures the tool's own log passed"},
    {"q": "RQ3  What did the affected\naccounts do after the tool\nrejected valid requests?",
     "data": "Decision log + Slurm accounting:\n3 rejected accounts, defect\nperiod S2",
     "ana": "Delay from first rejection to\nfirst user-pinned call; routes\nafter the fixed build arrived",
     "out": "Per-account case report"},
]
for i, col in enumerate(COLS):
    x = LX + i * (CW + GAP)
    for key in ("q", "data", "ana", "out"):
        y, h = ROWS[key]
        p = box(x, y, CW, h, **STYLE[key])
        text(x + CW / 2, y + h / 2, col[key], p, weight="bold" if key == "q" else "normal")
    for top, bot in (("q", "data"), ("data", "ana"), ("ana", "out")):
        arrow((x + CW / 2, ROWS[top][0]), (x + CW / 2, ROWS[bot][0] + ROWS[bot][1]))
ax.plot([0.05, W - 0.05], [2.34, 2.34], color=MUTED, lw=0.5, zorder=1)

OUT.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT / "fig_design.pdf", metadata={"CreationDate": None})
fig.savefig(OUT / "fig_design.png", dpi=300)

r = fig.canvas.get_renderer()
texts = [(t, t.get_window_extent(r)) for t in ax.texts if t.get_text().strip()]
ov = [(a.get_text()[:20], b.get_text()[:20]) for i, (a, ba) in enumerate(texts) for b, bb in texts[i + 1:]
      if ba.overlaps(bb)]
outside = []
for t, p in boxed:
    tb, pb = t.get_window_extent(r), p.get_window_extent(r)
    if not (pb.contains(tb.x0, tb.y0) and pb.contains(tb.x1, tb.y1)):
        outside.append(t.get_text()[:20])
clip = [t.get_text()[:20] for t, bb in texts if bb.x0 < 0 or bb.y0 < 0 or bb.x1 > fig.bbox.x1 or bb.y1 > fig.bbox.y1]
print("size_in", (W, H), "overlaps", ov, "text_outside_box", outside, "clipped", clip)
