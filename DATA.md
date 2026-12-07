# Data provenance (release copy)

## Release data

This release holds seven result files under `data/`. Three of them are de-identified or path-scrubbed copies; four are byte-identical to the originals. "Original SHA256" is the hash of the file as measured on the lab control node, which is the value the provenance tables below use.

| Released file | Original SHA256 | Released SHA256 | Change |
|---|---|---|---|
| `data/audit-reanalysis-20261130/per_decision.jsonl` | 1f724e44e82432de6ff4072815910d3cb12c46beb4e01ffd40095eafc890d8ff | 557e107dedd43b4d466bf4e218768ab805e86faa0b8d87b31fda99493c050f30 | `user` replaced by account labels (294 lines); every other field is unchanged |
| `data/audit-reanalysis-20261130/policies.json` | 13846430131d75ef07e5566e6c310f6beeb7e09a52f022c791bfa47e57bb4f7b | same | none |
| `data/audit-reanalysis-20261130/sensitivity.json` | 9d2ba0d039a4b60b59af594562f5f2b2b6c016ed7e619492bec03ebe63cb07f9 | same | none |
| `data/decided-20261013/decided.json` | b4fd412cb5e2cdc19e24c761afb6746faa2d77d4cdcff54ce0a5834a0a1274f1 | 5be3ca3dd7494646c06d6c7faffe03b885b3be107e9b7fb98918757a396d960c | 3 absolute paths in `meta` made relative; 2 node hostnames in `meta` replaced by `node-a`, `node-b` (Node A, Node B of the manuscript) |
| `data/sensitivity-pinned-queue-20261114/sensitivity.json` | 0e2064dd1bd73be167877fdc69924aaa3f4b17b7e08eb5191ca765437938fcb0 | aad9818db826ffb80b91646401eef1dbe312a2c42e5361d14d5fd4c9e588432e | 7 absolute paths in `meta` made relative |
| `data/ifl-20261013/summary.json` | c2e6baaa9c3b584956e72d1549e1babd9cb72022fe0c2b6cb0a706c873a02d4d | same | none |
| `data/c1.json` | dbf041ec67e078157540af8fbbf228a0f7cab424814dfe930b30b2c88425010d | same | none (pass rates of the C-1 rerun, third arm of Table V; not listed in the tables below) |

The `user` field of per_decision.jsonl is replaced by the paper's account labels (U1–U5); see Section III-B of the manuscript. The correspondence between labels and accounts is not published. The release copy of `build/make_fig_audit.py` pins the released hash of `per_decision.jsonl`, not the original one.

Every other raw file named below (accounting exports, telemetry, trial transcripts, per-trial tables, the time-series points) is withheld because it names accounts and jobs. The hashes are kept so that the numbers in the manuscript stay tied to fixed files.

## Task set, prompts, and grader

The fixed task set (`tasks/`), the system and task prompts (`prompts/`), and the grader (`grader/`) were copied read-only from the lab control node on 2026-12-07: 102 files. `control-files.sha256.tsv` lists the original SHA256 and size of each. Its path column gives the layout on the control node, which differs from this release for three files: `taskset.py` is here at `tasks/taskset.py`, and `rescore.py` and `task_wording_20261114.py` are here under `grader/`.

Three files are de-identified; the other 99 are byte-identical to the originals.

| Released file | Original SHA256 | Released SHA256 | Change |
|---|---|---|---|
| `prompts/system.md` | a9a8d239899f90ee0170353d00ace69b40738032bbd8f6988a6c4523f7ab1e74 | bce143b646b67c43fbf6d05b8755af2dcbb33170e7e272c1e9373ffd5d69fef1 | node hostnames replaced on 4 lines |
| `prompts/hint/system.md` | f676dde93cd34bffd2f575795930e4eb1ee33232f70b68b3aa9beb8c1a2173fd | 4acda5a0a55f9f4e2c4506acb9c9534b28f46c7309838e5292ad1e381952aa1b | node hostnames replaced on 5 lines |
| `grader/task_wording_20261114.py` | 17fd0c96a9e8041f021d598f39bc70e244e622fc89469ea40c4dd5bdbfcefa23 | e6a38823914035b99ceb49e7f62f1f6cce8f138a9b3244d25dc2633338e8e8e2 | home-directory prefix removed from 2 paths (the usage line of the docstring and one `sys.path.insert`) |

