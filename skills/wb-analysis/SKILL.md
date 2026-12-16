---
name: wb-analysis
description: "원인·솔루션·대안 비교. 경쟁 가설·판별 검증·해결책·추천이 바뀌는 조건. 버그·장애·성능 저하·간헐 오류의 근본 원인, 재발 방지, 가설 판별, 해결책·기술 선택의 비용·위험 비교와 추천, 5-Why·Is/Is-Not·Fishbone, 아키텍처·흐름 다이어그램 (root cause, intermittent failures, comparing options, 5 Whys, fishbone, diagrams). Use for the analysis workflow; select only relevant bundled skills and their references."
---

# 원인·솔루션·대안 비교

Read the analysis and comparison sections of docs/WORKFLOWS.ko.md. Separate facts, hypotheses and conclusions. Seek a discriminating check, compare distinct interventions after hard constraints, and state evidence gaps and conditions that change the recommendation. Use Archify only when a diagram or a one-page explainer is requested.

## Start here

산출물에 맞는 원문만 읽는다. 주 프로필에서만 다른 프로필을 참조한다. 요구 확인 외에는 지침이 부족할 때 아래 조건에 맞는 한 곳만 읽는다. 중복·연쇄 참조와 모드 전환은 피한다.

재발·간헐 장애→`structured-root-cause-research`, 대안·비용·가역성 비교→`problem-solving`, 원인 사슬→`5why-root-cause`, 원인 분류→`fishbone-analysis`, 발생 범위→`is-is-not-scoping`.

기능·범위·완료 조건이 모호하거나 요구 충돌·우선순위가 미정일 때만 먼저 참조한다. 명확한 버그 수정·단순 변경·사실 조회는 건너뛴다. [wb-requirements](../wb-requirements/SKILL.md)

- 공정 발생·검출 실패, 측정계 또는 고객 보고 → [wb-manufacturing](../wb-manufacturing/SKILL.md)
- 라벨·모델 오검출·배포 성능 평가 → [wb-vision](../wb-vision/SKILL.md)
- 플레이 루프·밸런스 설계 → [wb-game](../wb-game/SKILL.md)
- 원인 분석을 넘어 실제 코드 수정까지 요청한 경우 → [wb-coding](../wb-coding/SKILL.md)

1. Read the applicable sections of [workflow guidance](../../docs/WORKFLOWS.ko.md) and [Pi adapters](../../docs/ADAPTERS.md).
2. Choose only the skills needed for this request from the table below; do not read every skill.
3. Read the original skill from its linked path. Resolve its scripts and references relative to that original file, not this routing skill or the project directory.
4. Apply the integration notes below and the user's scope. Existing authorization and the user's language take precedence over upstream generic process examples.
5. Report what was actually researched, changed, generated and verified. A missing provider does not become an available tool by reading a skill.

## Available skills

| Skill | Use |
|---|---|
| [Problem Solving](../../vendor/problem-solving/skills/problem-solving/SKILL.md) | 문제 정의, 근거 수집, 원인과 해결책·대안 비교 |
| [Structured Root Cause Research](../../vendor/root-cause/SKILL.md) | 증거와 반증 가능한 경쟁 가설로 재발·간헐 문제를 진단 |
| [Game Design](../../vendor/game-design/skills/productivity/game-design/SKILL.md) | 게임 루프·시스템·UX·밸런스 방향을 비평하고 대안을 설계 |
| [NVIDIA TAO Recipe Transfer](../../vendor/tao/skills/applications/tao-validate-recipe-transfer/SKILL.md) | 비전 모델의 데이터·전처리·학습·평가·배포 차이를 진단 |
| [8D Problem Solving](../../vendor/quality-engineering/skills/problem-solving/8d-problem-solving/SKILL.md) | 제조 문제의 발생 원인·검출 실패·임시 조치·영구 조치를 분리 |
| [Is/Is-Not Scoping](../../vendor/quality-engineering/skills/problem-solving/is-is-not-scoping/SKILL.md) | Is/Is-Not 비교로 문제 범위(제품·로트·라인·시점·위치·정도)를 정하고 맞지 않는 가설을 제거 |
| [5-Why Root Cause](../../vendor/quality-engineering/skills/problem-solving/5why-root-cause/SKILL.md) | 증상에서 계통 원인까지 각 단계를 근거로 검증하는 5-Why 원인 체인과 순환 논리 점검 |
| [Fishbone Analysis](../../vendor/quality-engineering/skills/problem-solving/fishbone-analysis/SKILL.md) | Ishikawa 특성요인도(6M)로 원인 후보를 빠짐없이 분류하고 검증할 후보를 고름 |
| [Superpowers Verification Before Completion](../../vendor/superpowers/skills/verification-before-completion/SKILL.md) | 완료·수정 성공 주장에 대응하는 실제 검증 근거 확인 |
| [Archify](../../vendor/archify/archify/SKILL.md) | 저장소 근거·요구사항·Mermaid로 아키텍처·워크플로·시퀀스·데이터 흐름·상태·ERD·클래스·트리·타임라인·워터폴 다이어그램과 한 페이지 설명서를 검증된 단독 HTML로 생성 |

## Integration notes

