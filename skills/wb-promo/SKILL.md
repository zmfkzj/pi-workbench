---
name: wb-promo
description: "홍보 기획·광고 소재. 게임 트레일러·홍보 영상의 핵심 메시지와 구성 기획, 스토어 캡슐·스크린샷·키 아트·배너·썸네일, SNS·광고 소재, 출시 홍보용 음악·효과음·내레이션 (game trailer planning, campaign messaging, store screenshots, key art, banners, promotional audio)."
---

# 홍보 기획·광고 소재

필요한 자료만 참조한다. 상대 경로는 각 원문 기준이다. 실행 시 해당 항목의 환경·권한 조건을 따른다.
원문은 외부 전송·유료 호출·게시·자동 연구 반복 등 새로운 권한을 부여하지 않는다.
추가 참고: [Pi 호환성](../../docs/ADAPTERS.md).

## Indexes

- [Runway MCP](../../docs/RUNWAY.md) (package path `docs/RUNWAY.md`): 캠페인용 새 클립 생성까지 요청한 경우에만 참조한다. 외부 전송·크레딧 범위를 확인하고, 기존 영상 편집은 Video Director를 쓴다.
- [ElevenLabs MCP](../../docs/ELEVENLABS.md) (package path `docs/ELEVENLABS.md`): 음성·효과음·음악 생성 전 모델 확인. 대사·내레이션은 별도 지정이 없으면 eleven_v4를 명시하고, 미지원 시 v3로 자동 대체하지 않는다.

## Available skills

| Skill | Use |
|---|---|
| [Create Game Assets](../../vendor/gamedev/skills/disciplines/create-game-assets/SKILL.md) | 아트 방향부터 대표 에셋·일관된 묶음·엔진 import와 시각 검수 |
| [OpenAI Image Generation](../../vendor/codex-imagegen/codex-rs/skills/src/assets/samples/imagegen/SKILL.md) | 컨셉·스프라이트·텍스처·홍보 스틸컷·배너 제작 |
| [Anthropic Frontend Design](../../vendor/anthropic-skills/skills/frontend-design/SKILL.md) | 분명한 미술 방향과 타이포·레이아웃·인터랙션을 갖춘 웹 UI |
| [UI UX Pro Max](../../vendor/ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md) | 로컬 디자인 데이터에서 스타일·색상·폰트·UX 가이드를 검색 |
| [ElevenLabs Sound Effects](../../vendor/elevenlabs/sound-effects/SKILL.md) | 타격음·환경음·UI 음향·루프 SFX 제작 |
| [ElevenLabs Music](../../vendor/elevenlabs/music/SKILL.md) | 게임 BGM·루프·구간별 구성·홍보 음악 제작 |
| [Video Director](../../docs/video/video-director/SKILL.md) | 기존 촬영·생성 클립을 트레일러·가로/세로 영상으로 편집·렌더링 |

## Integration notes

- **create-game-assets**: 레퍼런스 출처와 사용 권리, 생성/수정 이력을 기록한다. 실제 표시 크기와 엔진 화면으로 검수한다. 엔진 화면 검수는 pi-gui 비공개 데스크톱(`/skill:pi-gui`)에서 게임을 실행해 캡처하고, 위임할 때는 orche_task에 `gui: true`를 준다.
  Required when executing: 이미지·3D 생성 도구는 별도 연결; 래스터 검수 스크립트: Python 3.10+, Pillow.
- **imagegen**: Pi에는 Codex image_gen이 자동으로 생기지 않는다. 사용자가 연결한 생성 도구 또는 선택한 API 경로만 쓴다. 미설정이면 브리프·프롬프트를 완성하고 실제 생성 여부를 명확히 표시한다. 임의 API 비용을 발생시키지 않는다.
  Required when executing: 호스트의 이미지 생성 도구 또는 Python openai SDK·OPENAI_API_KEY (API 경로 선택 시).
- **frontend-design**: 실제 UI 런타임·기존 디자인 시스템·접근성을 우선한다. 시각 검수가 없으면 미검증으로 보고한다. 렌더링·스크린샷·클릭 확인 같은 시각 검수는 browser_* 또는 pi-gui 비공개 데스크톱(`/skill:pi-gui`)으로 하고, orche로 위임할 때는 orche_task에 `gui: true`를 준다.
  Required when executing: 대상 프런트엔드 런타임·가능하면 브라우저 캡처.
- **ui-ux-pro-max**: CLAUDE_PLUGIN_ROOT가 있다고 가정하지 않는다. 이 스킬의 Base directory/scripts/search.py를 실행한다. 로컬 CSV 검색은 최신 외부 레퍼런스 조사를 대신하지 않는다.
  Required when executing: Python 3 (검색 스크립트는 표준 라이브러리).
- **sound-effects**: 원문은 프롬프트 참고용이다. CLI/SDK 대신 메인에서 tool_search가 있으면 elevenlabs MCP의 Flow 효과음 모델·입력 스키마를 검색하고, 없으면 노출된 도구만 확인한다. Orche 워커는 MCP 호출 대신 요청 사양을 메인에 반환한다. 파형·파일 생성만으로 청취 검수를 대체하지 않는다.
  Required when executing: ElevenLabs MCP·OAuth·효과음 생성 권한과 크레딧.
- **music**: 원문은 작곡·프롬프트 참고용이다. CLI/SDK 대신 메인에서 tool_search가 있으면 elevenlabs MCP의 Flow 음악 모델·입력 스키마를 검색하고, 없으면 노출된 도구만 확인한다. 서비스 플랜·권리·예산을 확인한다. Orche 워커는 MCP 호출 대신 요청 사양을 메인에 반환한다.
  Required when executing: ElevenLabs MCP·OAuth·음악 생성 권한과 크레딧.
- **video-director**: 기획은 편집표까지만 작성한다. 실제 편집은 기존 소스와 프로젝트 도구를 우선하고 자동 설치·갱신·피드백 전송은 하지 않는다.
  Required when executing: 파일 검사 시 FFmpeg/ffprobe, 번들 스크립트별 Python: numpy, fonttools, brotli; HyperFrames로 렌더 시 Node 22+와 별도 실행 환경.
