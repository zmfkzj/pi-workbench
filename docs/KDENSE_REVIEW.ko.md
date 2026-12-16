# K-Dense Scientific Agent Skills 도입 검토

**권장: 새 묶음을 설치하기보다 현재 스킬의 오류 검출과 회귀 테스트부터 선별 이식한다.** `pi-workbench@157ecdd`와 [K-Dense 2.72.0의 main 스냅샷](https://github.com/K-Dense-AI/scientific-agent-skills/tree/157fc7be3a4b6784821be0b58fa19d69b26990e0)을 비교했다. 아래 비교표는 변경 전 기준이다. 후속 반영은 다음과 같다.

## C안 선별 반영

- 기존 Kalaris 커밋을 유지하고 [교정 패치](../THIRD_PARTY_NOTICES.md#corrected-upstream-files) 0002·0004·0006에 반영했다. 5가지 반례는 모두 로컬 회귀 검사에 포함했다. 조회 오류는 빈 목록으로 보지 않고, 시뮬레이션의 기각 여부는 불리언만 받는다. 실패와 경고를 따로 세며 실패한 반복도 분모에 남긴다. 중복 실험군·유효하지 않은 날짜는 거부하고 기존 층별 시드 순서는 보존한다.
- EDA는 추적 한도 이후에도 이미 등록한 키의 중복을 세고, 잘린 검사에서 발견 사항이 없으면 `inconclusive_truncated_scan`을 표시한다. [공통 데이터·측정 도구](WORKFLOWS.ko.md#연구비전제조-공통-검사-기준)를 연구·비전·제조 프로필과 자동완성에 연결했다. 불확실성 행렬·유한 자유도 및 짝지은 측정법 비교는 수치 검사도 추가했다.
- [결과별 근거 평가](RESEARCH_EVIDENCE.ko.md#결과별-근거-평가)와 [계획 전환 절차](RESEARCH_SCENARIOS.ko.md)를 연결했다. `what-if-oracle`의 문서나 코드는 포함하지 않았다. 새 분야 스킬도 일괄 추가하지 않았다.
- [격리 테스트](../tests/research-environments.toml)는 Workbench에서 회귀 사례를 작성한 스킬만 다룬다. 최신판 테스트 묶음이나 설치 조건을 일괄 복사하지 않았다.

## 중복과 신규 범위

- 현재 번들의 [출처 목록](../vendor/research-agent-skills/third_party/upstream-manifest.json)은 전문 스킬 280개 중 159개가 K-Dense `65d6e786832e`에서 Kalaris를 거쳐 왔다고 기록한다. 최신판의 `skills/<이름>/SKILL.md` 177개 중 정확히 같은 159개 이름이 Workbench에도 있다. 이름이 같아도 파일이 같다는 뜻은 아니다.
- 차집합 18개 중 13개는 기준 리비전 이후 추가됐고 5개는 이전에도 있었으나 현재 번들에 없다. `docx`, `pdf`, `pptx`, `xlsx`는 [2.72.0에서 제거](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/README.md#whats-new-in-2720)됐다.
- 두 리비전의 Git 트리를 대조하고 최신 `skills/`·`tests/`의 파일 2,395개를 해당 커밋의 Git blob과 대조했다. 최신판의 공통 이름 159개 아래 `.py` 510개 중 현재판과 같은 경로·내용은 119개, 내용 차이는 381개, 현재판에 없는 경로는 10개다. 여기에는 Kalaris와 Workbench의 수정도 포함된다. 차이 전체를 개선으로 보지 않는다.

## 같은 입력으로 확인한 이식 후보

네트워크와 사용자 파일을 분리한 임시 환경에서 양쪽 스킬을 읽기 전용으로 두고 Python 3.12.15, NumPy 2.5.5, pandas 3.1.2로 각 함수를 호출했다. 아래는 소규모 비교이며 원본 전체 테스트나 실제 서비스 호출 결과가 아니다. 링크는 해당 시점의 테스트와 구현이다.

| 우선순위 · 후보 | 입력 | Workbench `157ecdd` | K-Dense `157fc7be` |
|---|---|---|---|
| 1 · [paper-lookup](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/tests/paper-lookup/test_scripts.py#L554-L559) | `{"error":"request rejected"}`를 Europe PMC·OpenAlex·Crossref·공통 rxiv 파서에 전달 | 4개 모두 빈 레코드 목록 반환 | 4개 모두 오류로 거부. 실제 검색 0건과 분리 가능 |
| 1 · [statistical-power](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/statistical-power/scripts/simulate_power.py#L92-L140) | `simulate_power(lambda n,rng: .8, 30, n_sims=5)`로 불리언 대신 실수 전달 | 0이 아닌 값을 모두 기각으로 세어 `1.0` | `TypeError`. 올바른 `False` 대조군은 양쪽 모두 0. 수렴 실패와 경고도 분리 기록할 수 있음 |
| 1 · [exploratory-data-analysis](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/tests/exploratory-data-analysis/test_scripts.py#L190-L208) | 고유 ID 200,001개를 train에 두고 첫 ID의 같은 값을 test와 train에 한 번씩 추가. `max_rows=201000`, 실제 추적 상한 200,000 | 중복 0건, 분할 간 동일 ID 0건 | 중복 1건, 분할 간 동일 ID 1건. 양쪽 모두 `tracking_truncated=true`이므로 미추적 ID까지 보증하지 않음 |
| 2 · [experimental-design](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/experimental-design/scripts/randomization.py#L39-L65) | `block_randomization(4, arms=['A','A'])` | 모든 단위를 A로 배정 | 중복된 군 이름을 거부 |
| 2 · [scientific-writing](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/scientific-writing/scripts/_common.py#L195-L202) | 나머지 필드를 채운 합성 출처의 `verified_on=2026-02-30` | 형식만 맞으면 통과 | `INVALID_VERIFICATION_DATE`. `2026-02-28`은 양쪽 통과 |

**통째 교체하지 않을 이유:** 층 입력 `['B','A'] * 4`, `seed=1`에서 양쪽 모두 원래 순서를 유지하지만 5–8번째 배정은 달랐다. 층별 난수 시드 배정 순서가 다르다. 기존 재현성이 필요하면 중복·결측 방어만 가져온다. 원고의 한글 NFC 해시와 `--strict`, 조회 오류의 키 보호, 기존 DOI 보고서 정책도 유지한다. K-Dense `experimental-design`의 `pydoe`와 현재 `pyDOE3`는 같은 설치 명령이 아니다.

## 연구 절차와 검증 체계

- **연구 판단을 개선하려면:** [scientific-critical-thinking의 검토 절차](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/scientific-critical-thinking/SKILL.md#appraisal-workflow)를 [근거 추적](RESEARCH_EVIDENCE.ko.md)에 연결한다. 같은 표본을 쓴 여러 논문을 독립 재현으로 세지 않고, 보고 누락과 미수행을 구별한다. 연구 전체에 점수 하나를 매기는 대신 결과별로 판단을 바꿀 근거와 한계를 적는다.
- **품질을 유지하려면:** [스킬별 테스트 의존성 목록](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/tests/skill-requirements.toml)과 [구조 검사](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/tests/_contract/structure.py#L43-L57)를 참고한다. 공통 스킬 중 최신판에 `scripts/`가 있는 105개 모두 의존성 목록에 있다. 코드 블록의 실제 실행 경로도 검사하고, 스킬별 환경은 테스트할 때만 따로 만든다. 이 목록은 최신판 테스트용이지 현재판의 설치 잠금 파일이 아니다.
- **제조·비전 데이터에 우선 연결할 기존 스킬:** `exploratory-data-analysis`로 데이터 분할·중복을 먼저 확인하고, 계측 문제에는 `uncertainty-and-units`와 `analytical-method-validation`을 선택적으로 연결한다. 최신판에는 상관 입력과 유한 자유도의 부적절한 결합, 비유한 수와 잘못된 동등성 한계를 거부하는 검사가 추가됐다. 이 두 도구는 코드 비교만 했고 별도 수치 검증은 하지 않았다.

## 신규 스킬은 수요가 있을 때만

- 배터리 시험 곡선을 해석한다면 [pybamm](https://github.com/K-Dense-AI/scientific-agent-skills/tree/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/pybamm), 합금 상평형을 다룬다면 [pycalphad](https://github.com/K-Dense-AI/scientific-agent-skills/tree/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/pycalphad)가 후보이다. 후자는 실제 재료에 맞는 별도 열역학 데이터베이스와 사용 권한이 필요하다. 그 외 신규 11개는 `cantera`, `cellprofiler`, `flowkit`, `mageck`, `marine-carbonate-chemistry`, `nmrglue`, `nwb-conversion`, `primer-design`, `qiime2-amplicon`, `relion`, `tellurium`이다. 이 목록은 분야 분류이며 실행 검증이나 일괄 도입 권고가 아니다.
- 기존 미포함 5개 중 [what-if-oracle](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/what-if-oracle/SKILL.md#license-and-adaptation)은 연구 계획의 조건별 대응에 적합하지만 **CC BY-NC-SA 4.0**이다. 원문 번들 대신 기존 질문 재정의 뒤에 ‘어떤 관찰이면 현재 계획을 포기하거나 바꿀 것인가?’라는 자체 의사결정 항목을 두는 편이 낫다. `deepspot-m`은 비상업 조건, `glycoengineering`, `phylogenetics`, `primekg`는 frontmatter가 `Unknown`이므로 개별 권리를 먼저 확인한다. 루트 MIT만으로 모든 자료의 재배포를 단정하지 않는다.

도입 결정 시 먼저 위 반례를 로컬 테스트에 고정하고, 기능별 최소 변경만 별도 검토한다. upstream 코드나 테스트를 실제로 편입한다면 Kalaris 기반 파일과 직접 도입 파일의 출처·허가·커밋을 구분해 기록한다.
