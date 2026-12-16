---
name: wb-research
description: "연구·학술. 가설·문헌·실험 설계·통계·논문 작성·인용 검증·심사 대응과 280개 분야별 연구 스킬. 연구 방향·문제 재정의·계획 전환 조건, 근거 평가, 문헌 조사·체계적 문헌고찰·PRISMA, 가설·실험 설계, 표본 수·검정력, 탐색적 데이터 분석·측정 불확실성, 논문 작성·그림·LaTeX·arXiv, 한글 서지·DOI·인용 검증·주장 근거 추적, 연구비·동료 심사·리뷰 답변, 단일세포·화학정보학·양자·천문·ML (research directions, reframing, contingency planning, literature review, experimental design, sample size, power analysis, EDA, statistics, paper writing, evidence audit, grants, peer review and responses). Use for the research workflow; select only relevant bundled skills and their references."
---

# 연구·학술

Use the research table in docs/WORKFLOWS.ko.md; stop at the requested output. Pi adapters: Research formulation only for new directions, stalls or reframing; Research scenarios for uncertain plan changes. Skip both for translation, summaries or fixed calculations. Keep Korean originals, claim IDs, source locations and limits. Separate lookup, support and independent replication. No paid calls, uploads, loops or submission without permission.

## Start here

산출물에 맞는 원문만 읽는다. 주 프로필에서만 다른 프로필을 참조한다. 요구 확인 외에는 지침이 부족할 때 아래 조건에 맞는 한 곳만 읽는다. 중복·연쇄 참조와 모드 전환은 피한다.

방향→`scientific-brainstorming`, 문헌→`literature-review`, 가설→`hypothesis-generation`, 설계→`experimental-design`, 표본 수→`statistical-power`, 분석→`statistical-analysis`, 작성→`scientific-writing`, 인용→`citation-verification`.

기능·범위·완료 조건이 모호하거나 요구 충돌·우선순위가 미정일 때만 먼저 참조한다. 명확한 버그 수정·단순 변경·사실 조회는 건너뛴다. [wb-requirements](../wb-requirements/SKILL.md)

1. Read the applicable sections of [workflow guidance](../../docs/WORKFLOWS.ko.md) and [Pi adapters](../../docs/ADAPTERS.md).
2. Choose only the skills needed for this request from the table below; do not read every skill.
3. Read the original skill from its linked path. Resolve its scripts and references relative to that original file, not this routing skill or the project directory.
4. Apply the integration notes below and the user's scope. Existing authorization and the user's language take precedence over upstream generic process examples.
5. Report what was actually researched, changed, generated and verified. A missing provider does not become an available tool by reading a skill.

## Indexes

- [Research Agent Skills index](../../vendor/research-agent-skills/skills/research-agent-skills/references/catalog.md) (package path `vendor/research-agent-skills/skills/research-agent-skills/references/catalog.md`): read or grep by field/tool, then read vendor/research-agent-skills/skills/<name>/SKILL.md for the chosen specialist.

## Available skills