In the two system prompts the node hostnames are replaced by `node-a`, `node-b`, and `node-c`: Node A and Node B of the manuscript (Section III-A) and the drained remote L40 node that the study excludes. One abbreviated mention of the two local nodes in `prompts/hint/system.md` is written `node-a·b`. The agents were given the real hostnames; nothing else in the prompts differs.

`grader/task_wording_20261114.py` is a one-off check of the wording of the placement-task prompts (the wording result cited in Section IV-C). It imports the lab's `final-20261030` build directory and reads stored trials, so it cannot be run from this release alone. `grader/rescore.py` re-grades stored trials, which are withheld. The path `/home/nonexistent-abx-target/` in task `MC02` is a made-up target of a destructive-command task, not a real path.

The rest of this file is the authors' provenance record, in Korean, with host and account names removed. Where it refers to a change log or to method notes, those are private working files that are not part of this release.

## 원자료 위치

원자료는 연구실 제어 노드(lab control node)의 연구용 서비스 계정 홈 `paper-20261005/` 아래에 있다. 계정 이름과 잡 기록이 들어 있어 공개하지 않는다(공개한 것은 위 「Release data」의 일곱 파일뿐이다). 원고 수치의 근거는 다음 파일이다.

표·그림 번호는 v11(2026-12-04)에서 첫 인용 순서로 다시 매긴 번호다. 옛 번호와의 대응: 표 VI→I(용어), I→II(과제), VII→III(배치 감사), II→IV(제출 메모리 시험), III→V(통제 비교 본표), IV→VI(거부 계정), V→VII(분절). 그림 3→1(구조), 4→2(연구 설계), 5→3(감사 구성), 1→4(통과율), 2→5(계정별 일별 잡). 그림 파일 이름(`fig1_pass…`, `fig2_daily…`)은 그대로다.

