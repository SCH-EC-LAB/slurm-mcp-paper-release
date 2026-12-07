#!/usr/bin/env python3
"""Sourcegraph 공개 인스턴스 정확 일치 검색(익명) — 스트림 API 결과에서 저장소 이름을 모은다. 읽기 전용."""
import json, sys, urllib.parse, urllib.request
def run(q, timeout=600):
    url = "https://sourcegraph.com/.api/search/stream?" + urllib.parse.urlencode({"q": q})
    req = urllib.request.Request(url, headers={"Accept": "text/event-stream", "User-Agent": "slurm-mcp-census/1.0"})
    repos, done, ev, alerts = {}, None, None, []
    with urllib.request.urlopen(req, timeout=timeout) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").rstrip("\n")
            if line.startswith("event:"):
                ev = line[6:].strip()
            elif line.startswith("data:"):
                d = json.loads(line[5:])
                if ev == "matches":
                    for m in d:
                        name = m.get("repository")
                        if name:
                            repos.setdefault(name, {"stars": m.get("repoStars"), "fork": m.get("fork"), "archived": m.get("archived")})
                elif ev == "progress":
                    done = d
                elif ev == "alert":
                    alerts.append(d)
    return repos, done, alerts
if __name__ == "__main__":
    repos, done, alerts = run(sys.argv[1])
    print(json.dumps({"query": sys.argv[1], "n": len(repos), "progress": done, "alerts": alerts, "repos": repos}, ensure_ascii=False))
