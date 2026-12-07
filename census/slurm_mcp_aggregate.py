#!/usr/bin/env python3
"""전수 조사 집계 — 수집·스캔·판독 결과를 합쳐 보고용 수치를 낸다(Slack·논문 [13] 근거).

입력: census(candidates_full.tsv, queries.jsonl), meta(meta.tsv·missing.tsv), scan(scan.tsv), scan_tree(scan_tree.tsv),
reading/result*.tsv(판독, READING_PROTOCOL.md 기준).
출력(stdout JSON + --out 에 summary.json·in_scope.tsv): 경로별 후보 수, 스캔 tier 분포(전체 스캔·표적 스캔 따로),
판독 대상 수와 in_scope 분포, fork_or_copy 를 원본으로 접은 「고유 프로젝트」 수, 기능 a~d 각각 yes/partial/readme_only 저장소 목록.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def tsv(p: Path):
    return list(csv.DictReader(p.open(), delimiter="\t")) if p.exists() else []


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, required=True, help="abx/survey")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    r = a.root
    cand = tsv(r / "census-20261006/candidates_full.tsv")
    queries = [json.loads(l) for l in (r / "census-20261006/queries.jsonl").read_text().splitlines() if l.strip()]
    meta = tsv(r / "meta-20261006/meta.tsv")
    missing = tsv(r / "meta-20261006/missing.tsv")
    scan = tsv(r / "scan-20261006/scan.tsv")
    tree = tsv(r / "scan-tree-20261006/scan_tree.tsv") + tsv(r / "scan-tree-followup-20261006/scan_tree.tsv")
    reading = []
    for p in sorted((r / "reading").glob("result*.tsv")):
        for row in tsv(p):
            row["_batch"] = p.stem
            reading.append(row)
    # 메인 정정(판독 원본은 두고 덮어쓴다 — 사본 판정 등, 근거는 notes)
    for row in tsv(r / "reading" / "overrides.tsv"):
        row["_batch"] = "overrides"
        reading.append(row)

    src = Counter()
    for c in cand:
        for s in c["sources"].split(","):
            src[s] += 1
    # 스캔: 같은 key 가 여러 번(재시도) 있으면 마지막 줄
    last = {}
    for row in scan:
        last[row["key"]] = row
    tree_last = {row["key"]: row for row in tree}
    seen_read = {}
    for row in reading:
        seen_read[row["key"]] = row          # 같은 key 를 두 번 판독했으면 뒤의 것
    rd = list(seen_read.values())
    scope = Counter(x["in_scope"] for x in rd)
    in_scope = [x for x in rd if x["in_scope"] in ("yes", "partial")]
    feats = {}
    for f in ("a_ledger_hw", "b_type_failover", "c_dryrun_reapprove", "d_evaluation"):
        feats[f] = {v: sorted(x["key"] for x in in_scope if x.get(f) == v) for v in ("yes", "partial", "readme_only")}
        feats[f]["counts"] = dict(Counter(x.get(f, "") for x in in_scope))
    # 고유 프로젝트: in_scope yes/partial 중 GitHub fork 표시(is_fork=1)거나 판독이 fork_or_copy 로 원본을 가리킨 것은 뺀다.
    meta_by = {m["key"].lower(): m for m in meta}
    uniq = [x for x in in_scope if meta_by.get(x["key"].lower(), {}).get("is_fork") != "1"]
    yes_only = [x for x in uniq if x["in_scope"] == "yes"]
    def quarter(ts):
        return f"{ts[:4]}Q{(int(ts[5:7]) - 1) // 3 + 1}" if ts and len(ts) >= 7 else "unknown"
    created = Counter(quarter(meta_by.get(x["key"].lower(), {}).get("created", "")) for x in yes_only)
    langs = Counter(meta_by.get(x["key"].lower(), {}).get("lang", "") or "unknown" for x in yes_only)
    stars = sorted(int(meta_by[x["key"].lower()]["stars"] or 0) for x in yes_only if x["key"].lower() in meta_by)
    def pct(v, q):
        return v[min(len(v) - 1, int(q * (len(v) - 1)))] if v else None
    summary = {
        "unique_in_scope_yes_partial": len(uniq), "unique_in_scope_yes": len(yes_only),
        "github_fork_flag_in_scope": len(in_scope) - len(uniq),
        "created_by_quarter_yes": dict(sorted(created.items())),
        "lang_yes": dict(langs.most_common()),
        "stars_yes": {"n": len(stars), "median": pct(stars, 0.5), "p90": pct(stars, 0.9), "max": stars[-1] if stars else None,
                      "ge10": sum(1 for v in stars if v >= 10), "zero": sum(1 for v in stars if v == 0)},
        "candidates_total": len(cand),
        "candidates_by_source": dict(src),
        "queries": len(queries),
        "query_errors": [{"source": q["source"], "query": q["query"], "error": q["error"]} for q in queries
                         if q.get("error") and q["source"] != "pypi"],
        "github_meta_found": len(meta), "github_missing": len(missing),
        "scan_full_tiers": dict(Counter(x["tier"] for x in last.values())),
        "scan_tree_tiers": dict(Counter(x["tier"] for x in tree_last.values())),
        "read_total": len(rd), "in_scope_counts": dict(scope),
        "in_scope_yes_partial": len(in_scope),
        "features": feats,
    }
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    with (a.out / "in_scope.tsv").open("w", newline="") as fh:
        cols = ["key", "in_scope", "a_ledger_hw", "b_type_failover", "c_dryrun_reapprove", "d_evaluation", "evidence", "notes", "_batch"]
        w = csv.DictWriter(fh, fieldnames=cols, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rd, key=lambda x: x["key"].lower()))
    print(json.dumps({k: v for k, v in summary.items() if k != "features"}, ensure_ascii=False, indent=1))
    print(json.dumps({f: v["counts"] for f, v in feats.items()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