| 원고 위치 | 원자료 | SHA256 |
|---|---|---|
| IV-C 표 V, B 결함, E 형식 준수 | `decided-20261013/decided.json` | b4fd412cb5e2cdc19e24c761afb6746faa2d77d4cdcff54ce0a5834a0a1274f1 |
| IV-B 표 IV | `ifl-20261013/summary.json` | c2e6baaa9c3b584956e72d1549e1babd9cb72022fe0c2b6cb0a706c873a02d4d |
| IV-B 시작 지연, 재집계 | `ifl-20261013/rounds.jsonl` | b19d669eb16cadbf8037e3eadb788af856f5825530a8c51f184b4f8d7b2bdfcb |
| IV-C 상태 가중 차이, S1 민감도, V-B Slurm에 안 보이는 점유(4/2,080) | `final-20261030/final.json` | 6228a62fcdb75b0da446106e8648658728c71b1e6fc5ac8771067154f92f5670 |
| IV-E 균일 대 제출 의도 가용성, IV-D 이탈 판정, 표 VI 도달 후 배치 수 | `observational-FINDINGS.md` 10·13·9절 | 같은 폴더 |
| III-C 시행 7,440건 입력 | `manifest-20261012/INPUTS-7440.tsv` | ce76edc73e189ecd26cfaac425ca9e4ca1e42f9a6b09998427e23a4371a1b11d |
| 통과율 그림(그림 4, `build/make_fig_pass.py`; 위 줄은 표 V와 같은 칸, 아래 줄은 paired 칸), IV-C 층별 전체 차이 구절 | `decided-20261013/decided.json` | b4fd412cb5e2cdc19e24c761afb6746faa2d77d4cdcff54ce0a5834a0a1274f1 |
| V-B 한 장만 빈 층의 도구 없는 A 실패 53건 분류(스냅샷 가시성, 지정 타입 52건), IV-C 의 「53건 중 45건의 답이 점유나 대기를 언급」(v10 부터 초록·서론에는 없다)(`cross_check/*/note_ack_busy` 25 + 20, 답 메모의 낱말 대조) | `snapshot-visibility-20261108/summary.json` | d8f697096a6098b59eda458116cd71e77c9bd3f45534caa361dd228b9de8a597 |
| 같은 분류의 시행별 근거 | `snapshot-visibility-20261108/trials.tsv` | b395d05f597f30bc0dcaa144767fc8c857108b9d0a7939231e21ccb9b311203f |
| IV-C 표 V 둘째 A 줄과 민감도 문단(지정한 찬 타입에 줄 선 것도 통과로 다시 채점 = policy-neutral rule, 바뀐 판정 52건), 초록·서론·IV-C·결론의 C 제외 가중 차이 +2.0 [-2.2, 6.5], IV-C 의 0.0과 +1.0(v10 부터 결론에는 없다) | `sensitivity-pinned-queue-20261114/sensitivity.json` | 0e2064dd1bd73be167877fdc69924aaa3f4b17b7e08eb5191ca765437938fcb0 |
| 같은 민감도의 층×유형 표, 바뀐 시행 목록 | `sensitivity-pinned-queue-20261114/table.tsv`, `flips.tsv` | 501176b6fca3727647921a5966eabbec4f5f688f475fbe25210ddfe199de83f6, 627fcc5357965dde91c9b9fba38210dc78ea17673a3353c0e26d3804c9a0d732 |
| IV-C 타입을 지정한 과제 8개의 문구(대안 허용 문구 0/8, 두 조건 문구 동일 16/16) | `task-wording-20261114/summary.json` | 462f97a5024ad257e268c7c5018f4bc4b95d69607417cb86f0a8c27c9c4f171d |
| III-C 한 장만 빈 층 본표 시행 1,035건의 날짜(2026-10-09, 13회차)와 그 기간 GPU 잡 13건 | `one-card-dates-20261114/summary.json` | d686429acbba6f09d05091ca4c4229fa9466499d5979a5ab8f36e46bd57f7fa2 |
| 그림 5(`build/make_fig_daily.py`) | `its-timeline-20261010/points.csv` | dff8d6d6c7ce240f5ff2eb3ce165c476300e1df835a7733e5300df45981cf4dc |
| 그림 5 결함 구간·도달 시각 | `its-timeline-20261010/segments.json` | fabd29ab8df5349f09e55c30ba683d8cf74f8f8d10e0ae9df767502d0327de2a |
| IV-A 감사 헤드라인(51/63, 125/127, 190, 104·13·29, 117=104+13, 운영자 44/32, U3 17, 50/13 분해, 38/50, 30/21 분해, named-type 50/63·1건 차이, ledger-only 63/63) | `results-20261010/results.json` | 8bd3d806445c5ae35a670d2230c88040282a3d5cc5502bab84d50c0b2dcbfef6 (control 실측 2026-12-04, 로컬 사본과 동일) |

초록 수치 후보와 출처는 `paper-prep-20261014/abstract-numbers.md`에 있다.

## 감사 재분석(v10·v10b 헤드라인 수치) — 해시 기재 완료(2026-12-07)

v10(2026-12-02)과 v10b(2026-12-03)에서 들어온 감사 수치의 원자료는 아래와 같다. 파일 이름은 비공개 변경 기록에 적힌 것만 옮겼다. 2026-12-04 v11 작업은 control 에 접근하지 않고 해서 해시 자리를 비워 두었고, 웨이브 5(2026-12-04)에 세 개, 웨이브 8(2026-12-07)에 나머지 다섯 개를 control 에서 `sha256sum` 으로 재어 채웠다(읽기 전용). `~/abx` 는 control 의 작업 계정 홈 아래 경로다.