| Skill | Use |
|---|---|
| [Research Agent Skills Index](../../vendor/research-agent-skills/skills/research-agent-skills/SKILL.md) | 280개 전문 연구 스킬 색인에서 분야·산출물에 맞는 최소 스킬 조합을 선택 |
| [Hypothesis Generation](../../vendor/research-agent-skills/skills/hypothesis-generation/SKILL.md) | 관찰에서 검증 가능한 가설·경쟁 설명·판별 예측·사전등록 계획을 도출 |
| [Scientific Brainstorming](../../vendor/research-agent-skills/skills/scientific-brainstorming/SKILL.md) | 가정·평가 기준·반론을 드러내는 연구 아이디어 발상과 우선순위 결정 |
| [Scientific Critical Thinking](../../vendor/research-agent-skills/skills/scientific-critical-thinking/SKILL.md) | 연구 주장과 근거 품질, 편향·교란·근거 등급(GRADE 등) 평가 |
| [Literature Review](../../vendor/research-agent-skills/skills/literature-review/SKILL.md) | PubMed·arXiv 등 검색, 선별, 종합, 인용 검증을 거친 체계적·범위 문헌고찰 |
| [Paper Lookup](../../vendor/research-agent-skills/skills/paper-lookup/SKILL.md) | 18개 학술 API로 논문·인용·오픈액세스 원문을 재현 가능한 출처와 함께 조회 |
| [Systematic Review (PRISMA 2020)](../../vendor/research-agent-skills/skills/systematic-review-prisma/SKILL.md) | PRISMA 2020 프로토콜·검색식·중복 제거·선별·비뚤림 평가·흐름도 작성 |
| [Database Lookup](../../vendor/research-agent-skills/skills/database-lookup/SKILL.md) | 공개 데이터베이스 API를 명시한 엔드포인트·필터·출처로 재현 가능하게 조회 |
| [Exploratory Data Analysis](../../vendor/research-agent-skills/skills/exploratory-data-analysis/SKILL.md) | 표 데이터 결측·이상치·중복 및 개체·그룹별 학습/평가 누수 점검 |
| [Uncertainty and Units](../../vendor/research-agent-skills/skills/uncertainty-and-units/SKILL.md) | 단위·측정 불확실성 예산과 상관 입력의 전파·근사 한계 검토 |
| [Analytical Method Validation](../../vendor/research-agent-skills/skills/analytical-method-validation/SKILL.md) | 동일 시료·제품의 정량 측정법 비교, 편향·일치 한계·동등성 평가 |
| [Experimental Design](../../vendor/research-agent-skills/skills/experimental-design/SKILL.md) | 데이터 수집 전 무작위화·블록화·요인 설계·DOE 배치 설계 |
| [Statistical Power](../../vendor/research-agent-skills/skills/statistical-power/SKILL.md) | 표본 수·검정력·최소 검출 효과 크기 계산과 시뮬레이션 검정력 |
| [Statistical Analysis](../../vendor/research-agent-skills/skills/statistical-analysis/SKILL.md) | 검정 선택·가정 점검·효과 크기·베이즈 대안·APA 형식 보고 |
| [Scientific Writing](../../vendor/research-agent-skills/skills/scientific-writing/SKILL.md) | 근거 출처·보고 지침·저자 책임을 추적하는 원고 작성·수정·점검 |
| [Scientific Visualization](../../vendor/research-agent-skills/skills/scientific-visualization/SKILL.md) | 정확하고 접근성 있는 출판용 그림 설계·불확실성 표시·색 대비·내보내기 점검 |
| [Unslop Academic Writing](../../vendor/research-agent-skills/skills/unslop-academic-writing/SKILL.md) | 학술 문장의 상투어·과잉 수식·모호한 주장 제거 |
| [Citation Verification](../../vendor/research-agent-skills/skills/citation-verification/SKILL.md) | Crossref·OpenAlex·arXiv로 참고문헌의 실재와 메타데이터 일치를 검증 |
| [Reproducibility Statement](../../vendor/research-agent-skills/skills/reproducibility-statement/SKILL.md) | 데이터·코드 공개, 재현성 체크리스트, CRediT·이해 상충·AI 사용 고지 작성 |
| [Venue Templates](../../vendor/research-agent-skills/skills/venue-templates/SKILL.md) | 학술지·학회·포스터·연구비 양식과 번들 LaTeX 템플릿으로 투고 형식 준비 |
| [arXiv Submission](../../vendor/research-agent-skills/skills/arxiv-submission/SKILL.md) | arXiv 투고용 TeX 소스 정리·비공개 주석 제거·분류·버전 관리 준비 |
| [Research Grants](../../vendor/research-agent-skills/skills/research-grants/SKILL.md) | NSF·NIH·DOE·DARPA·NSTC 연구비 제안서의 목표·의의·예산·일정 작성 |
| [Peer Review](../../vendor/research-agent-skills/skills/peer-review/SKILL.md) | 근거 기반 동료 심사 초안, 방법·통계·재현성·윤리·인용 점검 |
| [Rebuttal and Response to Reviewers](../../vendor/research-agent-skills/skills/rebuttal-and-response-to-reviewers/SKILL.md) | 심사 의견 분류와 항목별 답변·반박·수정 추적 |
| [Autoresearch](../../vendor/research-agent-skills/skills/autoresearch/SKILL.md) | 내부·외부 두 루프로 실험 반복과 연구 방향 조정을 관리하는 자율 연구 운영 |

