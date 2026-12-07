#!/usr/bin/env python3
"""그림(감사 구성): 창 1 의 도구 배치 결정 294건의 구성과 판정. 1단 폭(84 mm). 막대 값은 감사 재분석 원자료에서 센다.

    python3 build/make_fig_audit.py [--operator U1] [--inputs <폴더, 기본 data/audit-reanalysis-20261130>] [출력 폴더, 기본 paper/figs]

- 입력은 감사 재분석 audit-reanalysis-20261130 의 per_decision.jsonl·policies.json·sensitivity.json 이다
  (기본 위치 data/audit-reanalysis-20261130). 읽기 전에 SHA256 을 DATA.md 「공개 자료」의 값과 대조하고 다르면 멈춘다.
  공개본의 per_decision.jsonl 은 user 값을 원고의 계정 라벨(U1~U5)로 바꾼 사본이고, 운영자는 U1 이다(--operator 기본값).
- 세는 규칙(결정별 기록에 시험 표시 필드가 없어 규칙으로 정한다):
  운영자 시험 미리보기 = kind=card, dry_run=true, 운영자 계정, 2026-09-25(KST). 전부 두 카드가 비어 있고 고른 카드가 비어 있어야 한다.
  자연 카드 선택 = 나머지 kind=card 를 audit_v1 true(고른 카드 빔) / false(고른 카드 사용 중, 빈 카드 없음)로 나눈다.
  자연 큐 결정 = kind=queue 를 audit_queue_justified true(빈 카드 없음) / false(다른 타입이 비었으나 호출자가 failover 를 끔)로 나눈다.
  네 판정 밖의 결정(미판정)이 하나라도 있으면 멈춘다.
- 교차 대조: policies.json 의 tool|card167(n = 시험 + 자연 카드, ok = 시험 + 빈 카드, busy_all = 사용 중)과
  sensitivity.json 의 base 설정(card.ok, card.busy_all, queue.justified, queue.unjustified).
- 센 값이 원고에 실린 값(PUBLISHED: 104 / 51 / 12 / 125 / 2, 합 294)과 다르면 그리지 않고 멈춘다.
- 묶음 부트스트랩(IV-A 의 [68.0, 96.2])도 여기서 다시 계산해 대조한다: 자연 카드 선택 63건을 계정·같은 초로 묶은 52묶음,
  묶음 단위 복원 추출 10,000회, random.Random(7) 의 randrange, 재표집마다 빈 카드 건수 합 / 결정 건수 합, 2.5·97.5 백분위(선형 보간).
  원 스크립트는 남아 있지 않아 이 계산은 독립 재계산이다(DATA.md). 난수 생성기가 다르면 같은 시드에서도 끝자리가 달라진다.
- 흑백 인쇄용: 판정마다 채움과 빗금을 함께 바꾼다. 막대 길이는 결정 건수에 비례한다.
- 출력은 fig_audit.pdf(글꼴 TrueType 임베드)와 .png(300 dpi). 센 값, 합계 검산, 글자 겹침을 표준출력에 찍는다.
matplotlib 이 필요하다.
"""
import argparse
import datetime as dt
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent.parent
SHA256 = {"per_decision.jsonl": "557e107dedd43b4d466bf4e218768ab805e86faa0b8d87b31fda99493c050f30",
          "policies.json": "13846430131d75ef07e5566e6c310f6beeb7e09a52f022c791bfa47e57bb4f7b",
          "sensitivity.json": "9d2ba0d039a4b60b59af594562f5f2b2b6c016ed7e619492bec03ebe63cb07f9"}
PUBLISHED = {"test": 104, "free": 51, "busy": 12, "qfull": 125, "qoff": 2}   # 원고 그림 3·표 III 의 값
PUBLISHED_BUNDLES, PUBLISHED_BOOT = 52, "[68.0, 96.2]"
TEST_DAY = dt.date(2026, 9, 25)
KST = dt.timezone(dt.timedelta(hours=9))

ap = argparse.ArgumentParser(description="감사 구성 그림. 값은 감사 재분석 원자료에서 센다.")
ap.add_argument("out", nargs="?", type=Path, default=ROOT / "paper" / "figs", help="출력 폴더")
ap.add_argument("--operator", default="U1", help="운영자 계정 라벨(공개본의 user 값은 원고의 U1~U5 라벨이다)")
ap.add_argument("--inputs", type=Path, default=ROOT / "data" / "audit-reanalysis-20261130",
                help="audit-reanalysis-20261130 사본 폴더")
args = ap.parse_args()
OUT = args.out


def stop(why: str) -> None:
    sys.exit(f"make_fig_audit: {why}")