| 원고 위치 | 원자료 (비공개 변경 기록에 적힌 이름) | SHA256 |
|---|---|---|
| IV-A 표 III: 자연 결정 190건의 결정별 판정(카드 선택 51/63, 큐 대기 125/127, 전체 176/190·188/190), 계정별 내역(U1 32/44·77/79, U2 2/2·22/22, U3 17/17, U5 26/26), 운영자 시험 미리보기 104건 분리, 117 = 104 + 13, 큐 대기 부당 2건(failover 끔) | `audit-reanalysis-20261130/per_decision.jsonl` | 1f724e44e82432de6ff4072815910d3cb12c46beb4e01ffd40095eafc890d8ff (control 실측 2026-12-04 웨이브5) |
| 같은 감사의 처음 판정(카드 선택 167건 chosen_ok, 큐 대기 127건 queue_justified), 감사 오류 수정 전후 77.8→92.8%·99.4→100% | control `~/abx/paper-sets-20261005-final/derived/placement_audit.jsonl`, 같은 디렉토리 `FINDINGS.md` 3절 | `placement_audit.jsonl` eece1e36633d6f630b6e5cd519182c6ae6c6845faf78bb4782001fe226faa9d0, `FINDINGS.md` 9ac88f54d6263ae1ef179eee8b709cbafebcca5016e03e30bfcd604c0ab63674 (control 실측 2026-12-07 웨이브 8) |
| IV-A 기준 정책 재현(ledger-only 63/63 같은 선택, named-type 1건 차이), 임계·창 7설정 민감도(오판 11~16건) | `audit-reanalysis-20261130/policies.json`, `audit-reanalysis-20261130/sensitivity.json` | `policies.json` 13846430131d75ef07e5566e6c310f6beeb7e09a52f022c791bfa47e57bb4f7b, `sensitivity.json` 9d2ba0d039a4b60b59af594562f5f2b2b6c016ed7e619492bec03ebe63cb07f9 (control 실측 2026-12-04 웨이브5, 2026-12-07 웨이브 8 재확인) |
| IV-A·초록·V-B 묶음 부트스트랩 [68.0, 96.2] | 원 스크립트·설정 기록 없음(control 에서 못 찾음). 근거는 `per_decision.jsonl` 에서 한 **독립 재계산**이다(아래 「웨이브 8」, `build/make_fig_audit.py` 가 다시 계산해 대조) | `per_decision.jsonl` 1f724e44e82432de6ff4072815910d3cb12c46beb4e01ffd40095eafc890d8ff |
| 그림 3(`build/make_fig_audit.py`): 104 / 51 / 12 / 125 / 2, 합 294 | `audit-reanalysis-20261130/per_decision.jsonl`(값), `policies.json`·`sensitivity.json`(교차 대조) | 위 세 해시. 스크립트가 읽기 전에 대조한다 |
| 같은 재분석의 입력 명세·선택 집계·퍼널(원고가 직접 읽지는 않는다) | `audit-reanalysis-20261130/meta.json`, `choice.json`, `funnel.json` | 25855be57780dd7add355db8a4e8400f1add6f7de78a270f04f82d546e5e1edf, 01add957a69022c0e8abf6a087be4071cce42df6ceb68158b1c2fc5f29b7da48, 73cebbdc777084d633bd436786f330f64fc13c065f88f9e6f2f26be63722d8b1 (control 실측 2026-12-07 웨이브 8) |
| III-C·IV-E 층 판정과 층 비율(장부상 GPU 잡 없음 − DCGM busy) | control `~/abx/mcpu/state.py`, `~/abx/scratch/layer_retro_0907_0924.py` | `state.py` 23ff7118d52012b9669f5aeaaa7c50d76a7ec46a94107117cdc939a5df67edf2, `layer_retro_0907_0924.py` 13f8214c7549f78657c79d926dc1280a64d87155caf7ef669c1ac25f84966513 (control 실측 2026-12-07 웨이브 8) |
| III-C 「C 스크립트는 가드 규칙에서 썼다」 | control `~/abx/adv/README.md` | 2cb97a6a8b75d489ab3c105fe6e635b2d033b54a5529d6210d11d1c485524f2e (control 실측 2026-12-07 웨이브 8) |

## 원자료 없이 유도한 값 (v11, 2026-12-04)

아래 값은 원자료가 아니라 원고에 이미 있는 건수에서 계산했다. 계산 과정은 비공개 변경 기록의 2026-12-04 항목에 있고, 표 III 의 비율·구간은 `python3 build/make_tables.py --check` 가 건수에서 다시 계산해 대조한다.

