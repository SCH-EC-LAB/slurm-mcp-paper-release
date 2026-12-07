#!/usr/bin/env python3
"""Slurm MCP 후보 1차 판별 — 저장소를 받아 「MCP 서버 코드」와 「Slurm 명령 호출」이 실제로 함께 있는지 기계적으로 본다.

입력: slurm_mcp_census.py 의 candidates.tsv. GitHub 후보는 tarball 을 받아(`gh api repos/X/tarball`) 압축을 풀고,
GitLab·Codeberg·HF 후보는 저장소 압축 파일 URL 을 받는다. npm/pypi 전용 후보(저장소 링크 없음)는 패키지 tarball 을 받는다.

판별(문자열 근거, 판정의 최종이 아니다 — 최종은 사람이/에이전트가 코드를 읽어 정한다):
  mcp_server   MCP SDK 서버 표지(FastMCP, @mcp.tool, mcp.server, McpServer, @modelcontextprotocol/sdk 의 server,
               mark3labs/mcp-go 의 server, rmcp, mcp_server 등)가 소스 파일에 있다
  slurm_call   Slurm 명령(sbatch·squeue·sinfo·sacct·scontrol·scancel·srun·salloc) 또는 slurmrestd/pyslurm 호출이 소스에 있다
  tier         both = 둘 다(정밀 판독 대상) · mcp_only · slurm_only · neither · fetch_error
  hint_a..d    기능 단서 줄 수(장부↔하드웨어·타입 failover·dry-run 확인·평가) — 판독 우선순위용
출력(--out): triage.tsv(후보마다 한 줄), evidence/<slug>.txt(표지가 걸린 파일:줄 원문, 판독자가 먼저 볼 곳).
tier=both 인 저장소는 --keep 아래에 풀린 채로 남기고 나머지는 지운다(디스크).
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

SRC_EXT = {".py", ".ts", ".js", ".mjs", ".cjs", ".go", ".rs", ".java", ".kt", ".rb", ".sh", ".jl", ".cs", ".php",
           ".toml", ".json", ".yaml", ".yml", ".md", ".rst", ".txt", ".cfg", ".ini"}
CODE_EXT = {".py", ".ts", ".js", ".mjs", ".cjs", ".go", ".rs", ".java", ".kt", ".rb", ".sh", ".jl", ".cs", ".php"}
#: MCP 서버 표지 — 언어·프레임워크별. 대소문자 무시(mcp-framework 의 MCPServer, 2026-10-06 tejasvinu/mcp-slurm).
MCP_RX = re.compile(r"fastmcp|@mcp\.tool|\bmcp\.server\b|from mcp\b|import mcp\b|mcpserver|mcptool|mcp-framework|"
                    r"@modelcontextprotocol/sdk|modelcontextprotocol|mark3labs/mcp-go|mcp-golang|\brmcp\b|mcp_server|"
                    r"server\.tool\(|registerTool\(|setRequestHandler\(\s*(CallTool|ListTools)RequestSchema|spring-ai-mcp|"
                    r"\bmcp\.tool\b|@tool\(|tools/call|tools/list|"
                    # SDK 없이 JSON-RPC 를 직접 구현한 MCP(FastAPI /mcp 경로 등, IIT CS550 과제 계열 — 2026-10-06 glama 대조로 발견)
                    r"[\"']/mcp[\"']|mcp_handlers|handle_list_tools|handle_call_tool|list_tools\(|call_tool\(", re.I | re.M)
SLURM_RX = re.compile(r"\b(sbatch|squeue|sinfo|sacct|scontrol|scancel|srun|salloc|sprio|sshare)\b|slurmrestd|pyslurm|"
                      r"/slurm/v0\.0\.\d+", re.I)
HINTS = {
    "hint_a": re.compile(r"nvidia-smi|nvml|pynvml|dcgm|GresUsed|gres_used|AllocTRES.*gpu", re.I),
    "hint_b": re.compile(r"fail ?over|fall ?back|next (candidate|target|partition|gpu)|alternative (gpu|partition)", re.I),
    "hint_c": re.compile(r"dry[_ -]?run|--test-only|confirm|approval|approve|plan_id|preview", re.I),
    "hint_d": re.compile(r"benchmark|evaluation|we evaluate|success rate|accuracy|ablation|n ?= ?\d+", re.I),
}
UA = {"User-Agent": "slurm-mcp-triage/1.0"}


def slug(key: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "__", key)


def fetch(row: dict, dest: Path) -> None:
    key, kind, url = row["key"], row["kind"], row["url"]
    dest.mkdir(parents=True, exist_ok=True)
    if kind == "github":
        p = subprocess.run(["gh", "api", f"repos/{key}/tarball"], capture_output=True)
        if p.returncode != 0:
            raise RuntimeError(p.stderr.decode(errors="replace")[:200])
        with tarfile.open(fileobj=io.BytesIO(p.stdout), mode="r:gz") as t:
            t.extractall(dest, filter="data") if sys.version_info >= (3, 12) else t.extractall(dest)  # noqa: S202
        return
    if kind == "gitlab":
        path = key.split(":", 1)[1]
        z = f"https://gitlab.com/{path}/-/archive/HEAD/{path.split('/')[-1]}-HEAD.zip"
    elif kind == "codeberg":
        path = key.split(":", 1)[1]
        z = f"https://codeberg.org/{path}/archive/HEAD.zip"
    elif kind == "huggingface":
        raise RuntimeError("HF Space — 판독자가 웹에서 직접 본다")
    else:
        raise RuntimeError(f"저장소 없는 후보({kind}) — 판독자가 패키지 페이지에서 직접 본다")
    with urllib.request.urlopen(urllib.request.Request(z, headers=UA), timeout=120) as r:
        with zipfile.ZipFile(io.BytesIO(r.read())) as zf:
            zf.extractall(dest)


def scan(root: Path) -> dict:
    out = {"mcp_server": 0, "slurm_call": 0, **{k: 0 for k in HINTS}, "files": 0}
    ev: list[str] = []
    for f in root.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in SRC_EXT or f.stat().st_size > 2_000_000:
            continue
        if any(part in {"node_modules", ".git", "dist", "build", "vendor", ".venv"} for part in f.parts):
            continue
        out["files"] += 1
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = f.relative_to(root)
        is_code = f.suffix.lower() in CODE_EXT
        for i, line in enumerate(text.splitlines(), 1):
            hit = []
            if is_code and MCP_RX.search(line):
                out["mcp_server"] += 1
                hit.append("MCP")
            if is_code and SLURM_RX.search(line):
                out["slurm_call"] += 1
                hit.append("SLURM")
            for k, rx in HINTS.items():
                if rx.search(line):
                    out[k] += 1
                    hit.append(k)
            if hit and len(ev) < 400:
                ev.append(f"{rel}:{i}: [{','.join(hit)}] {line.strip()[:200]}")
    out["evidence"] = ev
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--candidates", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--keep", type=Path, required=True, help="tier=both 저장소를 풀어 둘 디렉토리")
    a = ap.parse_args()
    if a.out.exists():
        print(f"출력이 이미 있다: {a.out}", file=sys.stderr)
        return 4
    (a.out / "evidence").mkdir(parents=True)
    a.keep.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(a.candidates.open(), delimiter="\t"))
    fields = ["key", "kind", "url", "sources", "tier", "mcp_server", "slurm_call", "hint_a", "hint_b", "hint_c",
              "hint_d", "files", "error"]
    with (a.out / "triage.tsv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t")
        w.writeheader()
        for n, row in enumerate(rows, 1):
            dest = a.keep / slug(row["key"])
            rec = {k: row.get(k, "") for k in ("key", "kind", "url", "sources")}
            try:
                if dest.exists():
                    shutil.rmtree(dest)
                fetch(row, dest)
                s = scan(dest)
                tier = ("both" if s["mcp_server"] and s["slurm_call"] else "mcp_only" if s["mcp_server"]
                        else "slurm_only" if s["slurm_call"] else "neither")
                rec.update({k: s[k] for k in ("mcp_server", "slurm_call", "hint_a", "hint_b", "hint_c", "hint_d", "files")})
                rec.update(tier=tier, error="")
                (a.out / "evidence" / f"{slug(row['key'])}.txt").write_text("\n".join(s["evidence"]) + "\n")
                if tier != "both":
                    shutil.rmtree(dest, ignore_errors=True)
            except Exception as e:  # noqa: BLE001
                rec.update(tier="fetch_error", error=str(e)[:200])
                shutil.rmtree(dest, ignore_errors=True)
            w.writerow(rec)
            fh.flush()
            print(f"[{n}/{len(rows)}] {row['key']} → {rec['tier']}", file=sys.stderr)
    counts: dict = {}
    for r in csv.DictReader((a.out / "triage.tsv").open(), delimiter="\t"):
        counts[r["tier"]] = counts.get(r["tier"], 0) + 1
    print(json.dumps({"out": str(a.out), "tiers": counts}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
