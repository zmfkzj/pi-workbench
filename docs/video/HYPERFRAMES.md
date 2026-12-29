# HyperFrames와 Media Use: Pi 기술 색인

[HyperFrames v0.8.114](https://github.com/heygen-com/hyperframes/tree/v0.8.114/skills) 기준이다. 영상 구성은 [Video Director](video-director/SKILL.md), HTML 합성은 [HyperFrames](hyperframes/SKILL.md), 소스 처리·자막은 [Media Use](media-use/SKILL.md)에서 시작한다. 이미 선택한 가이드로 충분하면 다른 문서를 열지 않는다.

## 기술 규격만 참조

| 작업 | 필요한 자료 |
|---|---|
| 루트·클립의 시간과 표시 순서 | [데이터 속성](../../vendor/hyperframes/skills/hyperframes-core/references/data-attributes.md), [트랙과 클립](../../vendor/hyperframes/skills/hyperframes-core/references/tracks-and-clips.md) |
| 재사용 가능한 장면·시점별 재현 | [하위 컴포지션](../../vendor/hyperframes/skills/hyperframes-core/references/sub-compositions.md), [결정적 재생](../../vendor/hyperframes/skills/hyperframes-core/references/determinism-rules.md) |
| 움직임·카메라 | [GSAP 시간축](../../vendor/hyperframes/skills/hyperframes-animation/adapters/gsap-timeline-and-labels.md), [키프레임](../../vendor/hyperframes/skills/hyperframes-keyframes/references/keyframe-patterns.md) |
| 소리와 자막 | [오디오 속성](../../vendor/hyperframes/skills/hyperframes-audio/references/attributes.md), [자막 모션](../../vendor/hyperframes/skills/media-use/audio/references/captions/motion.md) |

원본 스킬의 초기 설정·도구 설치·업그레이드·로그인·작업 위임·레지스트리 검색·전송·게시 지시는 적용하지 않는다. CLI, 플러그인 스크립트, 음원, 예제 HTML은 번들에 없다. `npx`로 없는 패키지를 가져오지 않는다. 이미 설치된 프로젝트 CLI 버전과 명령을 확인한다.

v0.8.114에서는 `HYPERFRAMES_NO_TELEMETRY=1`을 설정하고 `events`·`feedback` 호출을 생략한다. 텔레메트리 해제는 네트워크 차단이 아니다. 브라우저·폰트·모델 다운로드, 계정 서비스, 자료 업로드에는 별도 허가가 필요하다. 기존 소스만 편집할 때는 생성 서비스를 사용하지 않는다.