## Integration notes

- **research-agent-skills**: 색인(패키지 경로 vendor/research-agent-skills/skills/research-agent-skills/references/catalog.md)에서 선택한 형제 폴더 vendor/research-agent-skills/skills/<name>/SKILL.md를 읽는다. 별도 설치하지 않는다.
- **hypothesis-generation**: 가설을 사실로 쓰지 않는다. 판별 예측과 기각 조건을 함께 남긴다. 새 방향·정체·재정의에만 Pi adapters의 Research formulation을 먼저 적용한다. 목표·제약과 질문 ID를 가설에 연결한다.
  Required when executing: Python 3.11+ (번들 CLI 실행 시, 표준 라이브러리).
- **scientific-brainstorming**: 새 방향·정체·재정의는 Research formulation, 계획 전환 조건은 Research scenarios를 따른다. 단순 번역·계산은 제외한다.
  Required when executing: Python 3.11+ (번들 CLI 실행 시, 표준 라이브러리).
- **scientific-critical-thinking**: 결과별 원문 위치·표본 중복·편향·적용 범위를 평가한다. 보고 누락과 미수행을 구분한다.
  Required when executing: 선택: scientific-schematics 그림 생성에는 OPENROUTER_API_KEY·OpenRouter 네트워크 접근(유료 API).
- **literature-review**: parallel-cli·OpenRouter·AI 그림은 필수가 아니다. 외부 전송·유료 사용은 별도 승인 범위에서만 한다. 이 스킬의 resolved는 DOI 조회일 뿐이다. 검색 문자열·날짜·결과 수를 기록한다. 읽지 않은 논문을 읽었다고 쓰지 않는다.
  Required when executing: DOI 조회: Python 3, requests, 네트워크; 선택: parallel-cli, OpenRouter, PDF용 Pandoc·XeLaTeX.
- **paper-lookup**: 조회 실패·속도 제한을 결과 없음으로 보고하지 않는다. API 키 값은 출력하지 않는다.
  Required when executing: 네트워크·curl; Python 3.11+; 선택: NCBI_API_KEY, S2_API_KEY, CORE_API_KEY, OPENALEX_API_KEY.
- **systematic-review-prisma**: 계획과 실제 선별을 분리한다. --summary로 출처·제거 사유를 보존하고 dedup_review를 검토한다. 등록은 사용자가 수행한다.
  Required when executing: Python 3.9+ (번들 스크립트); 선택: Graphviz.
- **database-lookup**: 일반 지식으로 추정한 값을 조회 결과처럼 쓰지 않는다. 조회 시점·버전·쿼리를 남긴다.
  Required when executing: 네트워크; 데이터베이스별 선택 API 키(예: NCBI_API_KEY, FRED_API_KEY).
- **exploratory-data-analysis**: 계보·분할 단위를 확인한다. 추적 한도 도달 시 0건도 누수 없음이 아니다.
  Required when executing: 표 검사: Python 3.11+ 표준 라이브러리.
- **uncertainty-and-units**: 단위·상관·자유도 근거를 확인한다. 고정 횟수 모의 결과는 검증 인증이 아니다.
  Required when executing: 수치 CLI: Python 3.12+, pint, uncertainties, numpy, scipy.
- **analytical-method-validation**: 허용폭을 먼저 정한다. 평균 동등성만으로 개별 호환·규격 적합을 선언하지 않는다.
  Required when executing: Python 3.11+ 표준 라이브러리.
