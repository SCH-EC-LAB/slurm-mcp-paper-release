#!/usr/bin/env python3
"""그림 2: 다섯 계정(U1~U5)의 일별 GPU 잡을 경로별(도구 배치·사용자 지정·도구 밖) 누적 막대로 그린다. 1단 폭.

    /usr/bin/python3 build/make_fig_daily.py <its-timeline-20261010 사본 폴더> [출력 폴더, 기본 paper/figs]

- 입력은 control 의 its-timeline-20261010/points.csv·segments.json(해시는 DATA.md). 원자료는 읽기만 한다.
- 세는 것은 dry_run 이 아닌 점 중 tool_placement·direct_designation·non_mcp_gpu_job 이다.
  모든 점에 job_id 가 있어 단위는 Slurm 에 들어간 잡이다(표 IV 는 배치 건수라 U2 가 22 대 20 으로 다르다).
  gpu_job_routing_unknown 은 그리지 않는다.
- 결함 구간은 segments.json 의 defect_first~defect_last, 세로선은 계정별 fix_arrival.
- 출력은 fig2_daily_by_account.pdf(조판용)와 .png(docx 합본용). 기간 합계를 표준출력에 찍는다.
matplotlib 이 필요하다.
"""
import csv
import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

if len(sys.argv) < 2:
    sys.exit(__doc__)
HERE = Path(sys.argv[1])
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent / "paper" / "figs"
TZ = dt.timezone(dt.timedelta(hours=9))
START, END = dt.datetime(2026, 9, 10, tzinfo=TZ), dt.datetime(2026, 10, 2, tzinfo=TZ)
ROWS = ["U1", "U2", "U3", "U4", "U5"]
ROW_NAME = {"U1": "U1\n(operator)", "U2": "U2\n(coauthor)", "U3": "U3", "U4": "U4", "U5": "U5"}
KINDS = [("tool_placement", "Tool-placed", "#2f6fbf"),
         ("direct_designation", "User-pinned", "#e8743b"),
         ("non_mcp_gpu_job", "Not via tool", "#b9b9b9")]

seg = json.loads((HERE / "segments.json").read_text())
bounds = {b["id"]: dt.datetime.fromisoformat(b["value"]) for b in seg["boundaries"]}
defect = (bounds["defect_first"], bounds["defect_last"])
arrival = {u: dt.datetime.fromisoformat(seg["s3_by_label"][u]["fix_arrival"]) for u in ROWS}

days = [START + dt.timedelta(days=i) for i in range((END - START).days)]
count = {u: {k: Counter() for k, _, _ in KINDS} for u in ROWS}
for r in csv.DictReader(open(HERE / "points.csv")):
    u, k = r["u_label"], r["kind"]
    if u not in ROWS or k not in count[u] or r["dry_run"] == "True":
        continue
    t = dt.datetime.fromisoformat(r["ts_kst"]).astimezone(TZ)
    if START <= t < END:
        count[u][k][t.date()] += 1

plt.rcParams.update({"font.family": "serif", "font.serif": ["TeX Gyre Termes", "Times New Roman", "Times"],
                     "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
                     "pdf.fonttype": 42})
fig, axes = plt.subplots(len(ROWS), 1, figsize=(3.45, 3.8), sharex=True,
                         gridspec_kw={"hspace": 0.18})
for ax, u in zip(axes, ROWS):
    ax.axvspan(defect[0], defect[1], color="#f4c7c3", lw=0, zorder=0)
    bottom = [0] * len(days)
    for k, label, color in KINDS:
        h = [count[u][k][d.date()] for d in days]
        ax.bar([d + dt.timedelta(hours=12) for d in days], h, width=0.8, bottom=bottom,
               color=color, lw=0, zorder=2, label=label)
        bottom = [a + b for a, b in zip(bottom, h)]
    ax.axvline(arrival[u], color="black", lw=1.0, zorder=3)
    ax.set_ylim(0, max(bottom) * 1.18 or 1)
    ax.set_ylabel(ROW_NAME[u], labelpad=3)
    ax.spines[["top", "right"]].set_visible(False)
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(2, integer=True))
    ax.tick_params(length=2, pad=1.5)
ax = axes[-1]
ax.set_xlim(START, END)
ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[10, 15, 20, 25, 30]))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
handles, labels = axes[0].get_legend_handles_labels()
handles += [matplotlib.patches.Patch(color="#f4c7c3", lw=0), matplotlib.lines.Line2D([], [], color="black", lw=1.0)]
labels += ["Defect (rejections)", "Fix arrived"]
fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.55, 1.0),
           handlelength=1.2, columnspacing=0.9, handletextpad=0.4)
fig.subplots_adjust(left=0.15, right=0.99, top=0.89, bottom=0.06)
for ext in ("pdf", "png"):
    fig.savefig(OUT / f"fig2_daily_by_account.{ext}", dpi=300, metadata={"CreationDate": None} if ext == "pdf" else None)
for u in ROWS:
    tot = {k: sum(count[u][k].values()) for k, _, _ in KINDS}
    after = {k: sum(v for d, v in count[u][k].items() if d >= arrival[u].date()) for k, _, _ in KINDS}
    print(u, "all", tot, "from arrival day", after, "max/day", max(sum(count[u][k][d.date()] for k, _, _ in KINDS) for d in days))
