#!/usr/bin/env python3
"""후보 저장소 전체 코드 스캔(스트리밍) — 전수 조사 3단계. 디스크에 풀지 않는다.

codeload.github.com 의 tarball(HEAD)을 스트림으로 읽으며 소스 파일마다 정규식으로 본다:
  mcp_server  MCP 서버 표지(slurm_mcp_triage.MCP_RX 와 같은 식)
  slurm_call  Slurm 명령 호출(같은 SLURM_RX)
  same_file   한 파일 안에 둘 다 있는 파일 수(가장 강한 근거)
tier: both(저장소 안에 둘 다) · mcp_only · slurm_only · neither · too_large(상한 넘어 중단) · error.
both 저장소는 표지가 걸린 줄(파일:줄)을 evidence/ 에 남긴다 — 판독자가 먼저 볼 곳.
메타데이터(README) 필터에 기대지 않는 이유: 독립 목록 44개 중 5개가 README·설명에 Slurm 언급이 없다(2026-10-06 실측).
출력(--out 새 디렉토리): scan.tsv · evidence/<slug>.txt. 이어 받기: --resume(이미 끝난 key 는 건너뜀).
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import tarfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from slurm_mcp_triage import CODE_EXT, MCP_RX, SLURM_RX, HINTS  # noqa: E402

SKIP_DIRS = {"node_modules", ".git", ".venv", "site-packages"}   # build/dist 는 본다 — 소스가 거기만 있는 저장소가 있다(tejasvinu/mcp-slurm)
#: 약한 근거 — 코드 안의 slurm 식별자(submitSlurmJob·optslurm 등). 명령 문자열이 템플릿·래퍼 뒤에 있는 저장소(Slurm-Orbit)를 놓치지 않으려고.
SLURM_WEAK = re.compile(r"slurm", re.I)
MAX_BYTES = 100 * 1024 * 1024        # 압축 스트림 상한 — 넘으면 too_large(저장소 범위 코드 검색으로 따로 확인). 2026-10-06 400→100MB(속도)
MAX_FILE = 2_000_000
UA = {"User-Agent": "slurm-mcp-census/1.0 (research survey)"}


class Capped(io.RawIOBase):
    def __init__(self, raw, cap):
        self.raw, self.cap, self.n = raw, cap, 0

    def readable(self):
        return True

    def readinto(self, b):
        chunk = self.raw.read(len(b))
        self.n += len(chunk)
        if self.n > self.cap:
            raise OverflowError("too_large")
        b[:len(chunk)] = chunk
        return len(chunk)


def scan_repo(key: str) -> dict:
    url = f"https://codeload.github.com/{key}/tar.gz/HEAD"
    rec = {"key": key, "tier": "", "mcp_server": 0, "slurm_call": 0, "slurm_ident": 0, "same_file": 0, "files": 0,
           **{k: 0 for k in HINTS}, "bytes": 0, "error": ""}
    ev: list[str] = []
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                capped = Capped(r, MAX_BYTES)
                with tarfile.open(fileobj=io.BufferedReader(capped, 1 << 20), mode="r|gz") as t:
                    for m in t:
                        if not m.isfile() or m.size > MAX_FILE:
                            continue
                        parts = m.name.split("/")
                        if any(p in SKIP_DIRS for p in parts):
                            continue
                        suf = "." + m.name.rsplit(".", 1)[-1].lower() if "." in parts[-1] else ""
                        if suf not in CODE_EXT and suf not in {".md", ".toml", ".json", ".yaml", ".yml"}:
                            continue
                        f = t.extractfile(m)
                        if f is None:
                            continue
                        text = f.read().decode("utf-8", "replace")
                        rec["files"] += 1
                        is_code = suf in CODE_EXT
                        fm = fs = 0
                        rel = "/".join(parts[1:])
                        for i, line in enumerate(text.splitlines(), 1):
                            hit = []
                            if is_code and MCP_RX.search(line):
                                fm += 1
                                hit.append("MCP")
                            if is_code and SLURM_RX.search(line):
                                fs += 1
                                hit.append("SLURM")
                            elif is_code and SLURM_WEAK.search(line):
                                rec["slurm_ident"] += 1
                                hit.append("slurm_ident")
                            for k, rx in HINTS.items():
                                if rx.search(line):
                                    rec[k] += 1
                                    if is_code:
                                        hit.append(k)
                            if hit and len(ev) < 600 and is_code:
                                ev.append(f"{rel}:{i}: [{','.join(hit)}] {line.strip()[:220]}")
                        rec["mcp_server"] += fm
                        rec["slurm_call"] += fs
                        rec["same_file"] += int(bool(fm and fs))
                rec["bytes"] = capped.n
            break
        except OverflowError:
            rec["tier"], rec["error"] = "too_large", f">{MAX_BYTES // (1 << 20)}MB"
            return rec
        except urllib.error.HTTPError as e:
            rec["tier"], rec["error"] = "error", f"HTTP {e.code}"
            if e.code in (404, 451):
                return rec
            time.sleep(5 * (attempt + 1))
        except Exception as e:  # noqa: BLE001
            rec["tier"], rec["error"] = "error", str(e)[:160]
            time.sleep(5 * (attempt + 1))
    else:
        return rec
    rec["error"] = ""
    slurmish = rec["slurm_call"] or rec["slurm_ident"]
    rec["tier"] = ("both" if rec["mcp_server"] and slurmish else "mcp_only" if rec["mcp_server"]
                   else "slurm_only" if slurmish else "neither")
    rec["_ev"] = ev
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--meta", type=Path, required=True, help="slurm_mcp_meta.py 의 meta.tsv")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    if a.out.exists() and not a.resume:
        print(f"출력이 이미 있다: {a.out}", file=sys.stderr)
        return 4
    (a.out / "evidence").mkdir(parents=True, exist_ok=True)
    keys = [r["key"] for r in csv.DictReader(a.meta.open(), delimiter="\t")]
    if a.limit:
        keys = keys[:a.limit]
    path = a.out / "scan.tsv"
    fields = ["key", "tier", "mcp_server", "slurm_call", "slurm_ident", "same_file", "files", *HINTS, "bytes", "error"]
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
        futs = {ex.submit(scan_repo, k): k for k in todo}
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
