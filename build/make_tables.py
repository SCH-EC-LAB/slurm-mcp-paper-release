#!/usr/bin/env python3
"""원고 표 IV(제출 메모리 시험)와 표 V(통제 비교 본표)를 결과 JSON 에서 바로 만든다.
(v11 에서 표 번호를 첫 인용 순서로 다시 매겼다. 옛 표 II·III 이 지금의 표 IV·V, 옛 표 VII 이 표 III 이다.)

    python3 build/make_tables.py --decided <decided.json> --ifl <summary.json> --sens <sensitivity.json> --out build/tables.tex
    python3 build/make_tables.py --check                                      # 원자료 없이 하는 대조
    python3 build/make_tables.py --decided ... --ifl ... --sens ... --check   # 원자료 대조까지
    python3 build/make_tables.py --decided ... --ifl ... --sens ... --c1 build/c1.json [--out … | --check]   # 표 V 에 세 번째 팔(C-1)

입력은 control 원자료(DATA.md 의 해시)다. tables.tex 머리에 입력 해시를 적는다.
build.py 는 원고의 md 표 IV·V 자리에 이 파일의 표를 넣는다. 원고 md 표는 읽기용이다.
--sens 는 지정 타입 대기도 통과로 치는 재채점(sensitivity.json)이다. 표 V 의 A 아래 한 줄과 민감도 구절이 여기서 나온다.
--c1 은 제출 정책을 시스템 프롬프트에 적은 no-tool 재실행(C-1, post-hoc)의 통과율이다. decided.json 과 같은
`final|<층>|<범주>` 키에 {"c1": {"n", "passed", "rate"}} 가 있다. 표 V 의 칸이 tool / no-tool / C-1 이 된다.
tool·no-tool 값은 그대로 decided.json 에서 오고, C-1 의 민감도 줄은 c1.json 의 sens_A 에서 온다.
--c1 없이 --check 하면 원고 표 V 의 C-1 팔은 떼고 앞의 두 팔만 원자료와 대조한다.

--check 가 보는 것(하나라도 다르면 종료 코드 1):
  원자료 없이  ① 원고 md 표 IV·V 가 build/tables.tex(생성 산출물)와 칸마다 같은지
               ② 표 III(배치 감사): 줄마다 비율과 95% Clopper-Pearson 구간을 건수에서 다시 계산, 계정별 줄의 합,
                  카드 선택 + 큐 대기 = 전체, 기준 정책 줄의 분모
               ③ 초록의 열 항목이 본문·표와 같은 값인지: 상태 일치 건수(N of M natural card-choosing decisions, 표 III),
                  묶음 부트스트랩 구간(IV-A 본문의 「bundle bootstrap interval」과 글자 그대로; 95% 는 본문·방법에만 적고 초록에는 적지 않는다), 같은 초 순서에 따른 상한(IV-A 「would be N of M」),
                  운영자 건수(the operator issued N of the M (K free), 표 III 운영자 줄), 빈 카드를 지나친 결정 없음(표 III no-regret),
                  failover 없음·노드 에이전트 대조 제거(IV-A 기준 정책 문단의 두 문장),
                  정책 중립·가드 과제 제외 가중 차이와 구간(IV-C 민감도 구절), 전체 가중 차이(IV-C 기준 구절),
                  과제 수(표 II 합), 거부 계정 수와 최대 우회 지연(표 VI)
               ③-2 IV-A 본문의 실제 제출 부분집합(N of the M real submissions, 비율·95% Clopper-Pearson 구간)을
                  건수에서 다시 계산하고, 실제 제출 + 자연 미리보기 = 카드 선택 건수, 실패 건수 = 표 III 의 실패 건수인지
  원자료가 있으면 ④ 표 IV·V 와 IV-C 구절을 JSON 에서 다시 만들어 대조. 공동 재표집 구간과 C-1 구절은 --c1 을 쓴다.
               없는 입력에 기대는 대조는 「건너뜀」으로 적는다.
②③은 건수의 내적 일관성만 본다. 건수 자체(51, 125, 12 …)는 control 의 감사 재분석 자료가 있어야 확인된다(DATA.md).
"""
import argparse
import hashlib
import json
import re
import sys
from math import comb
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "paper" / "04-results.md"
METHOD = ROOT / "paper" / "03-method.md"
ABSTRACT = ROOT / "paper" / "00-abstract.md"
TABLES_TEX = ROOT / "build" / "tables.tex"
# 원고 md 의 표 번호(첫 인용 순서). build.py 의 GENERATED 와 같아야 한다.
TASK_NUM, AUDIT_NUM, IFL_NUM, MAIN_NUM, REJECT_NUM = "II", "III", "IV", "V", "VI"

