# 8개 프로필 라우팅 점검 — `0c1a31f` 기준

대상: `catalog.json`, `skills/wb-*/SKILL.md`, `tests/routing-requests.json`의 36개 요청과 `experiments/routing-selection/observe.mjs`의 판정 방식. 사용자 세션이나 유료 모델 실행 없이 재확인할 수 있는 구조 점검이다. 수치는 자동 선택률이나 답변 품질이 아니다.

| 프로필 | 연결 스킬 | 허용 요청 | 단독 양성 | 점검 결과와 다음 판별 사례 |
|---|---:|---:|---:|---|
| requirements | 3 | 1 | 1 | `booking-system`은 완료 조건을 명시한다. 일상어로만 개선안을 요청하는 경우와 이미 범위가 정해진 단순 변경을 대조한다. |
| game | 13 | 0 | 0 | 게임 출시 홍보물은 `promo` 사례다. 코어 루프·밸런스, 타격감 등 게임 자체를 다루는 요청이 없다. |
| analysis | 10 | 8 | 0 | 전부 다른 프로필도 허용한다. 구현 없이 제약·비용·가역성으로 대안을 비교하는 단독 사례가 필요하다. |
| vision | 9 | 6 | 2 | `cause-categories`는 vision을 허용하나 정답 스킬이 vision에 없다. 아래 참조. |
| manufacturing | 11 | 7 | 2 | 고객 보고서·게이지 R&R은 단독 사례다. 비전 검사기라도 6M 분류가 산출물인 경우와 판정 임계값 평가를 구분한다. |
| coding | 15 | 9 | 3 | 단독 양성은 웹·브라우저 관련이다. 일반 코드 수정·리뷰에서 불필요한 요구사항 재확인이 없는지도 따로 본다. |
| promo | 7 | 1 | 1 | 7개 중 6개가 game과 겹친다. 같은 게임의 인게임 HUD와 스토어 홍보 이미지로 목적에 따른 선택을 비교한다. |
| research | 25 | 19 | 15 | 요청 수는 가장 많지만 통계·연구 전문 스킬을 실제로 읽었는지는 라우터 열람과 별도로 본다. 이전 측정은 [실험 기록](README.md) 참조. |

- **허용 요청**: `profiles`에 해당 ID가 있는 요청 수. 중복 및 음성 사례를 포함한다. **단독 양성**: 해당 ID만 허용하고 `skills`가 비어 있지 않은 요청 수.
- `cause-categories`에서 허용된 `manufacturing`과 `analysis`는 `fishbone-analysis`를 직접 제공하지만 `vision`은 제공하지 않는다. `routerHit`와 `skillHit`가 독립이므로 vision만 열면 전자는 성공해도 후자는 실패할 수 있다. 라우터 선택과 산출물에 필요한 스킬 도달을 하나의 성공률로 합치지 않는다.
- 7개 프로필의 `requirements` 조건부 참조는 네이티브·고정 프로필 양쪽에서 안내문과 경로를 검사한다. 참조 여부와 순서를 검증하는 행동 실험은 아니다. 새 실험에서는 같은 주제에 대해 범위 미정·범위 확정 요청을 짝지어 실제 열람과 불필요한 재질문을 구분한다.
- 설명 합계는 2,975자다. 저장소 테스트 기준은 합계 3,000자 미만, Pi 제한은 개별 1,024자다. 공통 키워드를 일괄 추가하기보다 누락된 판별 사례를 먼저 확보한다.

## 재확인

저장소 루트에서 `npm run check`, `npm test`, `npm run test:measurement`를 실행한다. 아래는 표의 집계와 허용 경로 중 정답 스킬을 하나도 직접 제공하지 않는 조합을 출력한다.

```sh
node <<'JS'
const { profiles } = require('./catalog.json');
const { requests } = require('./tests/routing-requests.json');
for (const p of profiles) {
  const allowed = requests.filter(r => r.profiles.includes(p.id));
  const positive = allowed.filter(r => r.skills.length);
  const solo = positive.filter(r => r.profiles.length === 1);
  const gaps = positive.filter(r => !r.skills.some(s => p.skills.includes(s)));
  console.log(p.id, p.skills.length, allowed.length, solo.length, gaps.map(r => r.id));
}
JS
```
