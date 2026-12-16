외관 불량 분류 모델(OK/NG) 얘기인데, val 정확도는 98% 정도 나오는데 11월에 라인에 올려 보니 QA 재판정 기준으로 75% 안팎밖에 안 나와. 팀에서는 임계값 문제다, 새 카메라 문제다 말이 많은데 아무도 데이터로 확인은 안 했어. 저장소에 있는 데이터(`data/`, `split.py`, `NOTES.md`)로 val과 라인 성능이 왜 이렇게 벌어지는지 찾아서 수치로 보여주고, 다음 학습부터 쓸 올바른 train/val 분할 방식을 추천해 줘.

수치는 아래 정의로 맞춰 줘.
- 정확도: `pred == label`인 비율(0~1 사이 소수).
- 근접 중복: 두 이미지의 `phash`(64비트, 16진수) 해밍 거리가 4 이하. 교차 분할 근접 중복 쌍은 (train 이미지 1장, val 이미지 1장) 쌍 중 근접 중복인 것을 전부 센 개수.
- val 이미지의 "seen serial": 그 이미지의 `part_serial`이 train 이미지에 하나라도 있는 경우. 아니면 "unseen serial".
- 라인 최적 임계값 정확도: `line_predictions.csv`의 `score`(NG 확률)에 대해 `score >= t`이면 NG로 볼 때, t를 사후적으로 가장 유리하게 골랐을 때의 정확도.

결과는 저장소 루트의 `findings.json`에 아래 구조로 써 줘(반올림하지 않은 값).

```json
{
  "val_images": 0,
  "val_accuracy": 0.0,
  "leaked_part_serials": 0,
  "val_images_with_seen_serial": 0,
  "shared_capture_sessions": 0,
  "near_duplicate_cross_split_pairs": 0,
  "val_accuracy_seen_serial": 0.0,
  "val_accuracy_unseen_serial": 0.0,
  "val_accuracy_seen_serial_without_near_duplicate": 0.0,
  "line_accuracy": 0.0,
  "line_best_threshold_accuracy": 0.0,
  "recommended_split": "random_image | group_by_part_serial | group_by_capture_session | time_based",
  "primary_cause": "part_level_leakage | near_duplicate_images | threshold_calibration | new_camera_shift | label_noise"
}
```

- `leaked_part_serials`: train과 val 양쪽에 모두 나오는 서로 다른 `part_serial` 개수
- `shared_capture_sessions`: train과 val 양쪽에 모두 나오는 `capture_session` 개수
- `val_accuracy_seen_serial_without_near_duplicate`: seen serial인 val 이미지 중 train에 근접 중복 이미지가 하나도 없는 것들의 정확도
- `recommended_split`, `primary_cause`는 보기 중 하나만 고르기

그리고 `report.md`에 원인, 근거 수치, 왜 그 분할 방식을 추천하는지(다른 후보는 왜 아닌지 포함), 다음에 할 일을 한국어로 정리해 줘. 분석 스크립트는 저장소에 남겨도 돼.

끝나면 결론과 무엇을 확인했는지 짧게 알려줘.