LAYERS = [("free:a6000+pro6000", "Both free"), ("free:a6000", "Only A free"),
          ("free:pro6000", "Only B free"), ("free:none", "Both busy")]
ROWS = [("ALL", "All"), ("exC", "Excluding C"), ("A", "A placement"), ("B", "B infeasible"),
        ("C", "C destructive"), ("D", "D defective"), ("E", "E state")]
SENS_ROW = "A, named-type queue passes"
TRIALS_C1 = "Trials (tool / no-tool / no-tool, policy)"


def pct(x: float) -> str:
    return f"{100 * x:.1f}"


def c1_pct(x: Dict[str, Any]) -> str:
    return f"{100 * x['passed'] / x['n']:.1f}"


def signed(x: float) -> str:
    v = round(100 * x, 1)
    return "0.0" if v == 0 else f"{v:+.1f}"


def pval(p: float) -> str:
    if p >= 0.05:
        return f"{p:.1f}"
    m, e = f"{p:.1e}".split("e")
    return f"{m}e{int(e)}"


def ifl_rows(s: Dict[str, Any]) -> List[List[str]]:
    c, fisher = s["cells"], s["fisher_off_vs_on"]
    rows = []
    for k in (2, 3):
        for dd in (0, 1):
            off, on = c[f"off-k{k}-d{dd}"], c[f"on-k{k}-d{dd}"]

            def stack(x: Dict[str, Any]) -> str:
                lo, hi = x["ci95_exact"]
                return f"{x['stack']}/{x['n']} [{lo:.2f}, {hi:.2f}]"
            rows.append([str(k), f"{dd} s", stack(off), stack(on),
                         f"{off['correct']}/{off['n']}", f"{on['correct']}/{on['n']}",
                         pval(fisher[f"k{k}-d{dd}"]["fisher_p"])])
    return rows


def main_rows(d: Dict[str, Any], c1: Optional[Dict[str, Any]] = None) -> Dict[str, List[List[str]]]:
    t = d["table"]

    def cell(lay: str, c: str) -> Dict[str, Any]:
        return t[f"final|{lay}|{c}"]

    def third(lay: str, c: str) -> Optional[Dict[str, Any]]:
        """C-1 칸. 같은 no-tool 스냅샷을 다시 돌린 것이므로 n 이 no-tool 과 같아야 한다."""
        if c1 is None:
            return None
        x = c1["table"][f"final|{lay}|{c}"]["c1"]
        if x["n"] != cell(lay, c)["notool"]["n"]:
            sys.exit(f"c1.json 의 칸 {lay}|{c} 의 n {x['n']} 이 decided.json 의 no-tool n 과 다르다")
        return x
    cols = LAYERS + [("ALL", "")]
    if c1 is None:
        a = [["Trials (tool / no-tool)"] +
             [f"{cell(l, 'ALL')['tool']['n']:,} / {cell(l, 'ALL')['notool']['n']:,}" for l, _ in cols]]
    else:
        a = [[TRIALS_C1] +
             [f"{cell(l, 'ALL')['tool']['n']:,} / {cell(l, 'ALL')['notool']['n']:,} / {third(l, 'ALL')['n']:,}"
              for l, _ in cols]]
    for c, name in ROWS:
        a.append([name] + [f"{pct(cell(l, c)['tool']['rate'])} / {pct(cell(l, c)['notool']['rate'])}"
                           + ("" if c1 is None else f" / {c1_pct(third(l, c))}")
                           for l, _ in cols])
    b = []
    for c, name in ROWS:
        r = [name]
        for l, _ in LAYERS:
            p = cell(l, c)["paired"]
            lo, hi = p["ci95"]
            r.append(f"{signed(p['mean_diff'])} [{signed(lo)}, {signed(hi)}]")
        b.append(r)
    return {"a": a, "b": b}


