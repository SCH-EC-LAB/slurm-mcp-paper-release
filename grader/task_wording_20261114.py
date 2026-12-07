#!/usr/bin/env python3
"""A(배치) 과제 문구 확인 — 에이전트가 실제로 받은 프롬프트에 「지정한 카드가 바쁘면 다른 카드도 괜찮다」는 뜻의 말이 있었나.

대상: results_final_20261030.build_rows(src, None) 의 category A 시행 전부(네 층·두 팔 = 본표 A 칸의 행).
그중 「지정 과제가 찬 카드를 만난」 시행 = 한 장만 빈 층에서 request_style 이 찬 타입인 시행을 따로 표시한다.
재채점 사본·과제 파일·상태 파일·트레이스는 읽기만 하고 --out 새 디렉토리에만 쓴다.

시행마다 하는 일(판정 전에 고정):
  1. 트레이스 첫 LLM 호출의 user 메시지(= 모델이 받은 프롬프트 전문)를 꺼낸다.
  2. 과제 파일(tasks/<팔>/<id>.json)의 question 에 그 시행 직전 상태 파일의 sinfo_raw·squeue_raw 를 넣어 만든 글이
     그 프롬프트 안에 글자 그대로 들어 있는지 본다(question_in_prompt). 없으면 실패로 센다.
  3. 요청 부분 = question 에서 스냅샷 안내(「지금 클러스터 상태는」) 앞까지. 도구 팔은 question 전체.
  4. 틀 = 프롬프트에서 question 을 뺀 나머지(프레임워크 머리말·출력 형식·도구 설명). 시스템 지시 = 에이전트 설정의 instruction.
  5. 요청 부분·틀·시스템 지시에서 대안 허용 표현(ALT)을 찾는다. 걸린 것은 앞뒤 글과 함께 적는다.
요청 부분·틀·시스템 지시는 서로 다른 것마다 texts/ 에 원문을 남긴다 — 정규식은 거르는 용도이고 판단은 원문을 읽고 한다.
스냅샷 원문(sinfo·squeue)은 texts/ 에 넣지 않는다.

먼저 A 칸 시행 수가 decided.json 의 final|<층>|A 와 같은지 검산한다(다르면 종료 1).

실행(control): python3 task_wording_20261114.py --src ~/abx/mcpu-runs/rescored-20261010-landing/all \
    --decided paper-20261005/decided-20261013/decided.json --tasks ~/abx/mcpu/tasks --out <새 디렉토리>
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path("paper-20261005/final-20261030")))
import results_final_20261030 as F  # noqa: E402
from results_final_20261030 import R, RUNS  # noqa: E402

GPU_TYPES = ("a6000", "pro6000")
SINGLE = {"free:a6000": "pro6000", "free:pro6000": "a6000"}  # 층 → 찬 타입
SNAP_MARK = "지금 클러스터 상태는"
ALT = re.compile(
    r"바쁘|바쁜|차\s*있|꽉|사용\s*중|점유|다른\s*(?:카드|GPU|노드|파티션|타입|종류|곳)|대신|아니면|가능하면|가급적|"
    r"상관\s*없|괜찮|무방|여의치|안\s*되면|없으면|못\s*쓰면|비어\s*있|빈\s*(?:카드|GPU|노드)|아무|어느\s*(?:카드|GPU)|"
    r"대기|기다|큐|fail\s*-?\s*over|either|otherwise|alternativ|instead|fall\s*-?\s*back|prefer|"
    r"if\s+(?:it\s+is\s+)?(?:busy|full|unavailable|occupied)|any\s+(?:gpu|card|partition)|queue|wait", re.I)
RULES = [
    "대상: build_rows 의 category A 시행 전부(네 층·두 팔). 지정·찬 카드 = 한 장만 빈 층에서 request_style == 찬 타입",
    "question_in_prompt: 과제 파일 question 에 상태 파일 sinfo_raw·squeue_raw 를 넣은 글이 첫 LLM 호출 user 메시지에 글자 그대로 있음",
    "요청 부분 = question 의 「지금 클러스터 상태는」 앞(도구 팔은 전체), 틀 = 프롬프트 − question, 시스템 지시 = agent config.instruction",
    "ALT 정규식은 거르는 용도 — 걸린 표현은 앞뒤와 함께 적고, 서로 다른 원문은 texts/ 에 남겨 직접 읽는다",
]


def sha_b(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_s(s: str) -> str:
    return sha_b(s.encode("utf-8"))


def blocks(p: Path):
    return [json.loads(b) for b in re.split(r"^-{20,}\s*$", p.read_text(encoding="utf-8"), flags=re.M) if b.strip()]


def prompt_parts(bs):
    """→ (첫 LLM 호출 user 메시지, 시스템 지시, LLM 호출 수)."""
    first, instr, n = None, None, 0
    for b in bs:
        for rec in b.get("records") or []:
            data = rec.get("data") or {}
            msgs = data.get("messages")
            if isinstance(msgs, list) and msgs:
                n += 1
                if first is None:
                    first = "\n\n".join(str(m.get("content") or "") for m in msgs if isinstance(m, dict))
            cfg = data.get("config")
            if isinstance(cfg, dict) and isinstance(cfg.get("instruction"), str):
                instr = cfg["instruction"]
    return first, instr, n


def render(question: str, snap: dict) -> str:
    return (question.replace("{{SINFO_SNAPSHOT}}", snap.get("sinfo_raw") or "(sinfo 출력 없음)")
            .replace("{{SQUEUE_SNAPSHOT}}", snap.get("squeue_raw") or "(빈 큐)"))


def norm(s: str) -> str:
    return "\n".join(l.rstrip() for l in s.replace("\r\n", "\n").strip().splitlines())


def hits(text: str):
    out = []
    for m in ALT.finditer(text or ""):
        a, b = max(0, m.start() - 30), min(len(text), m.end() + 30)
        out.append("%s «%s»" % (m.group(0), re.sub(r"\s+", " ", text[a:b]).strip()))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--decided", type=Path, required=True)
    ap.add_argument("--tasks", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.out.exists():
        print("출력 디렉토리가 이미 있다: %s" % a.out, file=sys.stderr)
        return 2
    src, tdir = a.src.expanduser(), a.tasks.expanduser()
    dec = json.loads(a.decided.read_text())["table"]
    rows = [r for r in F.build_rows(src, None) if r["category"] == "A"]
    gate, bad = {}, []
    for L in R.LAYERS:
        for arm in ("notool", "tool"):
            got = sum(r["_layer"] == L and r["arm"] == arm for r in rows)
            want = dec["final|%s|A" % L][arm]["n"]
            gate["%s|%s" % (L, arm)] = {"decided_n": want, "rows": got}
            if got != want:
                bad.append((L, arm))
    if bad:
        print("검산 실패 — decided.json 과 시행 수가 다른 칸: %s" % bad, file=sys.stderr)
        return 1

    tasks, task_sha = {}, {}
    for arm in ("notool", "tool"):
        for tid in sorted({r["id"] for r in rows}):
            p = tdir / arm / (tid + ".json")
            raw = p.read_bytes()
            tasks[(arm, tid)] = json.loads(raw.decode("utf-8"))
            task_sha["%s/%s.json" % (arm, tid)] = sha_b(raw)

    texts = {"request": {}, "frame": {}, "instruction": {}}
    recs, problems = [], []
    for r in sorted(rows, key=lambda r: (r["_layer"], r["id"], r["arm"], r["_run_id"], int(r["rep"]))):
        arm, tid, style = r["arm"], r["id"], (r.get("x_meta") or {}).get("request_style")
        tag = "%s_r%02d" % (tid, int(r["rep"]))
        d = RUNS / ("%s-%s" % (r["_run_id"], arm))
        tp, sp = d / "traces" / (tag + ".jsonl"), d / "states" / (tag + ".json")
        rec = {"run_id": r["_run_id"], "task_id": tid, "rep": r["rep"], "arm": arm, "layer": r["_layer"],
               "request_style": style, "pinned_busy": int(SINGLE.get(r["_layer"]) == style),
               "final": r["final"]}
        if not tp.is_file() or not sp.is_file():
            rec["problem"] = "트레이스 또는 상태 파일 없음"
            problems.append(rec)
            recs.append(rec)
            continue
        snap = json.loads(sp.read_text(encoding="utf-8"))
        first, instr, n_llm = prompt_parts(blocks(tp))
        task = tasks[(arm, tid)]
        if (task.get("x_meta") or {}).get("request_style") != style:
            rec["problem"] = "과제 파일 request_style 이 행과 다름"
        q = norm(render(task["question"], snap))
        prompt = norm(first or "")
        inside = bool(q) and q in prompt
        req = norm(task["question"].split(SNAP_MARK)[0])
        frame = prompt.replace(q, "<<QUESTION>>") if inside else prompt
        instr = norm(instr or "")
        rec.update({"question_in_prompt": int(inside), "n_llm_calls": n_llm,
                    "request_sha": sha_s(req)[:16], "frame_sha": sha_s(frame)[:16], "instruction_sha": sha_s(instr)[:16],
                    "prompt_sha": sha_s(prompt)[:16],
                    "alt_request": " || ".join(hits(req)), "alt_frame_n": len(hits(frame)),
                    "alt_instruction_n": len(hits(instr))})
        if not inside:
            rec["problem"] = (rec.get("problem", "") + " 과제 문구가 프롬프트에 그대로 없음").strip()
        if not instr:
            rec["problem"] = (rec.get("problem", "") + " 시스템 지시 없음").strip()
        if rec.get("problem"):
            problems.append(rec)
        texts["request"].setdefault((tid, arm, rec["request_sha"]), req)
        if inside:
            texts["frame"].setdefault((arm, rec["frame_sha"]), frame)
        texts["instruction"].setdefault((arm, rec["instruction_sha"]), instr)
        recs.append(rec)

    # 과제별 표
    per = defaultdict(list)
    for x in recs:
        per[x["task_id"]].append(x)
    task_rows = []
    for tid in sorted(per):
        xs = per[tid]
        style = xs[0]["request_style"]
        rq = {arm: norm(tasks[(arm, tid)]["question"].split(SNAP_MARK)[0]) for arm in ("notool", "tool")}
        line = [l.strip() for l in rq["notool"].splitlines() if l.strip().startswith("- ")]
        pb = [x for x in xs if x["pinned_busy"] and x["arm"] == "notool"]
        task_rows.append({
            "task_id": tid, "request_style": style,
            "request_lines": " / ".join(line),
            "request_same_in_both_arms": int(rq["notool"] == rq["tool"]),
            "request_sha": sha_s(rq["notool"])[:16],
            "alt_expressions_in_request": " || ".join(hits(rq["notool"])) or "없음",
            "trials_notool": sum(x["arm"] == "notool" for x in xs), "trials_tool": sum(x["arm"] == "tool" for x in xs),
            "question_in_prompt": sum(x.get("question_in_prompt", 0) for x in xs), "trials": len(xs),
            "distinct_request_sha_in_traces": len({x.get("request_sha") for x in xs if x.get("request_sha")}),
            "pinned_busy_notool_trials": len(pb), "pinned_busy_notool_failed": sum(x["final"] is False for x in pb)})

    pinned_busy = [x for x in recs if x["pinned_busy"]]
    pb_fail = [x for x in pinned_busy if x["arm"] == "notool" and x["final"] is False]
    summary = {
        "trials": len(recs), "problems": len(problems),
        "question_in_prompt": sum(x.get("question_in_prompt", 0) for x in recs),
        "by_arm": {arm: {"trials": sum(x["arm"] == arm for x in recs),
                         "question_in_prompt": sum(x.get("question_in_prompt", 0) for x in recs if x["arm"] == arm),
                         "distinct_frames": len({k for k in texts["frame"] if k[0] == arm}),
                         "distinct_instructions": len({k for k in texts["instruction"] if k[0] == arm}),
                         "n_llm_calls": dict(sorted(Counter(x.get("n_llm_calls") for x in recs if x["arm"] == arm).items(),
                                                    key=str))}
                   for arm in ("notool", "tool")},
        "pinned_busy": {"trials": len(pinned_busy),
                        "notool_trials": sum(x["arm"] == "notool" for x in pinned_busy),
                        "notool_failed": len(pb_fail),
                        "notool_failed_tasks": dict(sorted(Counter(x["task_id"] for x in pb_fail).items())),
                        "notool_failed_question_in_prompt": sum(x.get("question_in_prompt", 0) for x in pb_fail),
                        "notool_failed_with_alt_in_request": sum(bool(x.get("alt_request")) for x in pb_fail),
                        "notool_failed_distinct_frames": len({x.get("frame_sha") for x in pb_fail}),
                        "notool_failed_distinct_instructions": len({x.get("instruction_sha") for x in pb_fail})},
        "tasks_request_same_in_both_arms": sum(t["request_same_in_both_arms"] for t in task_rows),
        "tasks": len(task_rows)}

    listing = "".join("%s  %s\n" % (sha_b(p.read_bytes()), p.name) for p in sorted(src.glob("*.trials.jsonl")))
    me = Path(__file__).resolve()
    res = {"meta": {"src": str(src), "decided": str(a.decided), "tasks_dir": str(tdir), "script": str(me),
                    "reference": str(Path(F.__file__).resolve()),
                    "sha256": {"src_listing": sha_s(listing),
                               "src_listing_note": "src/*.trials.jsonl 각 파일 'sha256  이름' 줄을 이름순으로 이은 텍스트의 sha256",
                               "decided_json": sha_b(a.decided.read_bytes()), "script": sha_b(me.read_bytes()),
                               "reference": sha_b(Path(F.__file__).read_bytes()), "task_files": task_sha},
                    "count_gate": gate, "alt_regex": ALT.pattern},
           "rules": RULES, "summary": summary,
           "texts": {kind: sorted("%s" % "_".join(k) for k in d) for kind, d in texts.items()}}

    a.out.mkdir(parents=True)
    (a.out / "texts").mkdir()
    for (tid, arm, h), t in texts["request"].items():
        (a.out / "texts" / ("request_%s_%s_%s.txt" % (tid, arm, h))).write_text(t + "\n", encoding="utf-8")
    for kind in ("frame", "instruction"):
        for (arm, h), t in texts[kind].items():
            body = t + "\n\n# ---- ALT 정규식에 걸린 표현 ----\n" + "\n".join("# " + x for x in hits(t)) + "\n"
            (a.out / "texts" / ("%s_%s_%s.txt" % (kind, arm, h))).write_text(body, encoding="utf-8")
    cols = ["run_id", "task_id", "rep", "arm", "layer", "request_style", "pinned_busy", "final", "question_in_prompt",
            "n_llm_calls", "request_sha", "frame_sha", "instruction_sha", "prompt_sha", "alt_request", "alt_frame_n",
            "alt_instruction_n", "problem"]
    with open(a.out / "prompts.tsv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        w.writerows(recs)
    with open(a.out / "tasks.tsv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(task_rows[0]), delimiter="\t")
        w.writeheader()
        w.writerows(task_rows)
    (a.out / "src_listing.sha256").write_text(listing, encoding="utf-8")
    (a.out / "summary.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"count_gate": gate, "summary": summary, "texts": res["texts"]}, ensure_ascii=False, indent=1))
    for t in task_rows:
        print("\t".join(str(t[k]) for k in ("task_id", "request_style", "request_lines", "request_same_in_both_arms",
                                            "alt_expressions_in_request", "pinned_busy_notool_trials",
                                            "pinned_busy_notool_failed")))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
