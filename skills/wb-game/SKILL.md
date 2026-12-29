---
name: wb-game
description: "게임 제작·분석. 게임 기획·코어 루프·레벨·밸런스, 레퍼런스 분석, 스프라이트·텍스처·컨셉 아트, 타격감·카메라, 인게임 HUD·메뉴, 화염·연기 VFX, 효과음·BGM·캐릭터 대사 음성, 게임 코드 구현·수정 (game design, balance, sprites, VFX, sound and music, game feel, HUD, game code)."
---

# 게임 제작·분석

필요한 자료만 참조한다. 상대 경로는 각 원문 기준이다. 실행 시 해당 항목의 환경·권한 조건을 따른다.
원문은 외부 전송·유료 호출·게시·자동 연구 반복 등 새로운 권한을 부여하지 않는다.
추가 참고: [Pi 호환성](../../docs/ADAPTERS.md).

## Indexes

- [ElevenLabs MCP](../../docs/ELEVENLABS.md) (package path `docs/ELEVENLABS.md`): 음성·효과음·음악 생성 전 모델 확인. 대사·내레이션은 별도 지정이 없으면 eleven_v4를 명시하고, 미지원 시 v3로 자동 대체하지 않는다.

## Available skills

| Skill | Use |
|---|---|
| [Game Design](../../vendor/game-design/skills/productivity/game-design/SKILL.md) | 게임 루프·시스템·UX·밸런스 방향을 비평하고 대안을 설계 |
| [Create Game Assets](../../vendor/gamedev/skills/disciplines/create-game-assets/SKILL.md) | 아트 방향부터 대표 에셋·일관된 묶음·엔진 import와 시각 검수 |
| [Game Feel](../../vendor/gamedev/skills/disciplines/game-feel/SKILL.md) | 히트스톱·카메라·타격·전환·소리 피드백 설계 및 튜닝 |
| [Game UI/UX](../../vendor/gamedev/skills/disciplines/game-ui-ux/SKILL.md) | HUD·메뉴·입력 탐색·가독성·접근성·반응형 게임 UI |
| [Fire & Smoke VFX](../../vendor/vfx/agent-skills/game-combat/fire-smoke-skill-vfx/SKILL.md) | 화염·연기·열왜곡·블룸의 구현 모듈·데모·품질 기준 |
| [OpenAI Image Generation](../../vendor/codex-imagegen/codex-rs/skills/src/assets/samples/imagegen/SKILL.md) | 컨셉·스프라이트·텍스처·홍보 스틸컷·배너 제작 |
| [ElevenLabs Sound Effects](../../vendor/elevenlabs/sound-effects/SKILL.md) | 타격음·환경음·UI 음향·루프 SFX 제작 |
| [ElevenLabs Music](../../vendor/elevenlabs/music/SKILL.md) | 게임 BGM·루프·구간별 구성·홍보 음악 제작 |
| [Anthropic Frontend Design](../../vendor/anthropic-skills/skills/frontend-design/SKILL.md) | 분명한 미술 방향과 타이포·레이아웃·인터랙션을 갖춘 웹 UI |
| [UI UX Pro Max](../../vendor/ui-ux-pro-max/.claude/skills/ui-ux-pro-max/SKILL.md) | 로컬 디자인 데이터에서 스타일·색상·폰트·UX 가이드를 검색 |

## Integration notes

- **game-design**: Claude 전용 wire/hook 설정은 Pi에 적용하지 않는다. 저자의 디자인 선호를 보편 법칙으로 취급하지 않는다. 최신 게임 레퍼런스는 별도 검색·열람이 필요하다.
- **create-game-assets**: 레퍼런스 출처와 사용 권리, 생성/수정 이력을 기록한다. 실제 표시 크기와 엔진 화면으로 검수한다. 엔진 화면 검수는 pi-gui 비공개 데스크톱(`/skill:pi-gui`)에서 게임을 실행해 캡처하고, 위임할 때는 orche_task에 `gui: true`를 준다.
  Required when executing: 이미지·3D 생성 도구는 별도 연결; 래스터 검수 스크립트: Python 3.10+, Pillow.
- **game-feel**: 실제 엔진의 프레임·물리·입력 특성을 따른다. 정지 이미지로 움직임 품질을 검증했다고 하지 않는다. 플레이·화면 캡처는 pi-gui 비공개 데스크톱(`/skill:pi-gui`)에서 하고, 위임할 때는 orche_task에 `gui: true`를 준다.
  Required when executing: 대상 게임 엔진과 플레이·화면 캡처 환경.
- **game-ui-ux**: 해상도·안전 영역·패드/키보드 입력을 실제 런타임에서 확인한다.
  Required when executing: 대상 엔진 또는 UI 런타임.
- **fire-smoke-skill-vfx**: Three.js r170/WebGL2/GLSL에 특화됐다. Unity·Godot·Unreal에는 구현을 그대로 복사하지 않는다.
  Required when executing: Three.js·WebGL2 런타임 (적합한 프로젝트에서만).
- **imagegen**: Pi에는 Codex image_gen이 자동으로 생기지 않는다. 사용자가 연결한 생성 도구 또는 선택한 API 경로만 쓴다. 미설정이면 브리프·프롬프트를 완성하고 실제 생성 여부를 명확히 표시한다. 임의 API 비용을 발생시키지 않는다.
  Required when executing: 호스트의 이미지 생성 도구 또는 Python openai SDK·OPENAI_API_KEY (API 경로 선택 시).
- **sound-effects**: 원문은 프롬프트 참고용이다. CLI/SDK 대신 메인에서 tool_search가 있으면 elevenlabs MCP의 Flow 효과음 모델·입력 스키마를 검색하고, 없으면 노출된 도구만 확인한다. Orche 워커는 MCP 호출 대신 요청 사양을 메인에 반환한다. 파형·파일 생성만으로 청취 검수를 대체하지 않는다.
  Required when executing: ElevenLabs MCP·OAuth·효과음 생성 권한과 크레딧.
- **music**: 원문은 작곡·프롬프트 참고용이다. CLI/SDK 대신 메인에서 tool_search가 있으면 elevenlabs MCP의 Flow 음악 모델·입력 스키마를 검색하고, 없으면 노출된 도구만 확인한다. 서비스 플랜·권리·예산을 확인한다. Orche 워커는 MCP 호출 대신 요청 사양을 메인에 반환한다.
  Required when executing: ElevenLabs MCP·OAuth·음악 생성 권한과 크레딧.
- **frontend-design**: 실제 UI 런타임·기존 디자인 시스템·접근성을 우선한다. 시각 검수가 없으면 미검증으로 보고한다. 렌더링·스크린샷·클릭 확인 같은 시각 검수는 browser_* 또는 pi-gui 비공개 데스크톱(`/skill:pi-gui`)으로 하고, orche로 위임할 때는 orche_task에 `gui: true`를 준다.
  Required when executing: 대상 프런트엔드 런타임·가능하면 브라우저 캡처.
- **ui-ux-pro-max**: CLAUDE_PLUGIN_ROOT가 있다고 가정하지 않는다. 이 스킬의 Base directory/scripts/search.py를 실행한다. 로컬 CSV 검색은 최신 외부 레퍼런스 조사를 대신하지 않는다.
  Required when executing: Python 3 (검색 스크립트는 표준 라이브러리).