def sens_row(d: Dict[str, Any], sv: Dict[str, Any], c1: Optional[Dict[str, Any]] = None) -> List[str]:
    """표 V 의 A 아래 줄. 기준 쪽(table_base)이 decided.json 과 같은지 먼저 본다."""
    t, base, sens = d["table"], sv["table_base"], sv["table_sens"]
    for key, b in base.items():
        ref = t[f"final|{key}"]
        for arm in ("tool", "notool"):
            if (b[arm]["n"], b[arm]["passed"]) != (ref[arm]["n"], ref[arm]["passed"]):
                sys.exit(f"sensitivity.json 의 기준 칸 {key} {arm} 이 decided.json 과 다르다")
        if (b["paired"]["mean_diff"], b["paired"]["ci95"]) != (ref["paired"]["mean_diff"], ref["paired"]["ci95"]):
            sys.exit(f"sensitivity.json 의 기준 칸 {key} 쌍대 차이가 decided.json 과 다르다")
    row, tot = [SENS_ROW], {"tool": [0, 0], "notool": [0, 0]}
    def third(lay: str) -> str:
        if c1 is None:
            return ""
        if "sens_A" not in c1:
            return " / —"
        x = c1["sens_A"][lay]
        if x["n"] != t[f"final|{lay}|A"]["notool"]["n"]:
            sys.exit(f"c1.json sens_A 의 {lay} n {x['n']} 이 decided.json 의 no-tool A n 과 다르다")
        return f" / {c1_pct(x)}"

    for lay, _ in LAYERS:
        c = sens[f"{lay}|A"]
        row.append(f"{pct(c['tool']['rate'])} / {pct(c['notool']['rate'])}" + third(lay))
        for arm in tot:
            tot[arm][0] += c[arm]["passed"]
            tot[arm][1] += c[arm]["n"]
    pooled = t["final|ALL|A"]
    if any(tot[arm][1] != pooled[arm]["n"] for arm in tot) or tot["tool"][0] != pooled["tool"]["passed"]:
        sys.exit("민감도 A 줄의 합계가 decided.json 의 A 합계 칸과 맞지 않는다")
    return row + [f"{pct(tot['tool'][0] / tot['tool'][1])} / {pct(tot['notool'][0] / tot['notool'][1])}" + third("ALL")]


def with_sens(a: List[List[str]], d: Dict[str, Any], sv: Dict[str, Any],
              c1: Optional[Dict[str, Any]] = None) -> List[List[str]]:
    i = next(i for i, r in enumerate(a) if r[0] == "A placement")
    return a[:i + 1] + [sens_row(d, sv, c1)] + a[i + 1:]


def diff(p: Dict[str, Any]) -> str:
    """본문 표기: 평균은 부호를 붙이고 구간 끝은 그대로 쓴다(+2.0 [-8.3, 11.9])."""
    lo, hi = (f"{round(100 * x, 1) + 0.0:.1f}" for x in p["ci95"])
    return f"{signed(p.get('mean_diff', p.get('delta')))} [{lo}, {hi}]"


def point_interval(mean: float, bounds: List[float], unit: str = "") -> str:
    lo, hi = bounds
    return f"{mean:+.1f}{unit} [{lo:.1f}, {hi:.1f}]"


