#!/usr/bin/env python3
"""수집 보완 — GitHub 검색이 한 질의당 1,000건까지만 돌려주는 상한을 생성일 구간 분할로 피한다.

slurm_mcp_census.py 의 queries.jsonl 에서 결과가 1,000건(상한)인 github_repo 질의를 찾고, 같은 질의에
`created:<a>..<b>` 를 붙여 구간마다 total_count < 1,000 이 될 때까지 반으로 나눠 전부 받는다.
github_code 는 생성일 한정자가 없어 `size:` 구간으로 나눈다(파일 크기, 바이트).
원래 candidates.tsv 는 두고, 합친 결과를 candidates_full.tsv 로 새로 쓴다. split_queries.jsonl 에 구간별 건수.
실행: python3 slurm_mcp_census_split.py --census <census 출력 디렉토리>
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import subprocess
import sys
import time
from pathlib import Path

CAP = 1000


def gh(path: str, params: dict) -> dict:
    args = ["gh", "api", "-X", "GET", path] + sum((["-f", f"{k}={v}"] for k, v in params.items()), [])
    for _ in range(5):
        p = subprocess.run(args, capture_output=True, text=True)
        if p.returncode == 0:
            return json.loads(p.stdout)
        time.sleep(65)
    raise RuntimeError(p.stderr.strip()[:300])


def total(endpoint: str, q: str, pause: float) -> int:
    d = gh(endpoint, {"q": q, "per_page": 1})
    time.sleep(pause)
    return int(d.get("total_count", 0))


def fetch_all(endpoint: str, q: str, pause: float) -> list[str]:
    out = []
    for page in range(1, 11):
        d = gh(endpoint, {"q": q, "per_page": 100, "page": page})
        items = d.get("items", [])
        out += [(it.get("full_name") or it["repository"]["full_name"]) for it in items]
        time.sleep(pause)
        if len(items) < 100:
            break
    return out


def split_dates(endpoint, base, a: dt.date, b: dt.date, log, pause):
    q = f"{base} created:{a.isoformat()}..{b.isoformat()}"
    n = total(endpoint, q, pause)
    if n < CAP or a >= b:
        got = fetch_all(endpoint, q, pause) if n else []
        log.append({"query": q, "total": n, "fetched": len(got)})
        print(f"{q} → {n}/{len(got)}", file=sys.stderr)
        return got
    mid = a + (b - a) / 2
    return split_dates(endpoint, base, a, mid, log, pause) + split_dates(endpoint, base, mid + dt.timedelta(days=1), b, log, pause)


def split_sizes(endpoint, base, lo: int, hi: int, log, pause):
    q = f"{base} size:{lo}..{hi}"
    n = total(endpoint, q, pause)
    if n < CAP or hi - lo <= 1:
        got = fetch_all(endpoint, q, pause) if n else []
        log.append({"query": q, "total": n, "fetched": len(got)})
        print(f"{q} → {n}/{len(got)}", file=sys.stderr)
        return got
    mid = (lo + hi) // 2
    return split_sizes(endpoint, base, lo, mid, log, pause) + split_sizes(endpoint, base, mid + 1, hi, log, pause)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--census", type=Path, required=True)
    ap.add_argument("--sources", default="github_repo",
                    help="쪼갤 경로(쉼표). 기본 github_repo — REST 코드 검색은 정확 일치가 아니라(scontrol McpServer 13,004건 중 "
                         "상위 표본에 scontrol 없음, 2026-10-06 실측) 쪼개도 잡음만 는다")
    a = ap.parse_args()
    want = {x.strip() for x in a.sources.split(",") if x.strip()}
    out = a.census / "candidates_full.tsv"
    if out.exists():
        print(f"이미 있다: {out}", file=sys.stderr)
        return 4
    capped = [json.loads(l) for l in (a.census / "queries.jsonl").read_text().splitlines()
              if l.strip() and json.loads(l).get("n") == CAP]
    rows = list(csv.DictReader((a.census / "candidates.tsv").open(), delimiter="\t"))
    seen = {r["key"].lower() for r in rows}
    log: list = []
    added = 0
    for c in capped:
        if c["source"] not in want:
            continue
        if c["source"] == "github_repo":
            keys = split_dates("search/repositories", c["query"], dt.date(2008, 1, 1), dt.date.today(), log, 2.2)
        elif c["source"] == "github_code":
            keys = split_sizes("search/code", c["query"], 0, 2_000_000, log, 6.5)
        else:
            continue
        for k in keys:
            if k.lower() not in seen:
                seen.add(k.lower())
                rows.append({"key": k, "kind": "github", "url": f"https://github.com/{k}",
                             "sources": c["source"] + "_split", "first_query": f"split:{c['query']}"})
                added += 1
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["key", "kind", "url", "sources", "first_query"], delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    with (a.census / "split_queries.jsonl").open("w") as fh:
        for r in log:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps({"capped_queries": len(capped), "added": added, "total": len(rows)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
