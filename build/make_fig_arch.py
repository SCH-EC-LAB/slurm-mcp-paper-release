#!/usr/bin/env python3
"""그림(구조): 연구 대상 시스템과 감사 자료원. 2단 폭(174 mm), 데이터 입력 없음.

    /usr/bin/python3 build/make_fig_arch.py [출력 폴더, 기본 paper/figs]

- 라벨은 전부 원고 III-A·III-B·IV 의 사실이다(호스트 이름·도구 이름 없음, 이중 맹검).
- 흑백 인쇄용: 자료원 층은 점선 테두리·원통, Slurm 밖 카드는 빗금, 제외 노드는 점선·회색.
- 출력은 fig_arch.pdf(글꼴 TrueType 임베드)와 .png(300 dpi). 글자 겹침·상자 밖 글자를 표준출력에 찍는다.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle, Ellipse

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "paper" / "figs"
W, H = 6.85, 3.35
FS = 8
INK, MUTED = "#1a1a1a", "#4d4d4d"
SERVER_FC, SLURM_FC, NODE_FC = "#dce8f6", "#e6e6e6", "#f2f2f2"
DATA_FC, BAND_FC = "#fbe3cc", "#fbf7f2"

plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "font.size": FS, "pdf.fonttype": 42, "ps.fonttype": 42, "hatch.linewidth": 0.5})
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")
boxed = []  # (text, patch) pairs checked for containment


def box(x, y, w, h, fc, ec=INK, lw=0.8, ls="-", hatch=None, r=0.04, z=2):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw,
                       ls=ls, hatch=hatch, zorder=z)
    ax.add_patch(p)
    return p


def text(x, y, s, patch=None, ha="center", va="center", color=INK, weight="normal", z=5, **kw):
    t = ax.text(x, y, s, ha=ha, va=va, color=color, fontsize=FS, fontweight=weight, zorder=z,
                **{"linespacing": 1.15, **kw})
    if patch is not None:
        boxed.append((t, patch))
    return t


def arrow(pts, ls="-", lw=0.9, color=INK, head=True):
    for i in range(len(pts) - 1):
        last = i == len(pts) - 2
        a = FancyArrowPatch(pts[i], pts[i + 1], arrowstyle="-|>" if (last and head) else "-",
                            mutation_scale=8, lw=lw, ls=ls, color=color, zorder=4,
                            shrinkA=0, shrinkB=0, capstyle="butt")
        ax.add_patch(a)


def cylinder(cx, y, w, h, label):
    e = 0.09
    body = Rectangle((cx - w / 2, y), w, h - e / 2, fc=DATA_FC, ec="none", zorder=2)
    ax.add_patch(body)
    ax.add_patch(Ellipse((cx, y), w, e, fc=DATA_FC, ec=INK, lw=0.8, ls="--", zorder=2))
    ax.add_patch(Rectangle((cx - w / 2, y), w, h - e / 2, fc=DATA_FC, ec="none", zorder=2.1))
    ax.plot([cx - w / 2] * 2, [y, y + h - e / 2], color=INK, lw=0.8, ls="--", zorder=3)
    ax.plot([cx + w / 2] * 2, [y, y + h - e / 2], color=INK, lw=0.8, ls="--", zorder=3)
    ax.add_patch(Ellipse((cx, y + h - e / 2), w, e, fc=DATA_FC, ec=INK, lw=0.8, ls="--", zorder=3))
    text(cx, y + (h - e) / 2, label, patch=body)
    return body


# ---- main row: agent -> MCP server -> sbatch -> Slurm -> nodes ----
agent = box(0.05, 1.95, 0.95, 0.6, "white")
text(0.525, 2.25, "User's LLM\ncoding agent", agent)
text(0.525, 1.72, "launches the\nserver over\nstdio via SSH", ha="center", va="center")
arrow([(1.0, 2.25), (1.3, 2.25)])

SX, SY, SW, SH = 1.3, 1.25, 2.72, 1.72
server = box(SX, SY, SW, SH, SERVER_FC, lw=1.6)
text(SX + SW / 2, SY + SH - 0.2, "MCP server, runs as the calling Unix user\n(no privileged daemon)", server,
     weight="bold")
text(SX + SW / 2, SY + SH - 0.52, "Six tools: queue, GPU availability, status,\nlog, submit, cancel", server)
sub = box(SX + 0.08, SY + 0.08, SW - 0.16, 0.98, "white", lw=0.7)
items = ["submit_job (gpu= GPU type):",
         "• Availability: Slurm's ledger (live allocation",
         "   state), cross-checked with a node agent",
         "• Placement by type, failover in policy order",
         "• Dry-run preview; real call re-decides",
         "• Submission memory (v0.4.0)",
         "• Blast-radius guard (denylist)"]
text(SX + 0.16, SY + 0.08 + 0.49, "\n".join(items), sub, ha="left", linespacing=1.12)

arrow([(SX + SW, 1.62), (4.46, 1.62)])
text(4.235, 1.69, "sbatch", ha="center", va="bottom", family="monospace")

slurm = box(4.46, 1.25, 0.9, 0.92, SLURM_FC)
text(4.91, 1.71, "Slurm\n23.11.11\ncons_tres,\nFIFO with\nbackfill", slurm)

nodeA = box(5.6, 2.42, 1.22, 0.55, NODE_FC)
text(6.21, 2.695, "Node A\n1× RTX A6000\n(48 GB)", nodeA)
nodeB = box(5.6, 1.25, 1.22, 1.08, NODE_FC)
text(6.21, 2.08, "Node B\n2× RTX PRO 6000\n(96 GB)", nodeB)
res = box(5.64, 1.31, 1.14, 0.44, "white", ec=INK, lw=0.6, ls="--", hatch="////", r=0.02)
lab = text(6.21, 1.53, "1 card: inference\nserver, not in Slurm", res)
lab.set_bbox(dict(fc="white", ec="none", pad=0.6))
arrow([(5.36, 2.0), (5.6, 2.6)])
arrow([(5.36, 1.7), (5.6, 1.7)])

# drained L40, greyed out and dashed, beside the agent-free corner
l40 = box(4.42, 2.38, 0.98, 0.59, "#f7f7f7", ec=MUTED, lw=0.8, ls=(0, (3, 2)))
text(4.91, 2.675, "Remote L40:\ndrained, serving\nonly, excluded", l40, color=MUTED)

# node agent feeds the availability check (route over the top)
arrow([(6.21, 2.97), (6.21, 3.13), (4.15, 3.13), (4.15, 2.05), (SX + SW, 2.05)], lw=0.8, ls=(0, (1, 1.5)))
text(5.18, 3.16, "node agent: physical and busy cards", va="bottom")
text(SX + SW / 2, 3.07, "Audited: the server's placement decisions", va="bottom", weight="bold")

# ---- data-source layer ----
band = box(0.02, 0.02, W - 0.04, 1.14, BAND_FC, ec=MUTED, lw=0.6, ls="--", r=0.05, z=0)
CY, CH = 0.42, 0.56
dlog = cylinder(2.66, CY, 1.35, CH, "Decision log\nwritten by the server\n(call_id, job ID)")
sacct = cylinder(5.1, CY, 0.98, CH, "Slurm\naccounting\n(sacct)")
dcgm = cylinder(6.25, CY, 1.08, CH, "DCGM per\ncard, every\n15 s")
gt = box(4.3, 0.24, 2.52, 0.84, "none", ec=INK, lw=0.8, ls=(0, (4, 2)), z=1)
text(5.56, 0.13, "Ground truth, independent of the decision log", weight="bold")

arrow([(SX + SW / 2 + 0.0, SY), (2.66, CY + CH)], ls="--")
arrow([(5.1, 1.25), (5.1, CY + CH)], ls="--")
arrow([(6.25, 1.25), (6.25, CY + CH)], ls="--")

audit = box(0.08, 0.1, 1.47, 0.98, "white", lw=1.6)
text(0.815, 0.59, "Audit: was the chosen\ncard free at decision\ntime? Join by job ID /\ncall_id, card UUID,\ntime", audit)
BUS = 0.31
for cx in (5.1, 6.25):
    arrow([(cx, CY - 0.045), (cx, BUS)], head=False, ls="--")
arrow([(6.25, BUS), (1.55, BUS)], ls="--")
arrow([(2.66 - 1.35 / 2, 0.7), (1.55, 0.7)], ls="--")

OUT.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT / "fig_arch.pdf", metadata={"CreationDate": None})
fig.savefig(OUT / "fig_arch.png", dpi=300)

r = fig.canvas.get_renderer()
texts = [(t, t.get_window_extent(r)) for t in ax.texts if t.get_text().strip()]
ov = [(a.get_text()[:20], b.get_text()[:20]) for i, (a, ba) in enumerate(texts) for b, bb in texts[i + 1:]
      if ba.overlaps(bb)]
outside = [t.get_text()[:20] for t, p in boxed
           if not p.get_window_extent(r).contains(t.get_window_extent(r).x0, t.get_window_extent(r).y0)
           or not p.get_window_extent(r).contains(t.get_window_extent(r).x1, t.get_window_extent(r).y1)]
clip = [t.get_text()[:20] for t, bb in texts if bb.x0 < 0 or bb.y0 < 0 or bb.x1 > fig.bbox.x1 or bb.y1 > fig.bbox.y1]
print("size_in", (W, H), "overlaps", ov, "text_outside_box", outside, "clipped", clip)