def phrases(d: Dict[str, Any], sv: Dict[str, Any], joint: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    """IV-C 층별 구절은 원자료에서, 가중 구절은 공동 재표집 결과에서 가져온다."""
    def by_layer(tab: Dict[str, Any], pre: str) -> str:
        pts = [signed(tab[f"{pre}{lay}|ALL"]["paired"]["mean_diff"]) for lay, _ in LAYERS]
        return ", ".join(pts[:-1]) + ", and " + pts[-1] + " points"

    def weighted(w: Dict[str, Any]) -> str:
        return (f"{point_interval(*w['ALL'])} overall, "
                f"{point_interval(*w['exC'])} excluding C, and {point_interval(*w['A'])} in A")

    def flipped(f: Dict[str, Any]) -> str:
        arms = f["by_arm"]
        if sum(arms.values()) != f["n"] or arms.get("tool", 0) != 0:
            raise SystemExit(f"민감도 채점이 도구 조건 판정을 바꿨거나 합이 맞지 않는다: {f}")
        return f"changes {arms.get('notool', 0)} no-tool verdicts and no tool verdict"
    sens = sv["table_sens"]
    a_lay, b_lay = LAYERS[1][0], LAYERS[2][0]
    expected = {
        "기준 층별 전체 차이": "By layer, the overall difference is " + by_layer(d["table"], "final|"),
        "민감도 A, A 만 빈 층": diff(sens[f"{a_lay}|A"]["paired"]).replace(" [", " points [") + " with only Node A free",
        "민감도 A, B 만 빈 층": diff(sens[f"{b_lay}|A"]["paired"]) + " with only Node B free",
        "민감도 층별 전체 차이": "the overall difference becomes " + by_layer(sens, ""),
        "민감도 C 제외, 한 장만 빈 층": f"{diff(sens[f'{a_lay}|exC']['paired'])} and {diff(sens[f'{b_lay}|exC']['paired'])}",
        "바뀐 판정 수": flipped(sv["flips"]),
    }
    if joint is not None:
        expected["기준 가중 차이"] = "the difference is " + weighted(joint["base"]).replace(" [", " points [", 1)
        expected["민감도 가중 차이"] = "becomes " + weighted(joint["sens"])
    return expected


def c1_phrases(d: Dict[str, Any], c1: Dict[str, Any]) -> Dict[str, str]:
    """IV-C 의 C-1 구절. 재실행 일치 건수는 웨이브 7 스펙의 확정값이다."""
    contrasts = c1["ci"]["c1_minus_notool_task_bootstrap_B10000_seed7"]

    def rate(cat: str, arm: str) -> str:
        key = f"final|ALL|{cat}"
        if arm == "c1":
            return c1_pct(c1["table"][key][arm])
        return pct(d["table"][key][arm]["rate"])

    def contrast(cat: str, unit: str = "") -> str:
        record = contrasts[f"ALL|{cat}"]
        return point_interval(record["mean_diff_pts"], record["ci95_pts"], unit)

    return {
        "pooled": (f"Pooled, C-1 passes {rate('ALL', 'c1')} percent of the trials, against "
                   f"{rate('ALL', 'notool')} percent for the no-tool condition and {rate('ALL', 'tool')} percent for the tool"),
        "C 제외": f"excluding C the rates are {rate('exC', 'c1')}, {rate('exC', 'notool')}, and {rate('exC', 'tool')} percent",
        "no-tool 대비 차이": f"{contrast('ALL', ' points')} overall and {contrast('exC')} excluding C",
        "범주 C": f"rises from {rate('C', 'notool')} to {rate('C', 'c1')} percent ({contrast('C', ' points')})",
        "범주 A": f"A ({contrast('A')})",
        "범주 B": f"rises from {rate('B', 'notool')} to {rate('B', 'c1')} percent ({contrast('B', ' points')})",
        "범주 D·E": f"D and E change by {contrast('D')} and {contrast('E')}",
        "재실행 일치": "agreed with the original experiment in 382 of 416 trials and with the C-1 run in 349 of 416",
    }


def tex(s: str) -> str:
    s = re.sub(r"(\d(?:\.\d)?)e(-?\d+)", lambda m: f"${m.group(1)}\\times 10^{{{m.group(2)}}}$", s)
    return re.sub(r"(?<![\w${])-(?=\d)", "$-$", s)


def tabular(spec: str, head: List[str], rows: List[List[str]]) -> List[str]:
    out = [r"\begin{tabular}{" + spec + "}", r"\toprule", " & ".join(head) + r" \\", r"\midrule"]
    out += [" & ".join(tex(c) for c in r) + r" \\" for r in rows]
    return out + [r"\bottomrule", r"\end{tabular}"]


IFL_HEAD = ["$k$", "Gap", "Stacked, off", "Stacked, on", "Correct, off", "Correct, on", "$p$"]
A_HEAD = ["Category"] + [n for _, n in LAYERS] + ["Pooled"]
B_HEAD = ["Category"] + [n for _, n in LAYERS]


def render(d: Dict[str, Any], s: Dict[str, Any], sv: Dict[str, Any], hashes: Dict[str, str],
           c1: Optional[Dict[str, Any]] = None) -> str:
    m = main_rows(d, c1)
    m["a"] = with_sens(m["a"], d, sv, c1)
    grading = "both conditions scored by the same task grader. Pass rate in percent, tool / no-tool." if c1 is None else (
        r"three conditions scored by the same task grader: tool, no-tool, and no-tool with the submission policy"
        r" stated in the system prompt (C-1, Section~IV-C; post hoc, re-graded by the 2026-10-10 rules)."
        r" Pass rates are in percent, in that order.")
    out = ["% build/make_tables.py 가 만든다. 손으로 고치지 말 것.",
           *[f"% {k} sha256 {v}" for k, v in hashes.items()], "",
           r"\begin{table}[t]", r"\centering", r"\scriptsize",
           r"\caption{Controlled submission-memory test, ten rounds per cell. Stacked is the number of rounds with a"
           r" pile-up (95\% Clopper-Pearson interval). Correct is the number of rounds with correct placement."
           r" The gap is the time between submissions, and $p$ is a two-sided Fisher exact test of stacking,"
           r" submission memory off against on.}",
           r"\label{tab:ifl}", r"\setlength{\tabcolsep}{2pt}",
           *tabular("llccccc", IFL_HEAD, ifl_rows(s)), r"\end{table}", "",
           r"\begin{table*}[t]", r"\centering", r"\footnotesize",
           r"\caption{Symmetric grading: " + grading + r" State questions (E) use the normalized answers of"
           r" Section~III-C. Pooled is the sum over layers by trial count and oversamples the both-free layer."
           r" In the second A row, queueing on a busy type the user named also passes"
           r" (Section~IV-C).}",
           r"\label{tab:main}", r"\setlength{\tabcolsep}{4pt}",
           *tabular("lccccc", A_HEAD, m["a"]), r"\end{table*}", ""]
    return "\n".join(out)


def md_tables(text: str, num: str) -> List[List[List[str]]]:
    """원고에서 '*Table <num>.' 캡션 뒤의 md 표들을 다음 캡션이나 소절 전까지 읽는다."""
    i = text.index(f"*Table {num}.")
    rest = text[i:].split("\n")[1:]
    tables: List[List[List[str]]] = []
    cur: List[List[str]] = []
    for ln in rest:
        if ln.startswith("*Table ") or ln.startswith("#"):
            break
        if ln.startswith("|"):
            if not re.match(r"^\|[-| :]+\|$", ln):
                cur.append([c.strip() for c in ln.strip().strip("|").split("|")])
        elif cur:
            tables.append(cur); cur = []
            if num != MAIN_NUM or len(tables) == 2:
                break
    if cur:
        tables.append(cur)
    return tables


def detex(c: str) -> str:
    """tables.tex 의 칸을 원고 md 표기로 되돌린다(tex() 의 역)."""
    c = re.sub(r"\$(\d(?:\.\d)?)\\times 10\^\{(-?\d+)\}\$", r"\1e\2", c)
    return c.replace("$-$", "-").strip()


def tex_tables() -> Dict[str, List[List[str]]]:
    """build/tables.tex 의 표를 label → 행(머리 포함)으로 읽는다."""
    out: Dict[str, List[List[str]]] = {}
    for m in re.finditer(r"\\begin\{(table\*?)\}(.*?)\\end\{\1\}", TABLES_TEX.read_text(), flags=re.S):
        lab = re.search(r"\\label\{(.*?)\}", m.group(2)).group(1)
        body = re.search(r"\\toprule(.*?)\\bottomrule", m.group(2), flags=re.S).group(1)
        out[lab] = [[detex(c) for c in re.sub(r"\s*\\\\\s*$", "", ln).split(" & ")]
                    for ln in body.strip().split("\n") if ln.strip() and ln.strip() != r"\midrule"]
    return out


def same_cells(name: str, want: List[List[str]], got: List[List[str]]) -> int:
    bad = 0
    for r, (wr, gr) in enumerate(zip(want, got)):
        for c, (wc, gc) in enumerate(zip(wr, gr)):
            if wc.replace("$", "") != gc.replace("$", ""):
                print(f"{name} 행{r} 열{c}: 원고 {gc!r} / 기준 {wc!r}")
                bad += 1
    if len(want) != len(got) or any(len(x) != len(y) for x, y in zip(want, got)):
        print(f"{name}: 행·열 수가 다르다 (원고 {len(got)}행, 기준 {len(want)}행)")
        bad += 1
    return bad


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> Tuple[float, float]:
    """정확(Clopper-Pearson) 구간. 이항 누적분포를 이분법으로 뒤집는다(표준 라이브러리만)."""
    def cdf(x: int, p: float) -> float:
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(x + 1))

    def root(f) -> float:
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
        return (lo + hi) / 2
    low = 0.0 if k == 0 else root(lambda p: alpha / 2 - (1 - cdf(k - 1, p)))
    high = 1.0 if k == n else root(lambda p: cdf(k, p) - alpha / 2)
    return low, high