def load(name: str) -> bytes:
    path = args.inputs / name
    if not path.is_file():
        stop(f"입력이 없다: {path} (공개본의 data/audit-reanalysis-20261130, DATA.md)")
    raw = path.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != SHA256[name]:
        stop(f"{name} 의 SHA256 이 DATA.md 와 다르다: {got}")
    return raw


def count(rows) -> dict:
    """결정별 기록에서 그림의 다섯 값을 센다. 네 판정 밖의 결정이 있으면 멈춘다."""
    kinds = Counter(r["kind"] for r in rows)
    if set(kinds) != {"card", "queue"}:
        stop(f"kind 가 card·queue 밖이다: {sorted(kinds)}")
    if not any(r["user"] == args.operator for r in rows):
        stop("--operator 와 같은 user 가 원자료에 없다")
    card = [r for r in rows if r["kind"] == "card"]
    queue = [r for r in rows if r["kind"] == "queue"]
    test = [r for r in card if r["dry_run"] is True and r["user"] == args.operator
            and dt.datetime.fromisoformat(r["ts"]).astimezone(KST).date() == TEST_DAY]
    natural = [r for r in card if r not in test]
    if not all(r["state"] == "both_free" and r["audit_v1"] == "true" for r in test):
        stop("운영자 시험 미리보기 가운데 두 카드가 다 비지 않았거나 고른 카드가 비지 않은 결정이 있다")
    unjudged = [r for r in natural if r["audit_v1"] not in ("true", "false")] \
        + [r for r in queue if r["audit_queue_justified"] not in ("true", "false")]
    if unjudged:
        stop(f"네 판정 밖의 결정이 {len(unjudged)}건 있다")
    return {"test": len(test), "free": sum(r["audit_v1"] == "true" for r in natural),
            "busy": sum(r["audit_v1"] == "false" for r in natural),
            "qfull": sum(r["audit_queue_justified"] == "true" for r in queue),
            "qoff": sum(r["audit_queue_justified"] == "false" for r in queue),
            "natural_card": natural, "unjudged": len(unjudged)}


def bundle_bootstrap(natural, replicates: int = 10000, seed: int = 7):
    """자연 카드 선택을 계정·같은 초로 묶어 묶음 단위로 재표집한 상태 일치율의 95% 백분위 구간."""
    bundles = {}
    for r in natural:
        bundles.setdefault((r["user"], r["ts"][:19]), []).append(r["audit_v1"] == "true")
    k = [sum(v) for v in bundles.values()]
    n = [len(v) for v in bundles.values()]
    rnd, m, stats = random.Random(seed), len(k), []
    for _ in range(replicates):
        draw = [rnd.randrange(m) for _ in range(m)]
        stats.append(100 * sum(k[i] for i in draw) / sum(n[i] for i in draw))
    stats.sort()

    def percentile(q: float) -> float:
        pos = (len(stats) - 1) * q / 100
        lo = int(pos)
        hi = min(lo + 1, len(stats) - 1)
        return stats[lo] + (stats[hi] - stats[lo]) * (pos - lo)
    return m, Counter(n), f"[{percentile(2.5):.1f}, {percentile(97.5):.1f}]"


rows = [json.loads(line) for line in load("per_decision.jsonl").decode().splitlines() if line.strip()]
policies = json.loads(load("policies.json"))
sensitivity = json.loads(load("sensitivity.json"))
got = count(rows)
natural_card = got.pop("natural_card")
unjudged = got.pop("unjudged")
tool, base = policies["tool|card167"], sensitivity["base(1024,5,15s)"]
cross = {"policies tool|card167 n": (tool["n"], got["test"] + got["free"] + got["busy"]),
         "policies tool|card167 ok": (tool["ok"], got["test"] + got["free"]),
         "policies tool|card167 busy_all": (tool["busy_all"], got["busy"]),
         "sensitivity base card.ok": (base["card.ok"], got["test"] + got["free"]),
         "sensitivity base card.busy_all": (base["card.busy_all"], got["busy"]),
         "sensitivity base queue.justified": (base["queue.justified"], got["qfull"]),
         "sensitivity base queue.unjustified": (base["queue.unjustified"], got["qoff"])}
for name, (theirs, ours) in cross.items():
    if theirs != ours:
        stop(f"교차 대조 불일치: {name} = {theirs}, 결정별 기록에서 센 값 = {ours}")
if got != PUBLISHED:
    stop(f"센 값 {got} 이 원고에 실린 값 {PUBLISHED} 과 다르다")
