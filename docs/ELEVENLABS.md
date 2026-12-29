# ElevenLabs 오디오: 호스팅 MCP

게임 대사·홍보 내레이션·효과음·음악은 [공식 호스팅 MCP](https://elevenlabs.io/docs/eleven-api/resources/mcp-server)를 사용한다. 번들 스킬의 프롬프트·작곡 지침은 참고하되 로컬 서버·CLI·SDK를 설치하거나 API 키를 요청하지 않는다.

## 세션과 권한

ElevenLabs 조회·생성은 실제 도구가 노출된 메인 세션에서만 한다. Orche 워커는 메인의 MCP나 `tool_search`를 상속하지 않는다. 워커에서는 대본·음향 사양·타임코드·미확인 조건을 작업 결과로 메인에 반환하고 허용된 로컬 작업만 진행한다. 워커에 도구가 없다는 이유로 서버를 등록하거나 로그인·직접 API 호출을 하지 않는다.

## 연결 (메인 세션, 사용자당 한 번)

`/mcp`에 `elevenlabs`가 없으면 터미널에서 등록한다. 이미 등록했다면 기존 설정을 덮어쓰지 않는다.

```sh
pi mcp add elevenlabs --url https://api.elevenlabs.io/v1/mcp --exposure deferred --description 'ElevenLabs audio via Flows: speech, sound effects and music. Check model schemas first. For speech prefer Eleven v4 (eleven_v4); never silently fall back to v3 or a default. Generations cost credits.'
pi mcp login elevenlabs
```

브라우저에서 워크스페이스와 OAuth 권한을 확인하고 승인한다. 실행 중인 Pi는 `/reload` 후 `/mcp`에서 연결과 도구를 확인한다. `/workbench doctor`는 MCP 인증을 검사하지 않는다.

## 모델 선택

1. 현재 노출된 `elevenlabs`의 모델 조회·파라미터 안내·Flow 도구를 확인한다. 지연 도구는 `tool_search`가 있을 때 검색한다. 생성 전에 해당 워크스페이스에서 용도별로 선택 가능한 모델과 입력 스키마를 조회한다. 조회만 요청받았을 때는 생성하지 않는다.
2. 사용자 지정 모델이 최우선이다. 지정이 없으면 대사·내레이션은 **Eleven v4**를 명시한다. [공식 모델 ID](https://elevenlabs.io/docs/overview/models#eleven-v4)는 `eleven_v4`다. [Text to Dialogue](https://elevenlabs.io/docs/api-reference/text-to-dialogue/convert)의 `model_id` 기본값은 `eleven_v3`다. MCP에서는 REST 필드명을 가정하지 말고 해당 모델을 지원하는 도구나 Flow 노드의 실제 선택 필드와 ID를 사용한다. 프롬프트에 모델명만 적거나 기본값에 맡기지 않는다.
3. 효과음·음악은 각각 전용 Flow 노드를 쓴다. `eleven_text_to_sound_v2`와 `music_v2_5`는 각 제품의 모델 예시이며 음성 모델을 전달하지 않는다.
4. 연결·도구·모델이 없거나 지정 가능 여부가 불분명하면 생성 전에 멈춘다. 로그인 방법 또는 확인한 대안을 제시하고, 동의 없이 v3 등 다른 모델이나 직접 API 호출로 대체하지 않는다.
5. 외부 전송·생성 권한과 예산을 확인한다. 음성은 기본 두 테이크일 수 있다. 실행 중이면 상태를 조회하고 중복 과금을 유발하는 재호출은 하지 않는다. 결과의 모델 정보가 있으면 요청과 대조하고, 없으면 요청한 모델과 검증 여부를 구분해 보고한다. 서명된 다운로드 링크는 만료되므로 프로젝트에 기록하지 않는다.