- **experimental-design**: 실험 수행·윤리 승인·측정 결과를 만들어내지 않는다. 설계의 가정과 제약을 밝힌다.
  Required when executing: Python 3.10+, numpy, pandas, pyDOE3 (프로젝트 환경에 설치).
- **statistical-power**: 표본 단위·효과 크기 출처·단측 방향을 밝히고 산출 n의 검정력을 역산한다. 가정 부족·목표 미달이면 확정하지 않는다.
  Required when executing: Python 3.10+, statsmodels, scipy, pingouin, numpy, matplotlib; 선택: lifelines.
- **statistical-analysis**: 실제 데이터로 실행한 분석과 예시·계획을 구분한다. 유의성을 인과의 증거로 쓰지 않는다.
  Required when executing: Python 3.10+, numpy, pandas, scipy, matplotlib, seaborn, statsmodels, pingouin>=0.6; 선택: pymc, arviz.
- **scientific-writing**: 원고 언어와 투고처 규칙을 우선한다. 근거 감사는 C/E ID·원문 위치를 기록하고 audit_claims.py --strict로 변경을 점검한다. 미확인 내용을 만들지 않는다.
  Required when executing: Python 3.11+ (번들 CLI 실행 시, 표준 라이브러리).
- **scientific-visualization**: 사용자 작업 공간에 출력 상위 폴더를 먼저 준비한다. 실제 그림을 열지 않았다면 시각 검수는 미완료다.
  Required when executing: Python 3.11+, uv; 필요 시 Matplotlib, Pillow, pypdf; Plotly 정적 내보내기는 Chrome/Chromium.
- **unslop-academic-writing**: 영어 전용 점수다. 한국어는 점수 없이 전후 의미·수치·단위·인용·주장 강도를 직접 대조한다.
  Required when executing: Python 3.9+ (scripts/slop_check.py).
- **citation-verification**: 한글 원제를 보존한다. doi-only는 식별자 조회, verified는 서지 일치뿐이다. 본문 근거는 따로 확인하고 조회 실패는 미확인으로 남긴다.
  Required when executing: Python 3.9+; api.crossref.org·api.openalex.org·export.arxiv.org 네트워크 접근.
- **reproducibility-statement**: 실제로 공개·보관하지 않은 데이터·코드·DOI를 공개했다고 쓰지 않는다.
- **venue-templates**: 번들 출판사·학회 템플릿은 각자의 조건을 따른다. 현재 페이지·익명화 규칙은 투고처의 최신 공식 안내로 확인한다.
  Required when executing: Python 3.11+ (보조 스크립트); 선택: LaTeX, Poppler.
- **arxiv-submission**: 실제 업로드·공개는 사용자가 요청하고 수행한다. 준비 결과와 게시를 구분한다.
  Required when executing: Python 3.9+ (점검 스크립트); .bbl 생성용 TeX.
- **research-grants**: 기관 규정은 현재 공모 안내로 확인한다. 예비 결과·협력 확약을 만들어내지 않는다.
  Required when executing: 선택: scientific-schematics 그림 생성에는 OPENROUTER_API_KEY·OpenRouter 네트워크 접근(유료 API).
- **peer-review**: 권한 있는 심사에만 사용하고 기밀 원고를 외부 서비스에 보내지 않는다.
  Required when executing: Python 3.11+ (번들 CLI 실행 시, 표준 라이브러리).
- **rebuttal-and-response-to-reviewers**: 수행하지 않은 추가 실험이나 수정을 완료했다고 쓰지 않는다.
- **autoresearch**: Pi에 /loop·cron을 가정하지 않는다. 반복·예약·커밋·공개는 명시적 승인과 권한 내에서만 한다. 중단 요청을 우선한다.
  Required when executing: 실험 대상 런타임·데이터·연산 자원; 선택: arxiv, semanticscholar Python 패키지.

Use `/workbench skill <id>` for an explicit one-request selection, or `/workbench use research` for a session-branch profile. The default `auto` mode relies on normal Pi skill discovery.