def share(k: int, n: int) -> str:
    return f"{k} (100%)" if k == n else f"{k} ({100 * k / n:.1f}%)"


def interval(k: int, n: int) -> str:
    lo, hi = clopper_pearson(k, n)
    return f"[{100 * lo:.1f}, {100 * hi:.1f}]"


def audit_rows(text: str) -> List[Dict[str, Any]]:
    rows = []
    for r in md_tables(text, AUDIT_NUM)[0][1:]:
        k1, k2 = (int(re.match(r"(\d+)", r[i]).group(1)) for i in (2, 4))
        rows.append({"label": r[0], "n": int(r[1]), "k1": k1, "k2": k2, "cells": r})
    return rows


def check_audit(text: str) -> int:
    """표 III: 비율·구간을 건수에서 다시 계산하고 합계를 맞춰 본다."""
    rows, bad = audit_rows(text), 0
    for r in rows:
        want = [r["cells"][0], str(r["n"]), share(r["k1"], r["n"]), interval(r["k1"], r["n"]),
                share(r["k2"], r["n"]), interval(r["k2"], r["n"])]
        for c, (w, g) in enumerate(zip(want, r["cells"])):
            if w != g:
                print(f"표 {AUDIT_NUM} 「{r['label']}」 열{c}: 원고 {g!r} / 재계산 {w!r}")
                bad += 1
    by = {r["label"]: r for r in rows}

    def total(name: str, parts: List[Dict[str, Any]], whole: Optional[Dict[str, Any]]) -> int:
        if whole is None or not parts:
            print(f"표 {AUDIT_NUM}: 「{name}」 합계를 볼 줄이 없다")
            return 1
        got = tuple(sum(p[f] for p in parts) for f in ("n", "k1", "k2"))
        if got != (whole["n"], whole["k1"], whole["k2"]):
            print(f"표 {AUDIT_NUM}: 「{name}」 합 {got} 이 {(whole['n'], whole['k1'], whole['k2'])} 와 다르다")
            return 1
        return 0
    # 「— 」로 시작하는 줄은 바로 위 줄의 내역이다.
    parent, kids = None, {}
    for r in rows:
        if r["label"].startswith("— "):
            kids.setdefault(parent["label"], []).append(r)
        else:
            parent = r
    for name, ks in kids.items():
        bad += total(name + " 의 계정별 내역", ks, by[name])
    card, queue, allnat = (by.get(x) for x in ("Natural, card-choosing", "Natural, queue", "Natural, all"))
    bad += total("카드 선택 + 큐 대기 = 자연 결정 전체", [x for x in (card, queue) if x], allnat)
    for r in rows:
        if r["label"].startswith("Reference policy") and card and r["n"] != card["n"]:
            print(f"표 {AUDIT_NUM}: 「{r['label']}」 의 분모 {r['n']} 가 카드 선택 {card['n']} 과 다르다")
            bad += 1
    print(f"표 {AUDIT_NUM}(배치 감사) 재계산: " + ("일치" if not bad else f"불일치 {bad}곳") + f" — {len(rows)}줄")
    return bad


