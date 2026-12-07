# Slurm MCP 전수 조사 — 코드 판독 기준 (2026-10-06 고정)

판독 대상: `slurm_mcp_scan.py` 가 tier=both(MCP 서버 표지와 Slurm 근거가 같은 저장소에 있음)로 낸 저장소 전부 + GitHub 밖 후보.
판독자는 저장소를 받아(`https://codeload.github.com/<owner>/<repo>/tar.gz/HEAD`) **코드를 직접 읽고** 판정한다. README 의
주장만으로 기능을 「있음」으로 매기지 않는다 — 코드 근거(파일:줄)가 있어야 한다. 근거가 README 뿐이면 `readme_only`.

## Q0. Slurm MCP 서버인가 (in_scope)
- `yes` — MCP 서버를 구현하고(도구를 노출), 그 도구 중 하나 이상이 Slurm 을 실제로 조회하거나 조작한다
  (sbatch/squeue/sinfo/sacct/scontrol/scancel/srun/salloc 실행 — 로컬·SSH·slurmrestd·pyslurm 어느 경로든).
- `partial` — MCP 서버이지만 Slurm 은 스크립트 생성·템플릿·문서뿐이고 실행·조회는 하지 않는다(예: 메모리 추정만).
- `no` — MCP 서버가 아니다(MCP 클라이언트만, 다른 의미의 MCP, Slurm 무관, 예시 코드 조각, 남의 저장소를 통째로 vendoring 등).
- `fork_or_copy` — 다른 후보의 사본(fork 표시가 없어도 코드가 사실상 같음). 원본 key 를 적는다.
- 판단 불가면 `unclear` + 이유.

## Q1~Q4. 기능 (in_scope=yes|partial 만)
각 항목 값: `yes` · `partial` · `no` · `readme_only`. yes/partial 은 근거 파일:줄 필수.
- **a_ledger_hw** — Slurm 의 GPU 장부(GRES/TRES 할당, GresUsed, AllocTRES 등)와 실제 GPU 하드웨어 상태(nvidia-smi, NVML,
  DCGM, 노드 에이전트)를 **둘 다 읽어 대조**해 가용 판단에 쓴다. 하드웨어만 보거나 장부만 보면 `no`(무엇을 보는지 메모).
- **b_type_failover** — 요청한 GPU 타입(또는 파티션)이 바쁘거나 제출이 거부되면 **다른 GPU 타입/파티션을 자동으로 골라**
  배치한다. 사람이 다시 고르게 안내만 하면 `no`. 파티션만 바꾸면 `partial`(메모).
- **c_dryrun_reapprove** — 제출 전 미리보기(dry-run/plan/--test-only)를 돌려주고, 실제 제출 때 **다시 결정하거나 승인 토큰·
  확인을 요구**한다(미리보기와 실제 사이 상태가 바뀌면 다시 판단). 미리보기만 있으면 `partial`, 단순 confirm=true 인자만
  있으면 `partial`(메모).
- **d_evaluation** — 저장소 안에 **평가 결과**(실험·벤치마크 수치, 성공률, 사용자 연구)가 있다. 단위 테스트·CI 는 평가가 아니다.
  논문·리포트 링크면 그 링크.
- 추가 메모: 실행 경로(local/ssh/rest), 노출 도구 수, 언어, 첫 커밋 날짜(가능하면), 특이점.

## 출력 (한 저장소 한 줄, TSV)
`key  in_scope  a_ledger_hw  b_type_failover  c_dryrun_reapprove  d_evaluation  evidence  notes`
- evidence: `a:path:line; b:path:line; ...` — yes/partial 마다.
- 판정이 애매하면 보수적으로(기능은 낮게) 매기고 notes 에 이유.
