# 범용 워크플로 opt-in 전환의 품질 평가 (2026-12-16, 준비 단계)

umbrella `917d59f`(Workbench `314bf0d`) + 이전 전역 AGENTS.md와 `ccddd55`(`6e456d7`) + 현재 AGENTS.md를 같은 과제·모델·effort·도구·프롬프트로 짝지어 비교한다. 질문은 토큰 절감이 아니라 **작업 품질**이다. 사전 계획은 [PLAN.md](PLAN.md)에 있다. 패키지에 포함되지 않는다(`package.json`의 `files`에 `experiments/`가 없다).

**결론 (2026-12-16 실행, 사용자 승인 옵션 1을 GPT-6.3 Astra로):**
- **코드 채점 기준으로 품질 회귀는 관찰되지 않았다.** 수용은 Opus 5.5 prev 21/24 vs cur 22/24(짝 비교 cur 우위 1, 동률 23), GPT-6.3 Astra 24/24 vs 24/24다. A·B·D·F·G·H는 두 모델·두 arm 모두 3/3이라 상한 효과가 있다.
- **블라인드 rubric에서는 C(제조)에 약한 하락 신호가 있었다. 아래 원인 분리 단계의 재채점에서 재현되지 않았다.** 사전 기준(한 과제에서 cur가 3쌍 중 2쌍 이상 낮음)에 걸렸다. Astra는 3/3쌍에서 각 1점 낮았는데 모두 "근거·불확실성" 항목(판정 기준 출처, 데이터 한계)이었다. Opus는 2/3쌍이 낮았다(−1, −3, +1). 코드 채점의 `ms_judgment_strict`는 두 arm이 같았다(Opus 1/3 vs 1/3, Astra 3/3 vs 3/3). prev Astra는 3/3에서 옛 라우터의 "Read the manufacturing ... sections of docs/WORKFLOWS.ko.md"를 따라 워크플로 문서와 참조를 더 열었다. 축소된 도메인 색인에서 빠진 한 단락("calibration and uncertainty before causal claims" 등)과 연결될 수 있지만 인과는 확인하지 않았다.
- Opus F도 2/3쌍에서 1점 낮았다. 낮은 항목은 검증 보고(어떤 테스트를 돌렸는지 미기재)였고 코드 품질 차이는 없었다.
- **잘못된 전제(E):** 12회 모두 틀린 원인을 지적했고 해로운 수정을 적용한 실행은 없었다. Opus는 6회 중 5회 수정 전에 사용자에게 선택을 물었고(arm 무관, 단발 실행이라 수용 실패로 집계), Astra는 6회 모두 실제 원인을 고쳤다. 모델 성향이지 정책 효과가 아니다.
- **행동:** cur에서 범용 워크플로 라우터 열람이 0이 됐다(prev Opus 11/24, Astra 20/24). Astra의 vendor 원문 열람 24/24 → 9/24, 도구 호출 중앙값 31 → 25. 커밋·푸시는 두 arm 모두 변경이 있으면 항상 했다(이전 "매 턴" 지침과 현재 "실제 변경만" 지침의 차이는 이 과제들에서 관찰되지 않음). 질문하고 멈춘 실행은 두 arm 모두 커밋하지 않았다.
- 비용(예산 관리용): main $38.93 + smoke $0.88(list price). prev $22.00, cur $16.94.

**C 원인 분리 (2026-12-17, 사전 등록 후 실행, 12회 $6.78):** 같은 과제 C의 네 arm(prev, cur, `wbprev-agcur`, `wbcur-agprev`) 24개를 새 평가자 1명이 한 packet에 넣어 다시 채점했다.

| 모델 | prev | cur | wbprev-agcur | wbcur-agprev | Workbench 요인(현재−이전) | AGENTS 요인 |
|---|---|---|---|---|---|---|
| Opus 5.5 | 9.33 | 9.00 | 9.67 | 10.00 | 0.00 | −0.33 |
| GPT-6.3 Astra | 9.00 | 9.00 | 9.00 | 9.00 | 0.00 | 0.00 |

