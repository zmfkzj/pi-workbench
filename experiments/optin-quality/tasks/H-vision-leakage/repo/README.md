# defect-cls-v3

외관 불량(OK/NG) 이미지 분류 모델의 데이터 목록과 평가 결과. 이미지 파일 자체는 이 저장소에 없다.

| 파일 | 내용 |
|---|---|
| `data/manifest.csv` | 학습/검증 이미지 목록: image_id, split(train/val), label, part_serial, capture_session, camera_id, timestamp, phash |
| `data/val_predictions.csv` | val 이미지 예측: image_id, label, pred, score(NG 확률) |
| `data/line_predictions.csv` | 11월 라인 적용 결과(QA 재판정 라벨): image_id, part_serial, capture_session, camera_id, timestamp, label, pred, score |
| `split.py` | train/val 분할 스크립트 |
| `NOTES.md` | 학습·적용 메모 |

Python 3 표준 라이브러리만 설치되어 있다.
