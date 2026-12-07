#!/usr/bin/env python3
"""Slurm 을 MCP 로 노출하는 공개 프로젝트 전수 수집 — 논문 관련 연구 [13] 의 근거(2026-10-06 사용자 「전수 조사 완벽히」).

무엇을: 여러 경로에서 후보 저장소·패키지를 모으고, 어느 경로·질의로 찾았는지와 함께 `candidates.tsv` 로 남긴다.
판정(정말 Slurm MCP 서버인가, 기능 유무)은 이 스크립트가 하지 않는다 — 후보를 빠짐없이 모으는 것까지다.

경로(전부 공개 API, 읽기 전용):
  github_repo   GitHub 저장소 검색(이름·설명·README·토픽) — `gh api search/repositories`
  github_code   GitHub 코드 검색(Slurm 명령 × MCP SDK 표지) — `gh api search/code`, 분당 10회라 6.5초 간격
  mcp_registry  공식 MCP 레지스트리 registry.modelcontextprotocol.io
  npm           registry.npmjs.org 검색
  pypi          PyPI simple 색인 전체 이름에서 slurm 이 든 이름 → 각 패키지 JSON 의 설명·URL 에 mcp 가 있는 것
  gitlab        gitlab.com 프로젝트 검색
  codeberg      codeberg.org 저장소 검색
  huggingface   Hugging Face Spaces 검색
  lists         MCP 서버 목록 README(awesome-mcp-servers 류, modelcontextprotocol/servers)에서 slurm 이 든 줄의 GitHub 링크
  glama/pulsemcp 공개 목록 API(응답이 없으면 실패로 기록하고 넘어간다 — 조용히 0 으로 세지 않는다)

출력(--out 새 디렉토리): candidates.tsv(key·kind·url·sources·first_query), queries.jsonl(질의별 결과 수·오류),
README.md(수집 시각·질의 목록·경로별 건수). 이미 있으면 종료 4.
실행: python3 slurm_mcp_census.py --out <dir>      (gh 로그인 필요, 15~25분)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from collections import OrderedDict
from pathlib import Path

UA = {"User-Agent": "slurm-mcp-census/1.0 (research survey)"}

REPO_QUERIES = [
    "slurm mcp", "slurm mcp in:readme", "slurm model context protocol", "mcp slurm server", "slurm-mcp",
    "mcp-slurm", "sbatch mcp", "squeue mcp", "hpc mcp slurm", "slurm agent mcp", "slurm fastmcp",
    "slurm claude mcp", "hpc mcp server", "hpc cluster mcp", "topic:slurm topic:mcp", "topic:slurm topic:mcp-server",
    "topic:hpc topic:mcp", "topic:hpc topic:mcp-server", "slurm llm agent tool", "slurm job mcp",
]
SLURM_CMDS = ["sbatch", "squeue", "sinfo", "sacct", "scontrol", "scancel"]
MCP_MARKERS = ['FastMCP', '"@mcp.tool"', '"mcp.server"', '"modelcontextprotocol"', 'McpServer', '"mcp-go"',
               '"server.tool("', '"from mcp"']
LIST_READMES = [
    "punkpeye/awesome-mcp-servers", "appcypher/awesome-mcp-servers", "wong2/awesome-mcp-servers",
    "modelcontextprotocol/servers", "TensorBlock/awesome-mcp-servers", "habitoai/awesome-mcp-servers",
    "PipedreamHQ/awesome-mcp-servers", "MobinX/awesome-mcp-list", "YuzeHao2023/Awesome-MCP-Servers",
]


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def gh(path: str, params: dict) -> dict:
    args = ["gh", "api", "-X", "GET", path] + sum((["-f", f"{k}={v}"] for k, v in params.items()), [])
    for attempt in range(4):
        p = subprocess.run(args, capture_output=True, text=True)
        if p.returncode == 0:
            return json.loads(p.stdout)
        if "rate limit" in (p.stderr + p.stdout).lower() or "403" in p.stderr:
            time.sleep(65)
            continue
        raise RuntimeError(p.stderr.strip()[:300])
    raise RuntimeError("rate limit — 4회 재시도 실패")


def http_json(url: str, accept: str | None = None, timeout: int = 60):
    h = dict(UA)
    if accept:
        h["Accept"] = accept
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def http_text(url: str, timeout: int = 60) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


class Census:
    def __init__(self) -> None:
        self.cand: "OrderedDict[str, dict]" = OrderedDict()
        self.log: list[dict] = []

    def add(self, key: str, kind: str, url: str, source: str, query: str) -> None:
        key = key.strip().rstrip("/")
        if not key:
            return
        c = self.cand.setdefault(key.lower(), {"key": key, "kind": kind, "url": url, "sources": set(),
                                                "first_query": f"{source}:{query}"})
        c["sources"].add(source)

    def record(self, source: str, query: str, n: int | None, error: str | None = None) -> None:
        self.log.append({"ts": now(), "source": source, "query": query, "n": n, "error": error})
        print(f"[{source}] {query!r} → {n if error is None else 'ERROR ' + error}", file=sys.stderr)

    # ── GitHub ─────────────────────────────────────────────────────────────
    def github_repos(self) -> None:
        for q in REPO_QUERIES:
            try:
                n = 0
                for page in range(1, 11):
                    d = gh("search/repositories", {"q": q, "per_page": 100, "page": page})
                    items = d.get("items", [])
                    for it in items:
                        self.add(it["full_name"], "github", it["html_url"], "github_repo", q)
                    n += len(items)
                    time.sleep(2.2)
                    if len(items) < 100:
                        break
                self.record("github_repo", q, n)
            except Exception as e:  # noqa: BLE001
                self.record("github_repo", q, None, str(e))

    def github_code(self) -> None:
        for cmd in SLURM_CMDS:
            for mk in MCP_MARKERS:
                q = f"{cmd} {mk}"
                try:
                    n = 0
                    for page in range(1, 11):
                        d = gh("search/code", {"q": q, "per_page": 100, "page": page})
                        items = d.get("items", [])
                        for it in items:
                            r = it["repository"]
                            self.add(r["full_name"], "github", r["html_url"], "github_code", q)
                        n += len(items)
                        time.sleep(6.5)
                        if len(items) < 100:
                            break
                    self.record("github_code", q, n)
                except Exception as e:  # noqa: BLE001
                    self.record("github_code", q, None, str(e))

    # ── 레지스트리·패키지 ─────────────────────────────────────────────────────
    def mcp_registry(self) -> None:
        for q in ("slurm", "hpc", "sbatch", "cluster"):
            try:
                url = "https://registry.modelcontextprotocol.io/v0/servers?" + urllib.parse.urlencode(
                    {"search": q, "limit": 100})
                d = http_json(url)
                n = 0
                for s in d.get("servers", []):
                    srv = s.get("server", s)
                    text = json.dumps(srv).lower()
                    if q != "slurm" and "slurm" not in text and "sbatch" not in text:
                        continue
                    repo = ((srv.get("repository") or {}).get("url") or "")
                    key = repo.replace("https://github.com/", "") if "github.com" in repo else srv.get("name", "")
                    self.add(key, "github" if "github.com" in repo else "registry", repo or srv.get("name", ""),
                             "mcp_registry", q)
                    n += 1
                self.record("mcp_registry", q, n)
            except Exception as e:  # noqa: BLE001
                self.record("mcp_registry", q, None, str(e))

    def npm(self) -> None:
        for q in ("slurm", "slurm mcp", "sbatch", "hpc mcp"):
            try:
                d = http_json("https://registry.npmjs.org/-/v1/search?" + urllib.parse.urlencode({"text": q, "size": 250}))
                n = 0
                for o in d.get("objects", []):
                    pk = o["package"]
                    text = (pk.get("name", "") + " " + (pk.get("description") or "") + " " +
                            " ".join(pk.get("keywords") or [])).lower()
                    if "slurm" not in text and "sbatch" not in text:
                        continue
                    if "mcp" not in text and "model context" not in text:
                        continue
                    repo = ((pk.get("links") or {}).get("repository") or "")
                    key = repo.split("github.com/")[-1].removesuffix(".git") if "github.com" in repo else "npm:" + pk["name"]
                    self.add(key, "github" if "github.com" in repo else "npm", repo or f"https://www.npmjs.com/package/{pk['name']}",
                             "npm", q)
                    n += 1
                self.record("npm", q, n)
            except Exception as e:  # noqa: BLE001
                self.record("npm", q, None, str(e))

    def pypi(self) -> None:
        try:
            idx = http_json("https://pypi.org/simple/", accept="application/vnd.pypi.simple.v1+json", timeout=180)
            names = [p["name"] for p in idx.get("projects", []) if "slurm" in p["name"].lower()]
            self.record("pypi", "simple index names containing 'slurm'", len(names))
        except Exception as e:  # noqa: BLE001
            self.record("pypi", "simple index", None, str(e))
            return
        n = 0
        for name in names:
            try:
                info = http_json(f"https://pypi.org/pypi/{urllib.parse.quote(name)}/json")["info"]
            except Exception as e:  # noqa: BLE001
                self.record("pypi", name, None, str(e))
                continue
            text = " ".join(str(info.get(k) or "") for k in ("name", "summary", "description", "keywords")).lower()
            if "mcp" not in text and "model context protocol" not in text:
                continue
            urls = list((info.get("project_urls") or {}).values()) + [info.get("home_page") or ""]
            gh_url = next((u for u in urls if u and "github.com/" in u), "")
            key = "/".join(gh_url.split("github.com/")[-1].split("/")[:2]) if gh_url else "pypi:" + name
            self.add(key, "github" if gh_url else "pypi", gh_url or f"https://pypi.org/project/{name}/", "pypi", name)
            n += 1
            time.sleep(0.2)
        self.record("pypi", "slurm-named packages mentioning MCP", n)

    def gitlab(self) -> None:
        for q in ("slurm mcp", "slurm-mcp", "mcp slurm", "slurm model context protocol", "hpc mcp"):
            try:
                d = http_json("https://gitlab.com/api/v4/projects?" + urllib.parse.urlencode({"search": q, "per_page": 100}))
                for p in d:
                    self.add("gitlab:" + p["path_with_namespace"], "gitlab", p["web_url"], "gitlab", q)
                self.record("gitlab", q, len(d))
            except Exception as e:  # noqa: BLE001
                self.record("gitlab", q, None, str(e))

    def codeberg(self) -> None:
        for q in ("slurm mcp", "slurm", "mcp hpc"):
            try:
                d = http_json("https://codeberg.org/api/v1/repos/search?" + urllib.parse.urlencode({"q": q, "limit": 50}))
                items = d.get("data", [])
                for r in items:
                    text = (r.get("full_name", "") + " " + (r.get("description") or "")).lower()
                    if q == "slurm" and "mcp" not in text:
                        continue
                    self.add("codeberg:" + r["full_name"], "codeberg", r["html_url"], "codeberg", q)
                self.record("codeberg", q, len(items))
            except Exception as e:  # noqa: BLE001
                self.record("codeberg", q, None, str(e))

    def huggingface(self) -> None:
        for q in ("slurm", "slurm mcp", "hpc mcp"):
            try:
                d = http_json("https://huggingface.co/api/spaces?" + urllib.parse.urlencode({"search": q, "limit": 100}))
                for s in d:
                    self.add("hf:" + s["id"], "huggingface", f"https://huggingface.co/spaces/{s['id']}", "huggingface", q)
                self.record("huggingface", q, len(d))
            except Exception as e:  # noqa: BLE001
                self.record("huggingface", q, None, str(e))

    def lists(self) -> None:
        import re
        rx = re.compile(r"https?://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)")
        for repo in LIST_READMES:
            try:
                d = gh(f"repos/{repo}/readme", {})
                import base64
                text = base64.b64decode(d["content"]).decode("utf-8", "replace")
                n = 0
                for line in text.splitlines():
                    low = line.lower()
                    if "slurm" in low or "sbatch" in low:
                        for m in rx.findall(line):
                            self.add(m.removesuffix(".git"), "github", f"https://github.com/{m}", "lists", repo)
                            n += 1
                self.record("lists", repo, n)
            except Exception as e:  # noqa: BLE001
                self.record("lists", repo, None, str(e))

    def directories(self) -> None:
        targets = [("glama", "https://glama.ai/api/mcp/v1/servers?query=slurm&first=100"),
                   ("pulsemcp", "https://api.pulsemcp.com/v0beta/servers?query=slurm&count_per_page=100")]
        for name, url in targets:
            try:
                d = http_json(url)
                blob = json.dumps(d)
                import re
                found = set(re.findall(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", blob))
                for m in found:
                    self.add(m.removesuffix(".git"), "github", f"https://github.com/{m}", name, "slurm")
                self.record(name, "slurm", len(found))
            except Exception as e:  # noqa: BLE001
                self.record(name, "slurm", None, str(e))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--skip", default="", help="건너뛸 경로(쉼표): github_code 등 — 디버그용")
    a = ap.parse_args()
    if a.out.exists():
        print(f"출력이 이미 있다: {a.out}", file=sys.stderr)
        return 4
    skip = {s.strip() for s in a.skip.split(",") if s.strip()}
    c = Census()
    started = now()
    for name in ("github_repos", "lists", "mcp_registry", "npm", "gitlab", "codeberg", "huggingface", "directories",
                 "pypi", "github_code"):
        if name.replace("github_repos", "github_repo") in skip or name in skip:
            continue
        getattr(c, name)()
    a.out.mkdir(parents=True)
    with (a.out / "candidates.tsv").open("w") as fh:
        fh.write("key\tkind\turl\tsources\tfirst_query\n")
        for v in c.cand.values():
            fh.write(f"{v['key']}\t{v['kind']}\t{v['url']}\t{','.join(sorted(v['sources']))}\t{v['first_query']}\n")
    with (a.out / "queries.jsonl").open("w") as fh:
        for r in c.log:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    errs = [r for r in c.log if r["error"]]
    by_src: dict = {}
    for v in c.cand.values():
        for s in v["sources"]:
            by_src[s] = by_src.get(s, 0) + 1
    (a.out / "README.md").write_text(
        f"# Slurm MCP 후보 수집\n\n시작 {started} · 끝 {now()}\n\n후보 {len(c.cand)}건(중복 제거, 판정 전).\n\n"
        "| 경로 | 후보 수 |\n|---|---|\n" + "".join(f"| {k} | {v} |\n" for k, v in sorted(by_src.items())) +
        f"\n질의 {len(c.log)}건 중 오류 {len(errs)}건(queries.jsonl).\n")
    print(json.dumps({"out": str(a.out), "candidates": len(c.cand), "queries": len(c.log), "errors": len(errs),
                      "by_source": by_src}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