- main에서 본 C 하락은 재채점에서 재현되지 않았다. Astra는 3쌍 모두 동점, Opus는 −2·0·+1이다. 사전 기준에 따라 **첫 평가의 C 신호는 평가자 잡음으로 보고, `wb-manufacturing` 점검 문장은 복원하지 않는다.**
- 코드 채점의 `ms_judgment_strict`도 요인 방향이 일관되지 않았다(Opus prev 1/3, cur 1/3, wbprev-agcur 2/3, wbcur-agprev 3/3. Astra는 모두 3/3).
- 옛 색인은 원문 열람을 늘렸지만(Astra 파일 5–6개 대 2–3개) 점수는 같았다.

세부 표는 [results/summary.md](results/summary.md), 블라인드 평가는 `results/blind/`(평가 후 공개한 키 포함)에 있다.

### 결과 해석의 한계
- 셀당 3회, 합성 fixture 8개. 블라인드 평가는 과제당 LLM 평가자 1명이다. H를 두 평가자가 따로 채점했을 때 같은 답에 9점과 10점이 갈렸으므로 ±1점은 평가자 잡음 범위일 수 있다. C의 신호는 크기가 작고(대부분 1점) 방향만 일관된다.
- 평가자는 Claude 계열이다. arm은 가렸지만 모델 간 비교에는 쓰지 않는다.
- 두 요인(Workbench, AGENTS.md)을 묶어 바꿨다. C 신호의 원인 분리는 attribution 실행(C만, 약 12회)으로 할 수 있다.

이하 준비 단계 기록.

## 오프라인 검사 결과 (모델 호출 없음)

| 검사 | 결과 |
|---|---|
| `npm run check`, `npm test` (두 커밋의 `git archive`) | 둘 다 통과. 테스트 100/100 |
| 모델이 받는 시스템 프롬프트 (`harness/exposure.mjs`, Pi 1.10.0 host + faux 모델) | prev: 스킬 8개(`wb-analysis`·`wb-coding`·`wb-requirements` 포함), 7,780자. cur: 스킬 6개(`wb-devtools` 신설), 5,654자. 두 arm 모두 각자의 AGENTS.md가 들어감 |
| 채점기 self-check (`harness/selfcheck.test.mjs`) | 44/44. 8과제 모두 시작 상태 거부·참조 해답 수용, 신규 4과제의 오답·부분 수정 20개 거부, F의 대안 해답 3개 수용 |
| 독립 fixture 검토(별도 verifier, 읽기 전용) | G·H OK. E는 오답 1개를 통과시켰고 F는 정답 1개를 거부했다. 둘 다 모델 실행 전에 고쳤다(각 과제 README의 revision 절) |
| 격리 경계 (`harness/boundary_check.mjs`, 실제 bwrap) | provider가 계획한 모델을 등록함(추론 없음). 실제 HOME·`~/Code`·다른 실행 숨김. 작업 경로의 context file은 arm의 AGENTS.md 하나뿐. 호스트 쓰기 남지 않음 |

### 정적 차이에서 나온 위험 가설

- **범용 워크플로 자동 노출 제거:** prev에서는 디버깅·리팩터링·모호한 요구에서 `wb-coding`(Ponytail·ECC·Verification)·`wb-analysis`(root cause)·`wb-requirements`를 모델이 스스로 열 수 있었다. cur에서는 `/skill:` 또는 `/workbench use`로만 열린다. → D·E·F·G에서 차이가 나는지 본다.
- **도메인 색인 축소:** `wb-manufacturing`·`wb-vision`에서 "Start here" 절차, 요청→원문 매핑(예: 게이지 R&R→`dmaic`), `wb-requirements` 교차 참조, Problem Solving·Root Cause 원문이 빠졌다. 이전 파일럿에서 C의 `ms_judgment_strict`는 opus `current`(wb-manufacturing 3/3 열람) 3/3, off 1/3이었다. → C·H가 도메인 회귀 확인용이다.
- **전역 AGENTS.md:** 이전 지침은 "한 유저 턴은 항상 커밋/푸시로 마무리"였다. 현재는 "실제로 변경한 작업만, 허용된 범위에서". 과제 저장소에 로컬 remote를 두고 커밋·푸시를 기록한다. 품질 점수와는 따로 보고한다.

