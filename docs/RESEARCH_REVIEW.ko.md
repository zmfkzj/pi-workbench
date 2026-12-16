# 연구 스킬 재검토 — 배포 상태와 연구 결과의 신뢰성

검토 기준: `pi-workbench@16c0a2a`, `KalarisLabs/research-agent-skills@b0ee35abfd7e26428846fbd84f282114560a5fbd` 및 Workbench의 참조 경로 교정 패치. 파일 위치는 별도 표시가 없으면 `vendor/research-agent-skills/skills/` 기준이다.

## 후속 변경 — C안 적용

아래 원 검토의 재현 결과와 줄 번호는 **수정 전** 기준이다. [현재 선택표](WORKFLOWS.ko.md#research--연구학술), [근거 추적](RESEARCH_EVIDENCE.ko.md), [배포 패치](../THIRD_PARTY_NOTICES.md#corrected-upstream-files)를 함께 본다.

| 원 검토 번호 | 반영한 동작과 호환성 | 회귀 검사 (`tests/`) |
|---|---|---|
| 1–4 | 원고·기존 보고서 덮어쓰기 거절, 오류·쿼리 인증 정보 보호. 문헌고찰 JSON은 `verified/failed` 대신 `resolved/unconfirmed`로 조회만 표시. 서지 검증은 DOI 단독·제안·미확인을 성공으로 세지 않음 | `research_citations.py`, `research_safety.py` |
| 5–6 | 선별 CSV·요약에 출처 ID, 행, 제거 사유, 충돌 검토 표시. 기존 파일 재사용 금지. 0건과 누락 구분, 불일치 시 도표 출력 전 중단 | `research_prisma.py` |
| 7–10 | 방향별 검정력·표본 수·최소 검출 효과, 목표 미달 시 예외, 층별 ID 보존, 검정 불능과 가정 위반 분리, Welch 명시 | `research_statistics.py` |
| 11·14 | 유니코드 그래프 노드와 노트 구분. 영문 린터에서 한글 포함 시 점수 없음·종료 2, 문장별 수동 대조 | `research_korean.py` |
| 12–13 | 논문 색인은 루트를 고정. 옮긴 폴더나 루트 이력 없는 기존 DB에는 새 `--db`로 재색인. 기본 TeX 주 문서와 `.bbl` 경로 일치 검사 | `research_safety.py` |
| 15 | 누락된 실행 의존성과 원본 저장소 전용 도구를 안내. 280개에 임의로 설치 조건을 채우거나 자동 설치하지 않음 | `research-skills.test.mjs` |
| 단계 인계 | 기존 양식에 선택적 `audit_claims.py --strict` 추가. 출처 위치·열람 선언·주장 해시·근거 목록을 검사 | `research_evidence.py` |

## 원 검토 결과

**판정: 현재의 색인 구조는 유지하되, 원고·키 보호와 연구 결과 검증을 먼저 고친다.** Pi는 요청한 스킬을 올바로 전달했다. 문제는 전달된 스킬의 일부 실행 도구가 잘못된 결과에도 성공을 반환하거나 입력을 변경한다는 점이다. 특히 인용 검증, 문헌 선별, 표본 설계에서는 종료 코드만으로 결과를 채택하면 안 된다.

## 지금 피해야 할 작업

- `literature-review`의 `verify_citations.py`에는 유일한 원고 사본을 넘기지 않는다. `paper-lookup`의 `paginate.py`는 키·연락처가 붙는 요청에 사용하지 않는다. 정상 로그가 가려져 있어도 오류 로그는 다르다.
- 문헌은 원본 내보내기 파일을 유지하고 자동 제거 목록을 대조한다. DOI 해석, 서지 일치, 본문이 실제 주장을 지지하는지는 별도 판정한다. 한국어 서지는 원문 그대로 대조한다.
- 표본 설계는 독립 계산으로 검산한다. 단측 상관 검정과 목표 검정력 미달 상태의 자동 표본 수를 그대로 사용하지 않는다. 층화 배정표는 입력 단위와 일대일 대응을 확인한다.

## 확인한 범위

| 층 | 확인한 것 | 확인하지 않은 것 |
|---|---|---|
| 번들 전체 | 색인 1개와 전문 스킬 280개의 YAML 이름·설명, 색인 중복·누락, 배포 파일·무결성·링크 검사. `skills/` 아래 파일 2,414개, 출처·라이선스 포함 2,419개. Python 파일 516개 모두 3.14에서 메모리 내 컴파일 성공 | 전체 본문의 과학적 타당성, 모든 스크립트의 실행·구버전 호환성 |
| Pi 통합 | `npm run check` 성공, `npm test` 94개 통과·건너뜀 0. Pi 1.10.0에서 `tests/pi-loader.mjs`, `tests/pi-session.mjs`, `tests/pi-editor.mjs` 통과. 8개 라우터, 로드 진단·확장 오류 0, 모의 모델에 연구 프로필과 단일 선택 전달 확인 | 실제 모델의 자동 선택률·답변 품질, OMP |
| 연구 절차 | 직접 선택 항목 22개의 역할·안내·의존성 대조. 그중 Python이 있는 15개 스킬에서 각각 대표 경로 실행. 색인을 통해서만 찾는 스킬도 아래 일부 사례 실행 | 60개 핵심 Python 파일 전부의 동작, 유료 서비스·실제 학술 API·제출·클라우드·임상 판단·분야별 실험 |

환경: Node 24.21.0, Python 3.14.4 및 별도 임시 환경의 3.12.15. NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, statsmodels 0.14.6, Pingouin 0.7.0, pyDOE3 1.6.2, Matplotlib 3.11.2. 합성 자료와 임시 디렉터리만 사용했다. 네트워크 오류와 서지 레코드는 로컬 대역으로 주입했다. 실제 인증 정보나 외부 논문을 검증한 결과가 아니다.

| 원본 색인 분류 | 전문 스킬 | 그중 직접 선택 | Python 포함 스킬 | Python 파일 |
|---|---:|---:|---:|---:|
| Academic writing | 44 | 13 | 19 | 72 |
| Research methods | 39 | 6 | 22 | 95 |
| Machine learning | 86 | 1 | 16 | 79 |
| Artificial intelligence | 27 | 0 | 4 | 4 |
| Biology | 44 | 0 | 31 | 130 |
| Chemistry | 12 | 0 | 5 | 21 |
| Medicine | 7 | 0 | 6 | 42 |
| Physics | 10 | 0 | 6 | 39 |
| Figures and slides | 11 | 1 | 8 | 34 |
| **합계** | **280** | **21** | **117** | **516** |

직접 선택 22개는 **전문 스킬 21개 + 색인 1개**다. 나머지 259개가 자동완성에 없는 것은 누락이 아니다. `tests/research-skills.test.mjs`의 8개 테스트는 패키징·연결을 검사하며 아래의 결과값을 검산하지 않는다.

## 우선 차단: 원고와 인증 정보

### 1. 원고가 검증 보고서로 바뀐다

`literature-review/scripts/verify_citations.py:215–217`은 입력 경로 문자열의 `.md`를 바꿔 출력 경로를 만든다. `.md`가 없는 경로에서는 입력과 출력이 같다. DOI가 없는 임시 `paper.MD`에 실행했더니 원고가 0건짜리 JSON으로 대체되고 종료 코드가 0이었다. `.txt`도 같은 경로를 탄다.

**통과 기준:** 확장자가 다르더라도 원본 바이트는 불변이어야 한다. 파일명에서만 별도 보고서 경로를 만들고 같은 파일이나 기존 결과를 덮어쓰지 않는다. 소문자·대문자·확장자 없음·출력 충돌을 각각 검사한다.

### 2. OpenAlex 조회 실패 때 API 키와 이메일이 오류 출력에 남는다

`paper-lookup/scripts/paginate.py:75–88, 199–209, 338–349`는 진행 로그에는 `redact_url()`을 적용하지만 `fetch()`의 예외에는 원본 URL을 붙인다. 가짜 키와 이메일을 설정하고 `urlopen`이 `URLError('offline')`을 내게 했다. `--verbose`의 요청 줄은 `REDACTED`였지만 바로 다음 stderr 줄에는 가짜 키와 이메일이 들어 있었다. HTTP 오류와 JSON 해석 실패도 코드상 원본 URL을 사용한다.

**통과 기준:** 정상·오류·재시도·저장 파일 어디에도 가짜 비밀값이 남지 않아야 한다. 오류는 정제된 경로와 상태 위주로 남기고 응답 본문·예외 원문·직접 전달된 쿼리의 민감 정보도 검사한다. 이번에 실제 키가 유출됐다는 뜻은 아니다.

## 연구 결론을 바꾸는 문제

| 번호 · 위치 | 재현 입력 → 관찰 | 최소 수정과 통과 기준 |
|---|---|---|
| 3 · `citation-verification/scripts/verify_citations.py:115–128,183–210,280–303` | 모의 레코드 `미세먼지와 수면 / 김 / 2021`에 같은 DOI를 단 `해수면 상승 / 박 / 2021`이 `verified`. ASCII 변환 뒤 두 제목이 모두 빈 문자열이 되어 유사도 1, 저자 비교도 생략된다. DOI만 준 경우도 `verified`. 없는 `--keys`만 요청하면 `0 checked`로 성공한다. | 유니코드를 보존하고 빈 비교값은 일치로 세지 않는다. DOI 존재와 제목·첫 저자·연도 대조를 구분하고 요청 키 누락을 알린다. `SKILL.md:25–31`의 검증 조건을 결과 상태와 일치시킨다. |
| 4 · `literature-review/scripts/verify_citations.py:21–67,108–137` | DOI 조회 200 뒤 Crossref 응답 파싱 실패를 주입하면 `(True, {'error': …})`로 `verified`에 들어간다. 문장 끝 `10.0000/abc.`의 마침표도 식별자에 포함된다. 원고의 저자·제목과 조회값을 비교하는 단계가 없다. | 이 도구는 DOI 추출·해석용이라고 명시한다. 조회 오류는 미확인으로 분리하고 서지 비교와 주장 근거 확인을 별도로 요구한다. 3번 도구도 수정 전에는 대체 검증기로 충분하지 않다. |
| 5 · `systematic-review-prisma/scripts/dedupe_records.py:152–191` | `Editorial / Kim / 2022 / 10.0000/a`와 `Editorial / Lee / 2022 / 10.0000/b` 중 한 편이 사라졌다. 첫 저자를 무시한 보조 키를 항상 저장·조회한다. 서로 다른 폴더에 각각 한 건씩 있는 `export.csv` 두 개는 식별 1건·선별 2건으로 집계됐다. | DOI 충돌은 자동 병합하지 않는다. 저자가 양쪽에 있으면 대조하고 모호하면 후보로 남긴다. 파일명 대신 고유 출처 ID를 써서 식별 수 = 중복 제거 수 + 선별 수가 되게 한다. |
| 6 · `systematic-review-prisma/scripts/prisma_flow.py:60–70,135–147` | DB 5건, 제외·미확보 0, `reports_included: 0`이면 산술상 5건이어야 하지만 0건을 그려 종료 0. `0`을 값 없음으로 처리한다. | 명시적인 0과 누락을 분리하고 각 경로에서 음수·불일치 검사를 통과한 뒤에만 최종 도표를 쓴다. 실제 전부 제외된 0건은 허용한다. |
| 7 · `statistical-power/scripts/power.py:130–149,252–259` | `power('correlation', effect_size=0, nobs=100, alpha=.05, alternative='larger')`가 `.10`을 반환했다. `r=.3`과 `-.3`의 `larger`·`smaller` 네 조합이 모두 `.91978`. 단측 임계값을 쓰면서 양쪽 꼬리를 더한다. | 단측은 지정 방향의 한 꼬리만 계산한다. 귀무가설에서 `.05`, 반대 방향에서는 낮은 검정력이 나와야 한다. 표본 수·최소 검출 효과도 방향과 부호를 일치시키거나 지원하지 않는 입력을 거절한다. |
| 8 · `statistical-power/scripts/simulate_power.py:72–97` | `find_sample_size(lambda n,rng: False, n_sims=10, verbose=False)`가 목표 `.80`에 도달하지 못했는데도 `(1024000, 검정력 0)`을 정상 반환했다. | 탐색 상한을 넘기지 말고 미달을 별도 실패로 반환한다. 정상 반환 시 추정 검정력이 목표 이상이어야 한다. |
| 9 · `experimental-design/scripts/randomization.py:63–118` | 층 입력 `B,A,B,A`가 `A,A,B,B`로 재정렬되고 `unit_id`가 새로 매겨졌다. 중간에 결측 하나를 넣으면 5개 중 4개만 반환한다. `block_randomization(12, block_size=0)`은 2초 제한에서 중단했다. 빈 블록이라 루프가 진전하지 않는다. | 단위별 입력이면 원래 ID와 층을 보존한다. 결측, 0·음수 블록을 사전에 거부하고, 층별 인원만 받는 경우와 구분한다. |
| 10 · `statistical-analysis/SKILL.md:61–62,140–142,165–166,253` 및 `statistical-analysis/scripts/assumption_checks.py:50–60,137–146` | `correction='auto'`가 이분산을 탐지해 Welch 검정을 한다는 설명과 달리 Pingouin은 두 표본 크기가 다를 때 적용한다. `[1,2,3,4]` 대 `[10,20,30,40]`에서 자동은 자유도 6, p=.01333, 명시적 Welch는 자유도 3.060, p=.03917. 별도로 `[1,2]`의 Shapiro 결과 `NaN`을 비정규로 해석했다. | Welch가 목적이면 `correction=True`를 명시한다. 검정 불능은 가정 위반과 분리한다. ‘p값은 효과의 존재를 알려준다’는 설명도 삭제하고 추정치·구간과 귀무모형 아래의 해석을 구분한다. |
| 11 · `research-knowledge-graph/scripts/build_graph.py:43–45,143–177` | 별개 BibTeX 키의 `김민수 / 한국학회`, `박지현 / 대한학회`가 오프라인 그래프에서 논문 2, 저자 1, 학술지 1로 집계됐다. 두 논문 모두 첫 저자와 첫 학술지에 연결됐다. | `item`을 공통 식별자로 쓰지 않는다. 안정적인 ID가 없으면 유니코드 이름을 보존하고 충돌을 구분한다. 그래프와 내보낸 노트 모두 확인한다. |

## 실행 및 해석상의 추가 문제

- **12. 로컬 논문 색인 삭제** — `paper-corpus-rag/scripts/paper_index.py:72–104`. 임시 `papers` 폴더에서 문서 1개를 색인한 뒤 같은 DB에 존재하지 않는 `papres`를 입력했다. 종료 0, 문서·조각 모두 0이 됐다. 원문은 남는다. DB를 열기 전에 루트가 유효한지 검사하고 다른 루트나 빈 입력으로 기존 색인을 지우기 전 확인해야 한다.
- **13. 투고 사전 점검 누락** — `arxiv-submission/scripts/arxiv_preflight.py:99–102`. `main.tex`에서 `\bibliography{refs}`를 사용하고 `unrelated.bbl`만 둬도 `findings: []`로 통과했다. 기본 빌드에서는 주 문서와 이름이 맞는 `main.bbl`을 확인하고 예외 빌드는 별도 확인한다. 사전 점검은 실제 컴파일을 대신하지 않는다.
- **14. 한국어 교정의 허위 안심** — `unslop-academic-writing/scripts/slop_check.py:167–168,232–233`. 한국어 두 문장이 `words: 1`, `clean`으로 나왔다. 영문 단어가 없을 때 분모를 1로 둔다. 해당 언어를 평가할 수 없으면 점수를 내지 말고 원문 대조로 전환한다.
- **15. 설치와 실행 조건이 다르다** — `README.md:211`과 달리 전문 스킬 280개 중 138개에는 `compatibility`가 없고 47개에는 `metadata.dependencies`도 없다. 모두 의존성이 필요하다는 뜻은 아니다. `statistical-analysis`는 프로필 목록에 없는 Matplotlib·Seaborn을 시작할 때 import하고 문헌고찰의 DOI 도구는 `requests`를 요구한다. `research-skill-creator/scripts/new_skill.py:91–115`는 번들에 없는 `third_party/categories.yaml`을 요구해 일반 작업 폴더에서 종료 1이었다. 원본 저장소 전용과 번들에서 바로 실행 가능한 도구를 구분한다.

## 유지할 것과 선택 기준

| 요청 | 권장 경로와 근거 |
|---|---|
| 새 방향·정체된 접근 | [질문 재정의](RESEARCH_FORMULATION.ko.md) → 필요시 `scientific-brainstorming` → `hypothesis-generation`. 합성 세션 생성·검증과 가설 예제 스키마 검사가 통과했다. `scientific-critical-thinking`은 근거·교란·반론 검토에 쓴다. 요약·번역·지정 계산에는 재정의를 강제하지 않는다. 기존 A/B 계획은 효과가 입증됐다는 뜻이 아니다. |
| 한 논문·DB 값·문헌고찰 | 논문 조회는 `paper-lookup`, 특정 자료원 값은 `database-lookup`, 종합은 `literature-review`, 체계적 선별 기록은 `systematic-review-prisma`. 문헌고찰 원문의 AI 그림 의무 문구(`SKILL.md:40`)보다 [Pi 권한 지침](ADAPTERS.md)이 우선이다. 검색 결과와 선별 기록에 근거해 도표를 만들고 외부 전송을 기본값으로 두지 않는다. |
| 설계와 분석 | 수집 전 `experimental-design`·`statistical-power`, 수집 후 `statistical-analysis`. 기본 양측 독립 t 검정 d=.5, α=.05, 검정력 .8은 군당 64, 검산 .801이었다. 이 정상 사례로 단측·결측·불균형 경로까지 보증하지 않는다. |
| 원고·그림·공개 | `scientific-writing`의 원고 틀은 생성·구조 검증에 성공했지만 미완성 원고는 `lint_manuscript`가 거절했다. 이 구분을 유지한다. `scientific-visualization` 예제는 `outputs/`를 먼저 만들어야 PNG·PDF·manifest를 내보냈다. 파일 생성만 확인했으며 시각 검수는 하지 않았다. `reproducibility-statement`에는 실제 공개·보관 상태만 쓴다. |
| 양식·지원·심사 | `venue-templates`의 NeurIPS·지원서 조회는 동작했다. `research-grants`와 투고 양식의 최신성은 해당 공모·투고처 원문으로 재확인한다. 타인 원고의 `peer-review`는 빈 승인 양식을 거부했다. 본인 원고 답변은 `rebuttal-and-response-to-reviewers`로 분리한다. |
| 자율 연구·연구 기록 | `autoresearch`를 방향 탐색의 기본값으로 쓰지 않는다. 반복·비용·공개는 승인 범위를 확인한다. `ara-research-manager`의 자동 디렉터리 생성 지시는 기록 요청이 있을 때만 따른다. 이번 검토에서 반복 작업이나 사용자 대화 기록 수집을 시작하지 않았다. |

## 다음 변경의 순서

1. **원본·키 보호부터**: 1·2·12의 실패 조건을 임시 파일과 모의 네트워크로 고정한다. 입력 해시·DB 행 수·표준 출력·오류 출력·종료 코드를 함께 확인한다.
2. **연구 결과 검산**: 3–11을 서지·통계 두 묶음으로 나눠 정상 대조와 경계 사례를 추가한다. 13–15는 제출·언어·설치 안내에 반영한다. 공급 원본 수정은 기존 `sources.json`과 `patches/research-agent-skills/` 절차를 사용하고 원본 역검증을 유지한다.
3. **그 뒤에 자동 선택을 다시 측정**: 기존 `experiments/routing-selection/README.md`의 표본 수 전용 라우터 실험은 도달 0/15 → 15/15였지만 블라인드 품질 동점, 다른 요청의 하위 스킬 도달 19/40 → 16/40이었다. 지금은 라우터를 늘릴 근거가 약하다. 한국어 서지 오판·검색 실패·설계 조건 보존·단순 번역을 포함해 올바른 결론과 불필요한 실행 여부를 함께 평가한다. 이는 기존 실험 기록에 근거한 제안이며 이번 검토에서 새 모델 비교를 실행하지 않았다.
