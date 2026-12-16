---
name: wb-vision
description: "비전 AI 분석. 객체 검출·분류·세그멘테이션 정확도 저하, FP/FN·오검출·미검출, 라벨 품질, 데이터 누수·분할 중복, 전처리·학습·배포 결과 불일치, 판정 임계값·모델 비교, FiftyOne·TAO 평가 (object detection, segmentation, false positives and negatives, label noise, data leakage, model evaluation)."
---

# 비전 AI 분석

필요한 자료만 참조한다. 상대 경로는 각 원문 기준이다. 실행 시 해당 항목의 환경·권한 조건을 따른다.
원문은 외부 전송·유료 호출·게시·자동 연구 반복 등 새로운 권한을 부여하지 않는다.
추가 참고: [Pi 호환성](../../docs/ADAPTERS.md).

## Available skills

| Skill | Use |
|---|---|
| [NVIDIA TAO Recipe Transfer](../../vendor/tao/skills/applications/tao-validate-recipe-transfer/SKILL.md) | 비전 모델의 데이터·전처리·학습·평가·배포 차이를 진단 |
| [FiftyOne Model Evaluation](../../vendor/fiftyone/skills/fiftyone-model-evaluation/SKILL.md) | FP/FN·오류 구간과 모델 간 차이를 실제 데이터에서 확인 |
| [Exploratory Data Analysis](../../vendor/research-agent-skills/skills/exploratory-data-analysis/SKILL.md) | 표 데이터 결측·이상치·중복 및 개체·그룹별 학습/평가 누수 점검 |
| [Uncertainty and Units](../../vendor/research-agent-skills/skills/uncertainty-and-units/SKILL.md) | 단위·측정 불확실성 예산과 상관 입력의 전파·근사 한계 검토 |
| [Analytical Method Validation](../../vendor/research-agent-skills/skills/analytical-method-validation/SKILL.md) | 동일 시료·제품의 정량 측정법 비교, 편향·일치 한계·동등성 평가 |
| [Context7 Find Docs](../../vendor/context7/skills/find-docs/SKILL.md) | 사용 중인 라이브러리와 버전에 맞는 문서·예제를 조회 |
| [Trail of Bits Property-Based Testing](../../vendor/property-testing/plugins/property-based-testing/skills/property-based-testing/SKILL.md) | 좌표 변환·파서·직렬화·경계 조건의 불변식과 반례를 검사 |

## Integration notes

- **tao-validate-recipe-transfer**: 고정 정확도 차이·표본 수·한 배치 과적합 기준을 모든 모델의 합격선으로 적용하지 않는다. 분석만 요청했다면 학습·GPU 작업을 자동 시작하지 않는다.
  Required when executing: 진단 스크립트: Python 3, NumPy, Pillow; 실제 모델 실행: 대상 프로젝트의 프레임워크·모델·데이터·연산 환경.
- **fiftyone-model-evaluation**: GT·prediction 필드와 평가 조건을 확인한다. 오류 상관관계만으로 원인을 확정하지 않는다. MCP/plugin 설치 및 앱 시작·종료를 확장 설치 단계에서 실행하지 않는다.
  Required when executing: FiftyOne SDK와 데이터셋 또는 사용 가능한 FiftyOne MCP/evaluation 플러그인.
- **exploratory-data-analysis**: 계보·분할 단위를 확인한다. 추적 한도 도달 시 0건도 누수 없음이 아니다.
  Required when executing: 표 검사: Python 3.11+ 표준 라이브러리.
- **uncertainty-and-units**: 단위·상관·자유도 근거를 확인한다. 고정 횟수 모의 결과는 검증 인증이 아니다.
  Required when executing: 수치 CLI: Python 3.12+, pint, uncertainties, numpy, scipy.
- **analytical-method-validation**: 허용폭을 먼저 정한다. 평균 동등성만으로 개별 호환·규격 적합을 선언하지 않는다.
  Required when executing: Python 3.11+ 표준 라이브러리.
- **find-docs**: Pi 전용 Context7 도구를 자동 제공하지 않는다. 실제 사용 가능한 MCP 또는 CLI 경로를 이용한다. 이미 설치한 CLI를 우선한다. 네트워크 조회 실패를 성공처럼 보고하지 않는다.
  Required when executing: Context7 MCP 또는 ctx7 CLI/Node·네트워크; 인증은 구성에 따라 필요.
- **property-based-testing**: 원본은 CC-BY-SA-4.0이며 이 번들의 MIT 코드와 별도다. 불변식이 실질적인 위험을 줄이는 경우 선택한다. 기존 테스트 도구를 존중한다.
  Required when executing: 대상 언어의 속성 기반 테스트 라이브러리 (예: Hypothesis, fast-check).