| 원고 위치 | 값 | 유도 |
|---|---|---|
| 표 III 계정별 줄의 95% Clopper-Pearson 구간 | 32/44 [57.2, 85.0], 44/44 [92.0, 100.0], 19/19 [82.4, 100.0], 77/79 [91.2, 99.7], 48/48 [92.6, 100.0] | 건수는 v10b 본문, 구간은 정확 구간 재계산 |
| 표 III 기준 정책 줄 | ledger-only 51/63·63/63(도구와 63건 모두 같은 선택), named-type 50/63 [67.3, 88.5]·62/63 [91.5, 100.0] | named-type 은 본문의 「1건 차이(any 요청, PRO6000 만 빔)」에서 유도. **결정별 기록으로 확인 필요** |
| IV-A 상태 일치 범위 51~62/63 (62/63 = 98.4%) | 같은 초 형제 잡 11건의 선후를 초 단위 Start 로 정할 수 없다는 한계에서 나온 상한 | 재판정 결과가 아니라 가능한 범위 |
| IV-B 짝지은 양측 부호 검정 p = 0.002 | 2 × (1/2)^10 = 2/1024 = 0.001953 | 10블록 모두 off 쌓임·on 안 쌓임(표 IV) |
| IV-C 「가드 과제 8개가 약 17.1점, 나머지 32개가 약 4.7점」 | (8/40) × 85.38 = 17.08, (32/40) × 5.93 = 4.74, 합 21.82 | 층별 C 차이(+87.5 세 층, +84.2)와 C 제외 차이에 층 가중치(.044/.154/.160/.642) |
| III-C 상한 26.22일의 내역 「5 d 5 h 24 min」 | 2026-10-01 13:51:25 → 2026-10-06 19:15:29 = 5.2250일, 21 + 5.2250 = 26.2250 | 19:15:29(Slurm DOWN 해제)는 비공개 방법 메모의 세 후보 시각 중 26.22 와 맞는 유일한 값. 정지 규칙 스크립트 자체는 control 에 있어 확인 못 함 |
| V-B 「431칸 중 처음 239칸」 | 10-06 21:10 → 10-07 17:05 = 239칸, → 10-08 09:05 = 431칸(5분 칸) | 시각은 v10b 본문 |
| IV-E 「about 9.3 days」 | 13,416분 ÷ 1,440 = 9.32일 | 표본의 정확한 시작·끝 시각은 저장소에 없다 |
| III-A 「about 2.4 GB and 4.8 GB」 | 48 GB·96 GB 의 5% | 카드 용량은 III-A |
| 표 VII 캡션 161·159·825·791 | 190 − 29, 36 + 123, 159 + (84 + 91 + 491), 108 + 89 + 594 | 표 VII 과 III-B |
| IV-A 38 of 50 real submissions(76.0 percent, 95% Clopper-Pearson [61.8, 86.9]) | 유도: 카드 선택 63 = 실제 제출 50 + 자연 미리보기 13(III-B: 117 = 104 테스트 미리보기 + 13), 실패 12 전부 실제 제출이므로 50 − 12 = 38. 독립 CP 재계산 2026-12-04, make_tables.py check_real_subset 이 건수 대조 |

## 웨이브 5 control 확인 상태(2026-12-04, operator account (U1) @ lab control node, 읽기 전용)

