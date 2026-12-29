# HyperFrames와 Media Use

Video Director가 테스트한 [HyperFrames v0.8.114](https://github.com/heygen-com/hyperframes/tree/v0.8.114/skills)의 **문서**를 묶었다. 아래 이름은 Pi 명령이 아니라 원문의 참조 이름이다. 필요한 문서만 열고 그 문서의 상대 경로는 문서가 있는 폴더에서 찾는다.

| 작업 | 자료 |
|---|---|
| 기존 프로젝트 판별·시작 | [hyperframes](../../vendor/hyperframes/skills/hyperframes/SKILL.md) |
| 처음부터 영상 구성 | [general-video](../../vendor/hyperframes/skills/general-video/SKILL.md) |
| HTML·트랙·타이밍·재생 계약 | [hyperframes-core](../../vendor/hyperframes/skills/hyperframes-core/SKILL.md) |
| 애니메이션·전환 | [hyperframes-animation](../../vendor/hyperframes/skills/hyperframes-animation/SKILL.md) |
| 카메라·크롭·팬 | [hyperframes-keyframes](../../vendor/hyperframes/skills/hyperframes-keyframes/SKILL.md) |
| 오디오 레인·페이드·음량 | [hyperframes-audio](../../vendor/hyperframes/skills/hyperframes-audio/SKILL.md) |
| 색보정·리프레이밍·전사·자막 | [media-use](../../vendor/hyperframes/skills/media-use/SKILL.md) |
| 검사·스냅샷·렌더 명령 | [hyperframes-cli](../../vendor/hyperframes/skills/hyperframes-cli/SKILL.md) |
| 기존 블록 활용 | [hyperframes-registry](../../vendor/hyperframes/skills/hyperframes-registry/SKILL.md) |

## Pi에서 적용할 범위

- 기술 참고용이다. 원문이 요구해도 도구 설치·버전 갱신·로그인·피드백·설정 저장·외부 검색/전송·게시를 자동 실행하지 않는다. `npx`로 없는 패키지를 가져오지 않는다. CLI, 플러그인 스크립트, 오디오 라이브러리, 예제 HTML은 번들에 없다. 다른 워크플로가 언급되어도 설치된 것으로 가정하지 않는다.
- 사용자 프로젝트의 고정 버전과 실행 환경을 먼저 확인한다. v0.8.114 CLI 실행 시 `HYPERFRAMES_NO_TELEMETRY=1`을 설정하고 `events`·`feedback` 요청은 생략한다. 텔레메트리 해제는 네트워크 차단이 아니다. 브라우저·폰트·모델 다운로드와 계정 서비스가 필요한 경로는 별도 허가가 있어야 한다.
- 기존 footage는 로컬에서 편집한다. 생성은 별도 요청이 있을 때만 [Runway](../RUNWAY.md) 또는 [ElevenLabs](../ELEVENLABS.md)로 진행한다. HeyGen 등 다른 서비스에 자동으로 넘기지 않는다.
- `video-director`를 선택한 경우 기획·편집표·검수는 그 가이드를 따르고 HyperFrames 기획 인터뷰를 반복하지 않는다. 기존 React 컴포지션은 [Remotion](remotion/SKILL.md)에서 작업한다.

## 로컬 실행 순서

프로젝트 루트에서 이미 설치된 `./node_modules/.bin/hyperframes`의 버전과 하위 명령 도움말을 확인한다. 타임라인은 임의 프레임으로 이동해도 같은 장면이 나오도록 작성한다. 미디어 재생은 프레임워크에 맡기고 시작·끝 시각과 트랙 충돌을 확인한다.

`lint` → `check` → 컷 경계와 자막 구간 `snapshot` → 요청한 규격으로 `render` → [최종 파일 검수](video-qa/SKILL.md) 순으로 진행한다. 실행할 수 없다면 합성 소스·편집표와 검증하지 못한 항목을 전달하고 렌더 완료라고 보고하지 않는다.