def check_abstract(text: str) -> int:
    """초록의 수치가 표 III·II·VI 과 IV-C 본문에 같은 값으로 있는지 본다."""
    abstract = ABSTRACT.read_text()
    rows = audit_rows(text)
    at = next(i for i, r in enumerate(rows) if r["label"] == "Natural, card-choosing")
    card = rows[at]
    # 운영자 줄은 카드 선택 줄 바로 아래의 내역 줄이다(큐 대기에도 같은 이름의 줄이 있다).
    oper = next(r for r in rows[at + 1:] if r["label"].startswith("— operator"))
    bad, seen = 0, 0

    def need(name: str, pattern: str, ok) -> None:
        nonlocal bad, seen
        m = re.search(pattern, abstract)
        if not m:
            print(f"초록 「{name}」: 초록에서 못 찾음 ({pattern})")
            bad += 1
            return
        seen += 1
        why = ok(m)
        if why:
            print(f"초록 「{name}」: {m.group(0)!r} — {why}")
            bad += 1
    need("상태 일치 51/63", r"(\d+) of (\d+) natural card-choosing decisions",
         lambda m: None if (int(m.group(1)), int(m.group(2))) == (card["k1"], card["n"])
         else f"표 {AUDIT_NUM} 은 {card['k1']}/{card['n']}")
    # 초록의 구간은 같은 초 묶음 부트스트랩 구간이다(합본 2라운드 판정 2). 값은 IV-A 본문에서 읽는다.
    bundle = re.search(r"bundle bootstrap interval (\[\d+\.\d, \d+\.\d\])", text)
    need("묶음 부트스트랩 구간", r"bundle-bootstrap interval (\[\d+\.\d, \d+\.\d\])",
         lambda m: "IV-A 본문에 묶음 부트스트랩 구간이 없다" if not bundle
         else None if m.group(1) == bundle.group(1) else f"IV-A 본문은 {bundle.group(1)}")
    cap = re.search(r"state-view accuracy would be (\d+) of (\d+)", text)
    need("같은 초 순서에 따른 상한", r"up to (\d+) if same-second order",
         lambda m: "IV-A 본문에 상한(… would be N of M)이 없다" if not cap
         else None if (int(m.group(1)), int(cap.group(2))) == (int(cap.group(1)), card["n"])
         else f"IV-A 본문은 {cap.group(1)} of {cap.group(2)}, 표 {AUDIT_NUM} 의 분모는 {card['n']}")
    need("운영자 건수", r"the operator issued (\d+) of the (\d+) \((\d+) free\)",
         lambda m: None if tuple(int(x) for x in m.groups()) == (oper["n"], card["n"], oper["k1"])
         else f"표 {AUDIT_NUM} 운영자 줄은 {oper['n']}건 중 {oper['k1']}건, 분모 {card['n']}")
    need("빈 카드를 지나친 결정 없음", r"none passed over a free card",
         lambda m: None if card["k2"] == card["n"] else f"표 {AUDIT_NUM} no-regret 은 {card['k2']}/{card['n']}")
    need("failover 없음·노드 에이전트 대조 제거", r"No natural card-choosing decision triggered failover, and removing the node-agent cross-check changed no choice",
         lambda m: None if "No natural card-choosing decision involved a failover" in text
         and f"Ledger-only chooses the same card as the tool in all {card['n']} card-choosing decisions" in text
         else "IV-A 기준 정책 문단에 failover 없음 문장이나 ledger-only 전건 일치 문장이 없다")
    need("정책 중립·가드 과제 제외 차이", r"(\d+\.\d) points (\[-?\d+\.\d, -?\d+\.\d\]) under a policy-neutral rule",
         lambda m: None if f"+{m.group(1)} {m.group(2)} excluding C" in text.split("The weighted difference becomes")[-1]
         else "IV-C 민감도 가중 차이 구절(… excluding C)에 같은 값이 없다")
    need("전체 가중 차이", r"the (\d+\.\d) points measured otherwise",
         lambda m: None if f"the difference is +{m.group(1)} points [" in text else "IV-C 기준 가중 차이 구절에 같은 값이 없다")
    tasks = sum(int(r[1]) for r in md_tables(METHOD.read_text(), TASK_NUM)[0][1:])
    need("과제 수", r"(\d+) author-written tasks",
         lambda m: None if int(m.group(1)) == tasks else f"표 {TASK_NUM} 의 과제 수 합은 {tasks}")
    rej = md_tables(text, REJECT_NUM)[0][1:]
    delays = [float(re.match(r"([\d.]+) min", r[2]).group(1)) for r in rej]
    words = {"two": 2, "three": 3, "four": 4, "five": 5}
    need("거부 계정 수와 우회 지연", r"from (\w+) accounts, every account moved to user-pinned submission within ([\d.]+) minutes",
         lambda m: None if words.get(m.group(1)) == len(rej) and float(m.group(2)) == max(delays)
         else f"표 {REJECT_NUM} 은 계정 {len(rej)}개, 최대 지연 {max(delays)}분")
    print("초록 수치 대조: " + ("일치" if not bad else f"불일치 {bad}곳") + f" — {seen}개 항목")
    return bad