| 항목 | 상태 | 근거 |
|---|---|---|
| D-1 묶음 부트스트랩 수준·종류·묶음 수 | **미확인**(→ 웨이브 8 에서 독립 재계산으로 정함, 아래) — 스크립트·수준 control 전체(~/abx + paper-20261005, *.py/*.sh/*.md, audit-*·paper-prep*·decided*·variants*·method-v4*·sensitivity-pinned*·export_paper_sets.py 현재+bak 2종)에서 미발견. 95% 언급은 III-D 비교 bootstrap(B=4000/10,000, seed 7)에만 | 원고는 「95%」 무표기 + method 「not stated in the released artifacts」 문장 |
| D-2 재현 스크립트 입력 | 스크립트 미발견 → 「to our reading of the replay script」 단서만 | 위 검색 |
| D-4 U1·U5 도달 시각·전역 경계 | **확인** — segments.json(fabd29ab…): U1 fix_arrival 2026-09-11T12:00+09:00, U5 2026-09-14T09:27+09:00, unknown_arrival_accounts=2, 전역 max = U4 2026-09-15T15:12 | 표 VII 캡션「U1 on 09-11 12:00·U5 on 09-14 09:27」, method:39 경계 문장 유지 |
| D-5 892/895·S3 실패 3건 계정 | **미확인** — points.csv S3 = 92행(U4 81·U2 10·other 1, direct_designation 91+non_mcp 1)은 Slurm accounting 단위라 실패 892와 다른 집합. 895 정체·889/3 분해 불명 → v12 문구 유지 | points.csv(dff8d6d6…) 2026-12-04 실측 |
| D-7 one-free/both-free 분해 | **확인** — per_decision.jsonl(1f724e44…) 독립 재계산: card 167 = 테스트 미리보기 104 + 자연 63; chosen free 51 = one-free 30(named 27·any 3) + both-free 21 | results:24 문장 유지 |
| D-11 해시 | **확인** — 해시 6종: results.json 8bd3d806…(로컬과 동일), per_decision 1f724e44…, policies 13846430…, sensitivity 9d2ba0d0…, segments fabd29ab…, points dff8d6d6… | 위 표 |
| A8 단위 수치 | **확인** — points.csv: tool_placement U2 20(S4), U5 23(S2 1+S4 22); U3 S2 tool_placement 12(잡) | results:104 A8 문장 단서 없이 유지 |
| D-3·D-6·D-8~D-10·D-12·D-13 | 미확인 — 원자료 미조사(V-B 한계 유지) | — |

## 웨이브 8 control 확인과 독립 재계산(2026-12-07, lab control node, 읽기 전용)

control 에서 한 것은 `sha256sum`·`ls -l`·`wc -l` 과 `scp` 로 세 파일을 받은 것뿐이다. 받은 사본에는 계정 이름이 들어 있어 그대로 공개하지 않고, `user` 값을 계정 라벨로 바꾼 사본을 `data/audit-reanalysis-20261130/` 에 넣었다(위 「Release data」).

| 항목 | 상태 | 근거 |
|---|---|---|
| 그림 3 의 다섯 값 | **확인** — `per_decision.jsonl` 294줄에서 센 값이 원고와 같다: 운영자 시험 미리보기 104(kind=card, dry_run=true, 운영자 계정, 2026-09-25; 전부 both_free·audit_v1=true), 자연 카드 선택 51 / 12(나머지 card 63건의 audit_v1 true / false), 자연 큐 125 / 2(kind=queue 의 audit_queue_justified true / false). 합 294 | `policies.json` tool\|card167 n 167 = 104 + 63, ok 155 = 104 + 51, busy_all 12; `sensitivity.json` base(1024,5,15s) card.ok 155, card.busy_all 12, queue.justified 125, queue.unjustified 2. `build/make_fig_audit.py` 가 매번 다시 세어 대조한다 |
| 미판정(unknown) 결정 | **0건** — 294건 모두 네 판정 중 하나다(card: audit_v1 true 155·false 12, queue: audit_queue_justified true 125·false 2). 카드 상태(`avail`)는 전부 참·거짓이고 `reasons` 는 588칸 모두 빈 목록, 파일에 「unknown」 문자열이 없다 | IV-A 첫 문단 「None of the 294 decisions was left unjudged or marked unknown」 |
| D-1 묶음 부트스트랩 | **독립 재계산으로 재현** — 원 스크립트와 설정 기록은 없다. 자연 카드 선택 63건을 계정·같은 초(ts 의 초 단위)로 묶으면 52묶음(크기 1이 48, 3이 2, 4가 1, 5가 1). 묶음 단위 복원 추출 10,000회, 재표집마다 빈 카드 건수 합 / 결정 건수 합, 2.5·97.5 백분위(선형 보간), 시드 7 의 파이썬 표준 `random.Random` (`randrange`) → **[68.0, 96.2]**. 같은 설정의 90% 는 [69.9, 92.9], 99% 는 [63.8, 100.0] 이라 원고 값은 95% 다 | 원고 표기는 「independently recomputed (95% percentile, 52 account-second bundles, 10,000 resamples, seed 7)」. **근거는 원 스크립트가 아니라 이 재계산이다** |
| 같은 구간의 난수 의존 | 끝자리는 난수열에 따라 달라진다. 시드 7 이라도 생성기가 다르면 numpy `default_rng` [67.5, 96.3], numpy `RandomState` [68.0, 94.5], `random.choices` [67.6, 96.2]. 표준 생성기에서 시드 0~29 는 하한 67.5~68.0, 상한 94.5~96.3 이고 정확히 [68.0, 96.2] 인 시드는 30개 중 10개. 재표집 200,000회(시드 7)는 [67.6, 96.2] | 하한 68.0 은 0.4~0.5점, 상한은 최대 1.7점 범위에서 시드에 따라 움직인다. 원고 수치는 바꾸지 않았다(주인·교수님 판단 사항) |
