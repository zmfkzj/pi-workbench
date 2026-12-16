---
name: wb-manufacturing
description: "제조업 SW 분석. 발생 원인·검출 실패·측정 신뢰성·현장 개선. 양산 불량·고객 클레임·품질 유출, 특정 로트·라인·설비·교대에서만 재현, 작업자별 검사 편차, 발생 원인과 검출 실패, 5-Why·Is/Is-Not·Fishbone(6M), 8D·G8D·고객 8D 보고서, DMAIC·Six Sigma, 게이지 R&R·공정능력·SPC, 측정 불확실성·측정법 비교, 검사 장비·센서·SW (defects, quality escapes, customer complaints, 8D reports, gauge R&R, SPC). Use for the manufacturing workflow; select only relevant bundled skills and their references."
---

# 제조업 SW 분석

Read the manufacturing and comparison sections of docs/WORKFLOWS.ko.md. Separate occurrence from escape and process/sensor/software failures. Check logs and missingness, calibration and uncertainty before causal claims. Use paired method comparison only for matched quantitative measurements, not as a replacement for gauge R&R. Scale 8D/DMAIC to the task. Use Is/Is-Not, 5-Why and Fishbone as evidence tools rather than mandatory forms, and 8D Report Writing only for a customer-facing report draft.

## Start here

산출물에 맞는 원문만 읽는다. 주 프로필에서만 다른 프로필을 참조한다. 요구 확인 외에는 지침이 부족할 때 아래 조건에 맞는 한 곳만 읽는다. 중복·연쇄 참조와 모드 전환은 피한다.

로트·교대 차이→`is-is-not-scoping`, 6M 분류→`fishbone-analysis`, 원인 사슬→`5why-root-cause`, 발생·유출 조사→`8d-problem-solving`, 고객 보고서→`8d-report-writing`, 작업자 편차·게이지 R&R→`dmaic`, 짝지은 정량 측정법 비교→`analytical-method-validation`.

기능·범위·완료 조건이 모호하거나 요구 충돌·우선순위가 미정일 때만 먼저 참조한다. 명확한 버그 수정·단순 변경·사실 조회는 건너뛴다. [wb-requirements](../wb-requirements/SKILL.md)

- 비전 장비라는 이유만으로는 참조하지 말고 라벨·FP/FN·임계값 평가가 필요할 때 → [wb-vision](../wb-vision/SKILL.md)
- 현장 재현을 넘어 검사 SW 패치까지 요청한 경우 → [wb-coding](../wb-coding/SKILL.md)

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
| [8D Problem Solving](../../vendor/quality-engineering/skills/problem-solving/8d-problem-solving/SKILL.md) | 제조 문제의 발생 원인·검출 실패·임시 조치·영구 조치를 분리 |
| [Is/Is-Not Scoping](../../vendor/quality-engineering/skills/problem-solving/is-is-not-scoping/SKILL.md) | Is/Is-Not 비교로 문제 범위(제품·로트·라인·시점·위치·정도)를 정하고 맞지 않는 가설을 제거 |
| [5-Why Root Cause](../../vendor/quality-engineering/skills/problem-solving/5why-root-cause/SKILL.md) | 증상에서 계통 원인까지 각 단계를 근거로 검증하는 5-Why 원인 체인과 순환 논리 점검 |
| [Fishbone Analysis](../../vendor/quality-engineering/skills/problem-solving/fishbone-analysis/SKILL.md) | Ishikawa 특성요인도(6M)로 원인 후보를 빠짐없이 분류하고 검증할 후보를 고름 |
| [8D Report Writing](../../vendor/quality-engineering/skills/documentation/8d-report-writing/SKILL.md) | 고객 제출용 8D 보고서(Ford 8D·BMW G8D·VW 등 OEM 양식)의 형식·근거·D0–D8 서술 점검 |
| [DMAIC](../../vendor/quality-engineering/skills/problem-solving/dmaic/SKILL.md) | 측정 체계와 기준선을 확인하고 개선 실험·관리 계획을 수립 |
| [Exploratory Data Analysis](../../vendor/research-agent-skills/skills/exploratory-data-analysis/SKILL.md) | 표 데이터 결측·이상치·중복 및 개체·그룹별 학습/평가 누수 점검 |
| [Uncertainty and Units](../../vendor/research-agent-skills/skills/uncertainty-and-units/SKILL.md) | 단위·측정 불확실성 예산과 상관 입력의 전파·근사 한계 검토 |
| [Analytical Method Validation](../../vendor/research-agent-skills/skills/analytical-method-validation/SKILL.md) | 동일 시료·제품의 정량 측정법 비교, 편향·일치 한계·동등성 평가 |

## Integration notes

- **problem-solving**: 난이도에 맞는 참조만 읽는다. 필수 제약을 먼저 걸러내고 효과·비용·가역성·불확실성을 비교한다.
- **structured-root-cause-research**: 관찰·가정·추론을 구분한다. 5 Why의 단계 수나 단일 원인을 강제하지 않는다.
- **8d-problem-solving**: 현물 격리·고객 통지·승인·현장 검증을 수행한 것처럼 보고하지 않는다. 프로세스·센서·SW 문제를 증거로 분리하고 작업 규모에 맞춰 8D를 축약한다.
- **is-is-not-scoping**: 확인하지 못한 Is/Is-Not 칸은 사실로 채우지 않고 확인할 데이터로 남긴다. 가설은 관찰된 차이를 설명하는지로 판단한다. 검사·측정 장비 가설을 그 장비가 만든 데이터만으로 배제하지 않는다.
- **5why-root-cause**: 각 Why 단계를 데이터·현물·로그 근거로 확인하고, 확인하지 못한 단계는 가설로 표시한다. 다섯 단계나 단일 원인을 강제하지 않는다. 발생 원인과 검출 실패(유출) 원인은 별도 체인으로 분석한다.
- **fishbone-analysis**: Fishbone의 항목은 원인 후보다. 확정 원인으로 보고하지 않고 판별 검증으로 좁힌다. 특정 교대·작업자 패턴은 가설로 다루고, 방법·설비·측정·SW 조건을 같은 기준으로 검토한다.
- **8d-report-writing**: 확인되지 않은 격리·검증·승인·고객 통지를 완료형으로 쓰지 않고, 근거가 없는 항목은 확인 필요로 표시한다. 보고서 초안과 점검까지만 한다. 고객 포털 제출·서명·통지는 사용자가 직접 수행한다. 원문의 OEM 양식 요건은 예시다. 실제 고객의 현행 양식과 필수 항목을 우선한다.
- **dmaic**: Cpk·GRR·표본 수·기간의 예시 기준을 일반 SW에 그대로 적용하지 않는다. 측정 불확실성과 공정 조건을 먼저 검증한다.
- **exploratory-data-analysis**: 계보·분할 단위를 확인한다. 추적 한도 도달 시 0건도 누수 없음이 아니다.
  Required when executing: 표 검사: Python 3.11+ 표준 라이브러리.
- **uncertainty-and-units**: 단위·상관·자유도 근거를 확인한다. 고정 횟수 모의 결과는 검증 인증이 아니다.
  Required when executing: 수치 CLI: Python 3.12+, pint, uncertainties, numpy, scipy.
- **analytical-method-validation**: 허용폭을 먼저 정한다. 평균 동등성만으로 개별 호환·규격 적합을 선언하지 않는다.
  Required when executing: Python 3.11+ 표준 라이브러리.

Use `/workbench skill <id>` for an explicit one-request selection, or `/workbench use manufacturing` for a session-branch profile. The default `auto` mode relies on normal Pi skill discovery.