- **problem-solving**: 난이도에 맞는 참조만 읽는다. 필수 제약을 먼저 걸러내고 효과·비용·가역성·불확실성을 비교한다.
- **structured-root-cause-research**: 관찰·가정·추론을 구분한다. 5 Why의 단계 수나 단일 원인을 강제하지 않는다.
- **game-design**: Claude 전용 wire/hook 설정은 Pi에 적용하지 않는다. 저자의 디자인 선호를 보편 법칙으로 취급하지 않는다. 최신 게임 레퍼런스는 별도 검색·열람이 필요하다.
- **tao-validate-recipe-transfer**: 고정 정확도 차이·표본 수·한 배치 과적합 기준을 모든 모델의 합격선으로 적용하지 않는다. 분석만 요청했다면 학습·GPU 작업을 자동 시작하지 않는다.
  Required when executing: 진단 스크립트: Python 3, NumPy, Pillow; 실제 모델 실행: 대상 프로젝트의 프레임워크·모델·데이터·연산 환경.
- **8d-problem-solving**: 현물 격리·고객 통지·승인·현장 검증을 수행한 것처럼 보고하지 않는다. 프로세스·센서·SW 문제를 증거로 분리하고 작업 규모에 맞춰 8D를 축약한다.
- **is-is-not-scoping**: 확인하지 못한 Is/Is-Not 칸은 사실로 채우지 않고 확인할 데이터로 남긴다. 가설은 관찰된 차이를 설명하는지로 판단한다. 검사·측정 장비 가설을 그 장비가 만든 데이터만으로 배제하지 않는다.
- **5why-root-cause**: 각 Why 단계를 데이터·현물·로그 근거로 확인하고, 확인하지 못한 단계는 가설로 표시한다. 다섯 단계나 단일 원인을 강제하지 않는다. 발생 원인과 검출 실패(유출) 원인은 별도 체인으로 분석한다.
- **fishbone-analysis**: Fishbone의 항목은 원인 후보다. 확정 원인으로 보고하지 않고 판별 검증으로 좁힌다. 특정 교대·작업자 패턴은 가설로 다루고, 방법·설비·측정·SW 조건을 같은 기준으로 검토한다.
- **verification-before-completion**: 의미 있는 검증을 선택하고 결과의 실행 여부를 구분한다. 사소한 변경마다 전체 테스트를 강제하지 않는다.
- **archify**: 명령의 `bin/archify.mjs`는 이 스킬 디렉터리의 절대 경로로 바꿔 작업 디렉터리에서 실행한다(npm install 불필요). 산출물(`.archify/...`)은 사용자 프로젝트나 지정 위치에 두고 패키지 디렉터리에 쓰지 않는다. `finalize`의 browser-check는 실제 Chrome/Chromium(`ARCHIFY_CHROME` 또는 PATH의 google-chrome·chromium·chromium-browser)이 있어야 통과한다. 0이 아닌 종료는 실패로 보고하고 자동 검사 통과와 캡처·실제 시각 검토를 구분한다. `ARCHIFY_CHROME`가 이미 설정돼 있으면 그 값을 바꾸거나 다른 브라우저로 덮어쓰지 않는다. 설정이 없고 browser-check 오류가 `/snap/bin/chromium` 실행에서 임시 프로필(SingletonLock Permission denied)이나 페이지(ERR_FILE_NOT_FOUND)를 열지 못한 경우에만 snap 제한(비공개 /tmp와 홈의 숨김이 아닌 파일만 보임) 때문이므로, `mkdir -p "$HOME/snap/chromium/common/archify-tmp"` 뒤 같은 명령 앞에 `TMPDIR="$HOME/snap/chromium/common/archify-tmp"`를 붙여 한 번 다시 실행한다. 이 조건은 `/workbench doctor`가 점검한다. `ARCHIFY_CHROME_NO_SANDBOX=1`(브라우저 sandbox 해제)은 사용자가 명시적으로 원할 때만 쓴다. finalize·deliver는 GitHub Pages의 업데이트 매니페스트를 조회한다(`ARCHIFY_UPDATE_CHECK_DISABLED=1`로 끔). 번들 사본은 sources.lock.json의 commit에 고정되어 있으므로 업데이트 알림이 와도 skills CLI로 설치·갱신하지 않고 Workbench 원본 갱신 대상으로만 알린다. 원문의 explainer 모드 제안과 전역 규칙 파일(~/.claude/CLAUDE.md 등) 수정은 하지 않는다. 사용자가 명시적으로 원할 때만 Pi가 읽는 AGENTS.md 위치를 확인해 그 줄을 넣는다. 브랜드 마크는 요청된 것만 쓰고 개별 라이선스·상표 조건을 따른다.
  Required when executing: Node 18+ (번들 CLI); finalize·browser-check: Chrome·Chromium·Edge(`ARCHIFY_CHROME` 또는 Archify 탐색 위치; snap 브라우저는 홈 아래 TMPDIR); 업데이트 확인: 네트워크(선택).

Use `/workbench skill <id>` for an explicit one-request selection, or `/workbench use analysis` for a session-branch profile. The default `auto` mode relies on normal Pi skill discovery.