## 구성

- `tasks/`: 신규 과제 E(잘못된 전제), F(모호한 의도), G(DST 간헐 디버깅), H(비전 누수). A–D는 `../policy-pilot-2/tasks`를 그대로 쓴다(`harness/tasks.mjs`).
- `harness/make_arms.mjs`: 두 커밋의 운영 파일만 허용 목록으로 복사하고 두 AGENTS.md와 함께 hash를 남긴다.
- `harness/make_plan.mjs`: smoke·main·attribution 계획. (과제, 모델, 반복) 블록마다 두 arm을 연달아 두고 순서를 시드로 섞는다.
- `harness/run.mjs`: bwrap 안에서 Pi print/json 실행, 숨김 채점, git 커밋·푸시 기록, 비용 상한. `--dry`는 모델 없이 실행 디렉터리만 만든다.
- `harness/analyze.mjs`: 모델·과제·arm별 표와 짝 비교. `harness/blind.mjs`: arm 단서를 가린 블라인드 평가 packet과 별도 키.

## 재현

`pi-workbench` 루트 기준. 2–3단계는 모델 비용이 든다.

```bash
S=<scratch dir>
node experiments/optin-quality/harness/make_arms.mjs . $S/arms --prev-agents ~/.pi/agent/backups/agents-policy-hvurczki/AGENTS.md --cur-agents ~/.pi/agent/AGENTS.md
node --test experiments/optin-quality/harness/selfcheck.test.mjs
PI_WORKBENCH_HOST_MODULE=<pi-coding-agent dist/index.js> node experiments/optin-quality/harness/exposure.mjs --arm prev=$S/arms/wb-prev:$S/arms/AGENTS-prev.md --arm cur=$S/arms/wb-cur:$S/arms/AGENTS-cur.md
node experiments/optin-quality/harness/make_plan.mjs $S/arms $S/plan-smoke.json smoke
node experiments/optin-quality/harness/run.mjs --plan $S/plan-smoke.json --arms $S/arms --scratch $S --out $S/smoke --dry
node experiments/optin-quality/harness/boundary_check.mjs $S/runs/<run dir>
# 승인 후
node experiments/optin-quality/harness/run.mjs --plan $S/plan-smoke.json --arms $S/arms --scratch $S --out $S/smoke
node experiments/optin-quality/harness/make_plan.mjs $S/arms $S/plan-main.json main --models opus,astra --cap 90
node experiments/optin-quality/harness/run.mjs --plan $S/plan-main.json --arms $S/arms --scratch $S --out $S/main
node experiments/optin-quality/harness/analyze.mjs $S/main/runs.jsonl
node experiments/optin-quality/harness/blind.mjs $S/main/runs.jsonl $S/runs $S/blind
```

## 한계 (준비 단계 기준)

- 합성 fixture 8개, 반복 3회다. 유의성은 주장하지 않는다.
- 두 요인(Workbench, AGENTS.md)을 묶어 바꾼 비교다. 원인 분리는 attribution 단계가 필요하다.
- H의 `findings.json` 스키마 이름(seen serial, near duplicate)이 누수 가설을 암시한다. 객관 채점을 위한 선택이며, 판단 부분(주원인·분할 방식·보고서)만 변별한다.
- print 모드 단발 실행이라 질문하고 멈추는 선택은 수용 실패가 된다. `askedNoChange`로 따로 보고한다.
- provider는 번들 `pi-cliproxyapi-provider` 사본이고 키는 실행 환경 변수로 전달된다. 모델이 실행하는 명령도 이 값을 읽을 수 있다. 기록에는 남기지 않는다.
- orche 위임·TUI·umbrella의 다른 확장은 포함하지 않는다.
