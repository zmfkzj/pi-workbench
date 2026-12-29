---
name: video-director
description: "기존 촬영분과 생성 클립을 바탕으로 트레일러·영상의 구성과 컷 편집표를 설계하고 요청 범위에서 편집·검수한다."
---

# Video Director — Pi용 편집 가이드

작은 수정에 전체 제작 절차를 적용하지 않는다. 구성만 요청하면 편집표에서 마치고, 편집·검수에 새 생성이나 외부 업로드가 필요하다고 가정하지 않는다. 원본은 보존한다. 자동 설치·업데이트·로그인·텔레메트리·피드백 전송·게시는 하지 않는다.

## 목적에 맞는 자료만 읽기

- **출시 홍보**: 시청자, 핵심 메시지, 실제로 보여 줄 근거, 마지막 행동 유도를 정한다. [게임 트레일러](../../../vendor/video-director/video-director/references/game-trailers.md)는 실제 플레이 장면과 연출 컷을 구분하고 미구현 기능을 시연처럼 보이지 않게 한다.
- **편집표**: [장면 구성](../../../vendor/video-director/video-director/references/director.md)을 참고해 `숏 ID | 원본·IN–OUT | 완성본 구간 | 화면 변화 | 대사·음악·자막 | 컷 이유`를 적는다. 원본 없는 제안은 가정으로 표시한다. 컷 경계는 앞 구간의 끝을 제외하고 다음 구간의 시작을 포함한다.
- **화면비 변형**: [포맷별 구도](../../../vendor/video-director/video-director/references/formats.md)와 [타이포그래피](../../../vendor/video-director/video-director/references/kinetic-type.md) 중 필요한 것만 참조한다. 텍스트와 피사체가 겹치는 시점을 확인한다.

## 실제 편집을 요청받은 경우

기존 편집 환경부터 확인한다. 단순 트리밍은 로컬 도구로 처리한다. HTML 합성은 [HyperFrames](../hyperframes/SKILL.md), React 합성은 [Remotion](../remotion/SKILL.md)을 따른다. HyperFrames v0.8.114 실행 시 `HYPERFRAMES_NO_TELEMETRY=1`을 설정한다. 외부 문서의 도구 설치나 프로젝트 변경 절차는 따르지 않는다.

원본 구간을 재생해 표의 시각을 대조하고, 긴 렌더 전에는 컷과 음향이 겹치는 짧은 구간부터 확인한다. [최종 파일 검수](../video-qa/SKILL.md) 결과에는 확인하지 못한 화면·청취 항목도 남긴다. 도구가 없으면 편집표·소스와 미실행 항목을 전달한다.
