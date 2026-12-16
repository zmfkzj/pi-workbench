# 범용 워크플로 opt-in 전환의 품질 평가 (2026-12-16, 준비 단계)

umbrella `917d59f`(Workbench `314bf0d`) + 이전 전역 AGENTS.md와 `ccddd55`(`6e456d7`) + 현재 AGENTS.md를 같은 과제·모델·effort·도구·프롬프트로 짝지어 비교한다. 질문은 토큰 절감이 아니라 **작업 품질**이다. 사전 계획은 [PLAN.md](PLAN.md)에 있다. 패키지에 포함되지 않는다(`package.json`의 `files`에 `experiments/`가 없다).

**현재 상태: 오프라인 검사만 끝났다. 유료 모델 실행은 사용자 승인 전이라 하지 않았다.**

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