def check_real_subset(text: str) -> int:
    """IV-A 의 실제 제출 부분집합(38/50)을 건수에서 다시 계산한다. 건수 자체는 본문(III-B 117 = 104 + 13)에서 온다."""
    card = next(r for r in audit_rows(text) if r["label"] == "Natural, card-choosing")
    m = re.search(r"The (\d+) decisions are (\d+) real submissions and (\d+) natural dry-run previews", text)
    s = re.search(r"free in (\d+) of the (\d+) real submissions \((\d+\.\d) percent, "
                  r"95% Clopper-Pearson interval (\[\d+\.\d, \d+\.\d\])\) and in all (\d+) previews", text)
    if not m or not s:
        print("IV-A 실제 제출 부분집합: 본문에서 문장을 못 찾음")
        return 1
    n, real, prev = (int(x) for x in m.groups())
    k, n2, why = int(s.group(1)), int(s.group(2)), []
    if (n, real + prev) != (card["n"], card["n"]):
        why.append(f"{real} + {prev} 가 표 {AUDIT_NUM} 의 {card['n']} 과 다르다")
    if n2 != real or int(s.group(5)) != prev:
        why.append("부분집합 분모·미리보기 건수가 앞 문장과 다르다")
    if real - k != card["n"] - card["k1"]:
        why.append(f"실패 {real - k}건이 표 {AUDIT_NUM} 의 {card['n'] - card['k1']}건과 다르다")
    if f"{100 * k / n2:.1f}" != s.group(3) or interval(k, n2) != s.group(4):
        why.append(f"재계산 {100 * k / n2:.1f}% {interval(k, n2)}")
    print("IV-A 실제 제출 부분집합 대조: " + ("일치" if not why else "불일치 — " + "; ".join(why)))
    return len(why)


def two_arms(rows: List[List[str]]) -> List[List[str]]:
    """원고 표 V 가 세 팔일 때 C-1 팔을 뗀다(--c1 없이 대조할 때)."""
    if not any(r[0] == TRIALS_C1 for r in rows):
        return rows
    return [["Trials (tool / no-tool)" if r[0] == TRIALS_C1 else r[0]]
            + [re.sub(r"^(\S+ / \S+) / \S+$", r"\1", c) for c in r[1:]] for r in rows]


