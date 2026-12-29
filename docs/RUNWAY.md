# Runway 영상 생성: 호스팅 MCP

텍스트나 이미지로 새 클립을 만들 때 [Runway MCP](https://runwayml.com/mcp)를 쓴다. [Runway Dev MCP](https://docs.dev.runwayml.com/guides/plugin/)는 API 개발용으로, 직접 영상을 생성하지 않는다. 기존 영상의 컷 편집·자막·렌더링만 요청받았다면 Video Director를 사용하고 소스를 Runway에 보내지 않는다.

## 세션과 권한

Runway 조회·견적·생성은 실제 도구가 노출된 메인 세션에서만 한다. Orche 워커는 메인의 MCP나 `tool_search`를 상속하지 않는다. 워커에서는 숏 카드·입력 ID·예산 확인 사항을 작업 결과로 메인에 반환하고 허용된 로컬 작업만 진행한다. 워커에 도구가 없다는 이유로 서버를 등록하거나 로그인·직접 API 호출을 하지 않는다.

## 연결 (메인 세션, 사용자당 한 번)

`/mcp`에 `runway`가 없을 때만 터미널에서 첫 명령을 실행한다. 로그인이 필요하면 두 번째 명령으로 브라우저에서 계정과 접근 권한을 확인하고 승인한다.

```sh
pi mcp add runway --url https://mcp.runwayml.com/mcp --exposure deferred --description 'Runway video generation from text or images. Check available tools, model settings and credit budget before generating. Generations cost Runway credits.'
pi mcp login runway
```

실행 중인 Pi에서는 `/reload` 후 `/mcp`로 연결 상태와 도구를 확인한다. `/workbench doctor`는 MCP 인증을 검사하지 않는다.

## 도구 선택

현재 노출된 도구의 스키마를 기준으로 한다. 지연 도구는 `tool_search`가 있을 때 아래 이름으로 검색한다. 한 번의 생성에 여러 도구를 중복 호출하지 않는다.

| 단계 | Runway MCP 도구 | 범위 |
|---|---|---|
| 모델·입력 확인 | `list_models`, `get_model` | 입력 종류·길이·비율·화질 등 요청과 비교 |
| 견적 | `estimate_cost` | 실제로 제출할 설정과 횟수 기준. 견적만 요청하면 여기서 종료 |
| 새 영상 | `generate_video` 또는 `generate_multishot_video` | 승인된 자료와 예산 범위에서만 실행 |
| 진행 확인 | `get_task` | 기존 작업 ID로 상태 확인. 응답이 늦다고 다시 제출하지 않음 |

[숏 카드와 연출 예시](video/runway-video/SKILL.md)를 참고한다. 자료 업로드·공유 링크 생성·크레딧 구매는 별도 권한이 필요하다.

## 생성과 검수

1. 기획·프롬프트·견적만 요청받았다면 생성하지 않는다. 예를 들어 “이 스틸로 세로 5초 오프닝의 프롬프트만 작성”은 업로드 없이 피사체 동작, 카메라 이동, 끝 프레임을 문장으로 정리한다.
2. 위 표에서 해당하는 도구와 입력 스키마를 확인한다. 모델별로 지원하는 입력, 길이, 화면비, 해상도와 비용을 확인하고 사용자 요청과 대조한다. 연결이나 지정 모델이 없으면 직접 API나 다른 모델로 임의 대체하지 않는다.
3. 참조 자료의 사용 권리·외부 전송 허용 여부와 생성 횟수·크레딧 예산을 확인한다. 실제 생성은 Runway 계정의 크레딧을 쓴다. 비용이나 승인 범위가 불분명하면 생성 전에 확인한다.
4. 작업 ID가 반환되면 해당 작업의 상태를 조회한다. 시간 초과나 응답 유실만으로 다시 생성하지 않는다. 결과를 저장한 뒤 재생해 길이·화면비·동작·장면 연결을 확인하고 검증하지 못한 항목은 구분한다. 생성 장면을 실제 게임플레이로 표시하지 않는다.
