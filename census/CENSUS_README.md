# Slurm MCP 공개 프로젝트 전수 조사 (2026-10-06)

논문 참고문헌 [9]의 근거. 코드는 이 폴더의 `slurm_mcp_*.py`·`sg_query.py` 다. 공개본에 넣은 것과 뺀 것은 `README.md` 에 있다.

## 무엇을 셌나
「MCP 서버를 구현하고, 그 도구 중 하나 이상이 Slurm 을 조회·조작하는」 공개 프로젝트. 판정 기준은 `READING_PROTOCOL.md`.

## 수집 (2026-10-06 00:30~01:28, 질의 105개 — `queries.jsonl`)
- GitHub 저장소 검색 20질의(이름·설명·README·토픽). 1,000건 상한에 걸린 `slurm mcp in:readme`(1,128건)는 생성일 구간으로 나눠 전부 받음.
- GitHub 코드 검색 48질의(Slurm 명령 6종 × MCP 표지 8종). REST 코드 검색은 정확 일치가 아니다(`scontrol McpServer` 13,004건 상위 표본에 scontrol 없음) — 후보를 넓게 모으는 데만 쓰고 판정은 코드 스캔으로 했다.
- 공식 MCP 레지스트리, npm, PyPI(이름에 slurm 이 든 패키지 전체의 설명), GitLab, Codeberg, Hugging Face Spaces, MCP 목록 README 9개.
- 실패: glama API 401·pulsemcp 410 → glama 웹 검색(slurm) 21개로 대조. 코드 질의 1개(504)는 다시 받음.
- 후보 11,441개(GitHub 11,433 중 11,430 메타 확인, 3개 삭제·비공개 + GitHub 밖 8).

## 걸러내기 — 코드 스캔
README·설명 언급 필터는 쓰지 않았다(독립 목록 44개 중 5개가 README 에 Slurm 언급 없음).
- 디스크 30MB 이하 8,351개: 저장소 전체 코드 정규식 스캔(MCP 서버 표지 × Slurm 명령·식별자).
- 30MB 초과 3,079개: 파일 목록에서 경로에 mcp·slurm 이 든 소스 파일만 받아 스캔. 한계: MCP 코드와 Slurm 호출이 모두 그런 이름이 아닌 파일에만 있으면 놓친다. 한쪽만 나온 것 중 README 에 Slurm 언급이 있는 6개는 판독에 넣었다.
- 「MCP 표지와 Slurm 근거가 같은 저장소」 → 판독 대상.

## 판독 — 1,080개
코드를 직접 받아 READING_PROTOCOL 대로 판정, 기능은 파일:줄 근거가 있어야 인정(README 주장만이면 readme_only). 결과는 `in_scope.tsv`(저장소마다 판정·근거·메모). 메인 정정은 `overrides`(사본 판정 2건).

## 재현율 확인
- 다른 방법으로 먼저 찾은 독립 목록 44개: 전부 후보에 있음, 코드가 있는 43개 전부 스캔에서 걸림.
- glama 의 slurm 검색 21개: 20개 후보에 있음, 1개(tamohannes/clausius)는 현재 404 라 확인 불가.
- 이 대조로 판별 규칙을 보강했다(mcp-framework 의 MCPServer, SDK 없이 JSON-RPC 를 직접 구현한 /mcp 경로) — 보강 뒤 해당 tier(slurm_only 153개)를 다시 스캔.

## 결과 요약 — `summary.json`
- Slurm MCP 고유 프로젝트 265(Slurm 실제 조회·실행 242, 시뮬레이션·스크립트 생성만 23), 사본 20 제외, 아님 794, 판단 불가 1.
- 기능: 장부·하드웨어 대조 yes 0·partial 6 / GPU 타입·파티션 자동 전환 yes 4·partial 4 / 미리보기 뒤 재판단·재승인 yes 12·partial 66·readme_only 1 / 평가 yes 18·partial 8.
