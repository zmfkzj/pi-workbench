# 연구 근거 추적과 인계

인용이 맞는지 확인하거나 여러 단계의 결과를 원고로 옮길 때 쓴다. **원문을 찾았다는 사실과 그 원문이 특정 문장을 뒷받침한다는 판단은 다르다.** 교정·번역만 요청받았다면 제공문과 수정문만 대조한다.

## 간단한 답변

장부를 새로 만들지 않고 핵심 주장별로 다음 정보를 제시한다. 아래는 형식 설명용 가상 사례다.

| 주장 | 출처와 확인 범위 | 판정·이유 | 인계 |
|---|---|---|---|
| C001: 점수가 3점 증가했다 | E001, 사용자가 제공한 표 2, 전후 평균 | 기술적 차이만 지지. 불확실성 미제공 | 단위·분모 보존, 효과의 원인으로 서술하지 않음 |
| C002: 모든 집단에서 개선됐다 | E002, 서지 일치·초록만 열람 | 판단 보류. 하위집단 결과 미확인 | 원문 부록 확인 전 본문 채택 보류 |

- 논문 한 편을 식별할 때는 제목·첫 저자·연도·식별자와 판본을 대조한다. 번역명·동명이인, 학회판과 저널판, 정정·철회 여부는 필요시 별도 확인한다. `literature-review`의 `resolved`와 `citation-verification`의 `doi-only`는 서지 대조가 아니다. `found-add-doi`도 자동 추가하지 않는다.
- 근거를 읽을 때는 페이지·절·표·그림·행 또는 데이터 버전과 실행 기록을 남긴다. 대상, 비교군, 결과변수, 시점, 단위, 효과 방향·구간이 같은지 본다. 상충 자료를 숨기지 말고, 근거가 약하면 표현 범위를 줄이거나 판단을 보류한다.
- 문헌고찰에서 `S0001`은 한 번의 입력 출처, `R00001`은 선별 기록이다. `--summary`의 `source_paths`·`removals`와 원본을 함께 보존한다. 하나의 연구에 여러 보고서가 있다면 따로 묶어 수를 맞춘다. 이 번호와 원고의 `E001`을 자동으로 동일시하지 않는다. 로컬 파일 경로와 검색 로그를 외부 보고서에 그대로 복사하지 않는다.

## 파일 기반 감사가 필요한 경우

원고나 추적 파일의 생성·수정을 요청받았을 때만 작업 공간에 [scientific-writing](../vendor/research-agent-skills/skills/scientific-writing/SKILL.md)의 기존 형식을 사용한다. 번들·설치본에는 쓰지 않는다. 초안과 최종 인계본을 구분한다.

1. [출처 목록](../vendor/research-agent-skills/skills/scientific-writing/assets/source_manifest_template.json)에 근거 ID·식별자·원문 위치(`locator`)·공개 범위를 기입한다. 책임자가 원문과 인용 근거를 직접 대조한 뒤에만 `source_opened`, `verified_by`, `verified_on`, `status`를 기록한다. API 응답으로 이 선언을 자동 채우지 않는다.
2. [주장 목록](../vendor/research-agent-skills/skills/scientific-writing/assets/claim_evidence_template.csv)에 주장 종류, 절, 근거 ID(여러 개면 `;`), 불확실성, 분석 목적을 남긴다. 반박·보류 항목은 검토 기록에 보존하되 검증 완료 목록에 섞지 않는다.
3. 추적 원고에서는 주장 하나를 한 줄에 한 번만 쓴다. 예: `평균 점수가 3점 증가했다. [claim:C001] [evidence:E001,E002]`. 표식이 없는 일반 서술은 자동으로 근거가 확인되지 않는다. 제목·코드 블록은 본문 검사 대상이 아니다.
4. `claim_text_sha256`은 그 줄에서 주장·근거·`[@E001]` 형식의 표식만 제거한 뒤 NFC로 정규화하고 연속 공백을 하나로 줄인 텍스트의 UTF-8 SHA-256 소문자 16진수다. 예시는 다음과 같다.

```python
import hashlib, unicodedata
text = '평균 점수가 3점 증가했다.'
normalized = ' '.join(unicodedata.normalize('NFC', text).split())
print(hashlib.sha256(normalized.encode('utf-8')).hexdigest())
```

5. `WRITING`을 선택한 원본 `scientific-writing`의 절대 디렉터리로 두고 **작업 공간**에서 실행한다. Python 3.11+ 표준 라이브러리만 사용한다.

```sh
python3 -B "$WRITING/scripts/audit_claims.py" manuscript.md claims.csv source_manifest.json --strict
python3 -B "$WRITING/scripts/check_references.py" source_manifest.json
```

`--strict`는 출처 선언과 위치, 비어 있지 않은 주장 목록, 등록된 각 주장의 줄·해시·근거 집합을 검사한다. 생략하면 기존 구조 검사다. 문장·수치 변경이나 근거 교체가 발견되면 원자료부터 다시 확인한다. 해시만 갱신해 통과시키지 않는다. 성공은 기록의 일관성을 뜻할 뿐, 누락된 모든 주장 탐지·원문 조회·사람의 검토·과학적 타당성을 보증하지 않는다. 투고본에서 표식을 제거할 때에도 내부 대응표는 권한과 보존 정책에 맞게 관리한다.
