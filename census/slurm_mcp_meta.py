#!/usr/bin/env python3
"""후보 GitHub 저장소 메타데이터 일괄 수집(GraphQL) + Slurm 언급 거르기 — 전수 조사 2단계.

입력: candidates_full.tsv(slurm_mcp_census_split.py). GitHub 후보만 40개씩 묶어 GraphQL 로 이름·설명·토픽·fork·원본·
보관·별·생성/최근 push·주 언어·README 본문(README.md·readme.md·README.rst·README 중 있는 것)을 받는다.
거르기: 이름·설명·토픽·README 중 하나라도 SLURM_RX(slurm·sbatch·squeue·sinfo·sacct·scontrol·scancel·salloc) 가
있으면 slurm_mention=1. MCP 언급(MCP_RX)도 같이 표시한다(판정이 아니라 판독 순서용).
출력(--out 새 디렉토리): meta.tsv(후보마다 한 줄, README 는 앞 300자만), missing.tsv(GraphQL 이 못 찾은 저장소 —
삭제·비공개·이름 바뀜). 판정은 하지 않는다.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import time
from pathlib import Path

SLURM_RX = re.compile(r"slurm|\bsbatch\b|\bsqueue\b|\bsinfo\b|\bsacct\b|\bscontrol\b|\bscancel\b|\bsalloc\b", re.I)
MCP_RX = re.compile(r"\bmcp\b|model context protocol|modelcontextprotocol|fastmcp", re.I)
BATCH = 40
FIELDS = """nameWithOwner description isFork isArchived stargazerCount createdAt pushedAt
parent { nameWithOwner } primaryLanguage { name } repositoryTopics(first: 20) { nodes { topic { name } } }
r1: object(expression: "HEAD:README.md") { ... on Blob { text } }
r2: object(expression: "HEAD:readme.md") { ... on Blob { text } }
r3: object(expression: "HEAD:README.rst") { ... on Blob { text } }
r4: object(expression: "HEAD:README") { ... on Blob { text } }"""


def graphql(query: str) -> dict:
    for attempt in range(6):
        p = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}"], capture_output=True, text=True)
        out = p.stdout or "{}"
        try:
            d = json.loads(out)
        except ValueError:
            d = {}
        if p.returncode == 0 or d.get("data"):
            return d
        if "rate limit" in (p.stderr + out).lower():
            time.sleep(90)
            continue
        time.sleep(5 * (attempt + 1))
    raise RuntimeError((p.stderr or out)[:300])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--candidates", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.out.exists():
        print(f"출력이 이미 있다: {a.out}", file=sys.stderr)
        return 4
    rows = [r for r in csv.DictReader(a.candidates.open(), delimiter="\t") if r["kind"] == "github"]
    a.out.mkdir(parents=True)
    fields = ["key", "sources", "found", "slurm_mention", "mcp_mention", "where", "is_fork", "parent", "archived",
              "stars", "created", "pushed", "lang", "topics", "description", "readme_head"]
    meta = (a.out / "meta.tsv").open("w", newline="")
    w = csv.DictWriter(meta, fieldnames=fields, delimiter="\t")
    w.writeheader()
    miss = (a.out / "missing.tsv").open("w")
    miss.write("key\tsources\n")
    n_found = n_slurm = 0
    for i in range(0, len(rows), BATCH):
        chunk = rows[i:i + BATCH]
        parts = []
        for j, r in enumerate(chunk):
            owner, _, name = r["key"].partition("/")
            parts.append(f'q{j}: repository(owner: {json.dumps(owner)}, name: {json.dumps(name)}) {{ {FIELDS} }}')
        d = graphql("query { " + " ".join(parts) + " }")
        data = d.get("data") or {}
        for j, r in enumerate(chunk):
            node = data.get(f"q{j}")
            if not node:
                miss.write(f"{r['key']}\t{r['sources']}\n")
                continue
            n_found += 1
            readme = next((((node.get(k) or {}).get("text")) for k in ("r1", "r2", "r3", "r4") if (node.get(k) or {}).get("text")), "") or ""
            topics = [t["topic"]["name"] for t in (node.get("repositoryTopics") or {}).get("nodes", [])]
            desc = node.get("description") or ""
            where = [k for k, txt in (("name", node["nameWithOwner"]), ("description", desc), ("topics", " ".join(topics)),
                                      ("readme", readme)) if SLURM_RX.search(txt)]
            sm = int(bool(where))
            n_slurm += sm
            mm = int(bool(MCP_RX.search(" ".join([node["nameWithOwner"], desc, " ".join(topics), readme]))))
            w.writerow({"key": node["nameWithOwner"], "sources": r["sources"], "found": 1, "slurm_mention": sm,
                        "mcp_mention": mm, "where": ",".join(where), "is_fork": int(node.get("isFork") or 0),
                        "parent": (node.get("parent") or {}).get("nameWithOwner", ""), "archived": int(node.get("isArchived") or 0),
                        "stars": node.get("stargazerCount"), "created": node.get("createdAt"), "pushed": node.get("pushedAt"),
                        "lang": (node.get("primaryLanguage") or {}).get("name", ""), "topics": ",".join(topics),
                        "description": desc.replace("\t", " ").replace("\n", " ")[:300],
                        "readme_head": readme[:300].replace("\t", " ").replace("\n", " ")})
        meta.flush()
        miss.flush()
        print(f"[{min(i + BATCH, len(rows))}/{len(rows)}] found={n_found} slurm={n_slurm}", file=sys.stderr)
        time.sleep(0.5)
    meta.close()
    miss.close()
    print(json.dumps({"out": str(a.out), "github_candidates": len(rows), "found": n_found, "slurm_mention": n_slurm},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