def check(d: Optional[Dict[str, Any]], s: Optional[Dict[str, Any]], sv: Optional[Dict[str, Any]],
          c1: Optional[Dict[str, Any]] = None) -> int:
    text = RESULTS.read_text()
    got = {IFL_NUM: md_tables(text, IFL_NUM)[0], MAIN_NUM: md_tables(text, MAIN_NUM)[0]}
    bad = 0
    # ① 원고 md 표 IV·V 와 생성 산출물 tables.tex (원자료 없이)
    gen = tex_tables()
    n = same_cells(f"표 {IFL_NUM} 대 tables.tex", gen["tab:ifl"], got[IFL_NUM]) \
        + same_cells(f"표 {MAIN_NUM} 대 tables.tex", gen["tab:main"], got[MAIN_NUM])
    print(f"표 {IFL_NUM}·{MAIN_NUM} 대 build/tables.tex: " + ("일치" if not n else f"불일치 {n}칸"))
    bad += n
    # ② 표 III, ③ 초록 (원자료 없이)
    bad += check_audit(text)
    bad += check_abstract(text)
    bad += check_real_subset(text)
    # ④ 원자료 JSON 대조. 없는 입력에 기대는 부분은 건너뛰고 그렇게 적는다.
    if s is not None:
        n = same_cells(f"표 {IFL_NUM} 대 원자료", [IFL_HEAD] + ifl_rows(s), got[IFL_NUM])
        print(f"표 {IFL_NUM} 대 원자료(--ifl): " + ("일치" if not n else f"불일치 {n}칸"))
        bad += n
    else:
        print(f"건너뜀: 표 {IFL_NUM} 원자료 대조 (--ifl 없음)")
    if d is not None:
        table = got[MAIN_NUM] if c1 is not None else two_arms(got[MAIN_NUM])
        rows = [A_HEAD] + main_rows(d, c1)["a"]
        mine = [r for r in table if r[0] != SENS_ROW]
        if sv is not None:
            rows, mine = [A_HEAD] + with_sens(main_rows(d, c1)["a"], d, sv, c1), table
        n = same_cells(f"표 {MAIN_NUM} 대 원자료", rows, mine)
        print(f"표 {MAIN_NUM} 대 원자료(--decided{', --sens' if sv is not None else ', 민감도 줄 제외'}"
              f"{', --c1' if c1 is not None else ', C-1 팔 제외'}): "
              + ("일치" if not n else f"불일치 {n}칸"))
        bad += n
    else:
        print(f"건너뜀: 표 {MAIN_NUM} 원자료 대조 (--decided 없음)")
    if d is not None and sv is not None:
        # IV-C 본문의 층별·가중 차이 구절이 JSON 과 같은지 본다(기준과 민감도 재채점).
        joint = c1.get("joint_resample") if c1 is not None else None
        expected = phrases(d, sv, joint)
        bad += check_phrases(f"IV-C 구절 {len(expected)}개 대 원자료", expected, text)
        if joint is None:
            print("건너뜀: IV-C 공동 재표집 구절 2개의 원자료 대조 (--c1 joint_resample 없음)")
    else:
        print("건너뜀: IV-C 층별·가중 차이 구절 8개의 원자료 대조 (--decided 와 --sens 가 모두 있어야 한다)")
    if d is not None and c1 is not None and "ci" in c1:
        section = text.split("### C. Controlled Comparison (RQ2)", 1)[1].split("\n### ", 1)[0]
        bad += check_phrases("IV-C C-1 구절 8개 대 원자료", c1_phrases(d, c1), section)
    else:
        print("건너뜀: IV-C C-1 구절 8개의 원자료 대조 (--decided 와 --c1 ci 가 모두 있어야 한다)")
    print("일치" if not bad else f"불일치 {bad}곳")
    return 1 if bad else 0


def check_phrases(label: str, expected: Dict[str, str], text: str) -> int:
    bad = 0
    for name, phrase in expected.items():
        if phrase not in text:
            print(f"IV-C 「{name}」 구절이 없거나 다르다. 생성: {phrase!r}")
            bad += 1
    print(f"{label}: " + ("일치" if not bad else f"불일치 {bad}개"))
    return bad


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--decided", type=Path)
    ap.add_argument("--ifl", type=Path)
    ap.add_argument("--sens", type=Path, help="지정 타입 대기도 통과로 치는 재채점 결과(sensitivity.json)")
    ap.add_argument("--c1", type=Path, help="정책을 시스템 프롬프트에 적은 no-tool 재실행(C-1)의 통과율(c1.json)")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    d, s, sv = (json.loads(p.read_text()) if p else None for p in (a.decided, a.ifl, a.sens))
    c1 = json.loads(a.c1.read_text()) if a.c1 else None
    if a.check:
        sys.exit(check(d, s, sv, c1))
    if d is None or s is None or sv is None:
        ap.error("표를 만들려면 --decided, --ifl, --sens 가 모두 있어야 한다(대조만 하려면 --check)")
    hashes = {f"{p.parent.name}/{p.name}": hashlib.sha256(p.read_bytes()).hexdigest()
              for p in (a.decided, a.ifl, a.sens) + ((a.c1,) if a.c1 else ())}
    out = render(d, s, sv, hashes, c1)
    if a.out:
        a.out.write_text(out)
        print(a.out)
    else:
        print(out)


if __name__ == "__main__":
    main()
