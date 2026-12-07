#!/usr/bin/env python3
"""큰 후보 저장소(디스크 30MB 초과) 표적 스캔 — 전수 조사 3단계 보조. 저장소 전체를 받지 않는다.

왜: 남은 후보 중 30MB 초과 2,973개의 디스크 합이 1.1TB 라(2026-10-06 GraphQL diskUsage) 전체 tarball 스캔이 불가능하다.
어떻게: Git tree API(`repos/<key>/git/trees/HEAD?recursive=1`)로 파일 목록을 받아, 경로(대소문자 무시)에 `mcp` 또는 `slurm`
이 든 소스 파일만 raw.githubusercontent.com 에서 받아 slurm_mcp_scan 과 같은 정규식으로 본다.
한계(보고서에 그대로 쓴다): MCP 서버 코드가 이름에 mcp 가 없는 파일에만 있고, Slurm 호출도 이름에 mcp·slurm 이 없는 파일에만
있으면 놓친다. tree 가 잘린 저장소(truncated, 10만 항목 초과)는 따로 표시한다.
출력(--out 새 디렉토리): scan_tree.tsv · evidence/<slug>.txt(tier=both). --resume 지원.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from slurm_mcp_triage import CODE_EXT, MCP_RX, SLURM_RX  # noqa: E402
from slurm_mcp_scan import SKIP_DIRS, SLURM_WEAK  # noqa: E402

PATH_RX = re.compile(r"mcp|slurm", re.I)
MAX_FILES = 300
UA = {"User-Agent": "slurm-mcp-census/1.0 (research survey)"}


def tree(key: str) -> dict:
    for attempt in range(4):
        p = subprocess.run(["gh", "api", f"repos/{key}/git/trees/HEAD?recursive=1"], capture_output=True, text=True)
        if p.returncode == 0:
            return json.loads(p.stdout)
        err = (p.stderr + p.stdout)
        if "rate limit" in err.lower():
            time.sleep(120)
            continue
        if "404" in err or "409" in err:          # 없음·빈 저장소
            raise FileNotFoundError(err.strip()[:120])
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(err.strip()[:160])


def raw(key: str, path: str) -> str:
    url = f"https://raw.githubusercontent.com/{key}/HEAD/" + urllib.parse.quote(path)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read(2_000_000).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return ""
            time.sleep(3 * (attempt + 1))
        except Exception:  # noqa: BLE001
            time.sleep(3 * (attempt + 1))
    return ""


def scan_one(key: str) -> dict:
    rec = {"key": key, "tier": "", "n_tree": 0, "n_selected": 0, "truncated": 0, "mcp_server": 0, "slurm_call": 0,
           "slurm_ident": 0, "same_file": 0, "error": ""}
    try:
        t = tree(key)
    except FileNotFoundError as e:
        rec.update(tier="error", error=f"tree: {e}")
        return rec
    except Exception as e:  # noqa: BLE001
        rec.update(tier="error", error=f"tree: {e}")
        return rec
    items = [x for x in t.get("tree", []) if x.get("type") == "blob"]
    rec["n_tree"], rec["truncated"] = len(items), int(bool(t.get("truncated")))
    sel = []
    for x in items:
        path = x["path"]
        parts = path.split("/")
        if any(p in SKIP_DIRS for p in parts):
            continue
        suf = "." + parts[-1].rsplit(".", 1)[-1].lower() if "." in parts[-1] else ""
        if suf in CODE_EXT and PATH_RX.search(path) and (x.get("size") or 0) <= 2_000_000:
            sel.append(path)
    sel.sort(key=lambda p: (not (re.search("mcp", p, re.I) and re.search("slurm", p, re.I)), len(p)))
    sel = sel[:MAX_FILES]
    rec["n_selected"] = len(sel)
    ev: list[str] = []
    with ThreadPoolExecutor(8) as ex:
        texts = dict(zip(sel, ex.map(lambda p: raw(key, p), sel)))
    for path in sel:
        fm = fs = 0
        for i, line in enumerate(texts[path].splitlines(), 1):
            hit = []
            if MCP_RX.search(line):
                fm += 1
                hit.append("MCP")
            if SLURM_RX.search(line):
                fs += 1
                hit.append("SLURM")
            elif SLURM_WEAK.search(line):
                rec["slurm_ident"] += 1
                hit.append("slurm_ident")
            if hit and len(ev) < 400:
                ev.append(f"{path}:{i}: [{','.join(hit)}] {line.strip()[:220]}")
        rec["mcp_server"] += fm
        rec["slurm_call"] += fs
        rec["same_file"] += int(bool(fm and fs))
    slurmish = rec["slurm_call"] or rec["slurm_ident"]
    rec["tier"] = ("both" if rec["mcp_server"] and slurmish else "mcp_only" if rec["mcp_server"]
                   else "slurm_only" if slurmish else "neither")
    rec["_ev"] = ev
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--meta", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    if a.out.exists() and not a.resume:
        print(f"출력이 이미 있다: {a.out}", file=sys.stderr)
        return 4
    (a.out / "evidence").mkdir(parents=True, exist_ok=True)
    keys = [r["key"] for r in csv.DictReader(a.meta.open(), delimiter="\t")]
    path = a.out / "scan_tree.tsv"
    fields = ["key", "tier", "n_tree", "n_selected", "truncated", "mcp_server", "slurm_call", "slurm_ident", "same_file", "error"]
    done = set()
    if a.resume and path.exists():
        done = {r["key"] for r in csv.DictReader(path.open(), delimiter="\t") if r["tier"] not in ("error", "")}
    todo = [k for k in keys if k not in done]
    new = not path.exists()
    fh = path.open("a", newline="")
    w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", extrasaction="ignore")
    if new:
        w.writeheader()
    lock = threading.Lock()
    counts: dict = {}
    t0 = time.time()
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(scan_one, k): k for k in todo}
        for n, fu in enumerate(as_completed(futs), 1):
            rec = fu.result()
            ev = rec.pop("_ev", None)
            with lock:
                w.writerow(rec)
                fh.flush()
                counts[rec["tier"]] = counts.get(rec["tier"], 0) + 1
                if rec["tier"] == "both" and ev:
                    slug = re.sub(r"[^A-Za-z0-9_.-]+", "__", rec["key"])
                    (a.out / "evidence" / f"{slug}.txt").write_text("\n".join(ev) + "\n")
            if n % 100 == 0 or n == len(todo):
                print(f"[{n}/{len(todo)}] {time.time() - t0:.0f}s {counts}", file=sys.stderr)
    fh.close()
    print(json.dumps({"out": str(a.out), "scanned": len(todo), "tiers": counts}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