if len(rows) != sum(got.values()) or sum(got.values()) != 294:
    stop(f"합계가 294 가 아니다: 기록 {len(rows)}줄, 센 값 합 {sum(got.values())}")
n_bundles, bundle_sizes, boot = bundle_bootstrap(natural_card)
if (n_bundles, boot) != (PUBLISHED_BUNDLES, PUBLISHED_BOOT):
    stop(f"묶음 부트스트랩이 원고와 다르다: {n_bundles}묶음 {boot}, 원고는 {PUBLISHED_BUNDLES}묶음 {PUBLISHED_BOOT}")
print("counted", got, "unjudged", unjudged, "cross-checks", len(cross), "ok")
print("bundle bootstrap: bundles", n_bundles, "sizes", dict(sorted(bundle_sizes.items())),
      "95% percentile, 10000 replicates, seed 7 ->", boot)

W, H = 3.31, 2.45
FS = 8
INK = "#1a1a1a"
OUTCOMES = {
    "free": dict(fc="#dce8f6", hatch=None, label="Chosen card free"),
    "busy": dict(fc="#e8743b", hatch="xxxx", label="Chosen card busy; no card was free"),
    "qfull": dict(fc="#e6e6e6", hatch="////", label="Queued; no card was free"),
    "qoff": dict(fc="#1a1a1a", hatch=None, label="Queued; other type free, failover\ndisabled by the caller"),
}
ROWS = [(f"{got['test']} operator test previews (09-25, both cards free)", [("free", got["test"])]),
        (f"{got['free'] + got['busy']} natural card-choosing decisions", [("free", got["free"]), ("busy", got["busy"])]),
        (f"{got['qfull'] + got['qoff']} natural queue decisions", [("qfull", got["qfull"]), ("qoff", got["qoff"])])]
TOTAL = sum(n for _, segs in ROWS for _, n in segs)
assert TOTAL == 294
assert [sum(n for _, n in segs) for _, segs in ROWS] == [104, 63, 127]

plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "font.size": FS, "pdf.fonttype": 42, "ps.fonttype": 42, "hatch.linewidth": 0.5})
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")

X0, SCALE = 0.08, 2.6 / 127          # inches per decision; the longest bar (127) is 2.6 in
BAR_H, LAB_H, STEP = 0.2, 0.2, 0.53
top = H - 0.05
for i, (label, segs) in enumerate(ROWS):
    yl = top - i * STEP
    ax.text(X0, yl, label, ha="left", va="top", fontsize=FS, color=INK, linespacing=1.1)
    yb = yl - LAB_H - BAR_H
    x = X0
    for kind, n in segs:
        st = OUTCOMES[kind]
        ax.add_patch(Rectangle((x, yb), n * SCALE, BAR_H, fc=st["fc"], ec=INK, lw=0.6, hatch=st["hatch"], zorder=2))
        w = n * SCALE
        if w > 0.35:
            t = ax.text(x + w / 2, yb + BAR_H / 2, str(n), ha="center", va="center", fontsize=FS, color=INK, zorder=4)
            if st["hatch"]:
                t.set_bbox(dict(fc="white", ec="none", pad=0.4))
        else:
            ax.text(x + w + 0.05, yb + BAR_H / 2, str(n), ha="left", va="center", fontsize=FS, color=INK)
        x += w

# legend: one swatch per outcome
ly = top - len(ROWS) * STEP - 0.1
for j, (kind, st) in enumerate(OUTCOMES.items()):
    y = ly - j * 0.165 - (0.06 if j == 3 else 0)
    ax.add_patch(Rectangle((X0, y - 0.055), 0.2, 0.11, fc=st["fc"], ec=INK, lw=0.6, hatch=st["hatch"]))
    ax.text(X0 + 0.27, y, st["label"], ha="left", va="center" if j < 3 else "center", fontsize=FS, color=INK,
            linespacing=1.1)

OUT.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT / "fig_audit.pdf", metadata={"CreationDate": None})
fig.savefig(OUT / "fig_audit.png", dpi=300)

r = fig.canvas.get_renderer()
texts = [(t, t.get_window_extent(r)) for t in ax.texts if t.get_text().strip()]
ov = [(a.get_text()[:20], b.get_text()[:20]) for i, (a, ba) in enumerate(texts) for b, bb in texts[i + 1:]
      if ba.overlaps(bb)]
clip = [t.get_text()[:20] for t, bb in texts if bb.x0 < 0 or bb.y0 < 0 or bb.x1 > fig.bbox.x1 or bb.y1 > fig.bbox.y1]
print("size_in", (W, H), "total", TOTAL, "overlaps", ov, "clipped", clip)
