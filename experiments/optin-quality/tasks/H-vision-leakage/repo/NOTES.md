# 학습 메모 — 외관 불량 분류기 v3 (OK/NG)

## 데이터
- 소스: 6~9월 검사대 촬영분 48개 세션(S01~S48), 카메라 CAM-A / CAM-B.
- 한 부품을 여러 각도·재촬영으로 여러 장 찍는 경우가 많음. 부품마다 각인된 시리얼(`part_serial`)이 있음.
- NG로 판정된 부품 일부는 나중에 재검 세션에서 다시 찍었음.
- 라벨은 부품 단위 판정을 그 부품의 모든 이미지에 복사.
- `phash`: imagehash 8×8 perceptual hash(64비트, 16진수 16자리). 팀 기준으로 해밍 거리 4 이하는 사실상 같은 이미지(근접 중복)로 본다.
- 분할: `split.py` (seed 7, val 20%) → `data/manifest.csv`의 `split` 열.

## 학습
- ResNet-18 ImageNet 사전학습, 224×224, flip/color jitter, 30 epoch, best val 체크포인트 사용.
- 출력 `score` = NG 확률. 판정은 `score >= 0.5`이면 NG.
- val 결과: `data/val_predictions.csv` (정확도 약 98%).

## 라인 적용 (11월)
- 11월 L01~L12 세션, 기존 CAM-A + 신규 카메라 CAM-C.
- QA가 재판정한 샘플(NG 비중 높게 뽑음) 기준 결과: `data/line_predictions.csv` — 정확도 70%대.
- 팀 내 의견
  - "라인 score가 0.5 근처에 몰려 있다. 캘리브레이션이 틀어졌으니 임계값만 다시 잡으면 될 듯"
  - "CAM-C가 새로 들어와서 도메인이 바뀐 것 아닌가"
  - 아직 아무도 검증하지 않음.
