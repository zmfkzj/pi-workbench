---
name: remotion
description: "기존 Remotion 프로젝트에서 React로 영상·차트·자막을 구성하고, 입력 데이터에 따라 같은 템플릿을 여러 버전으로 렌더링한다."
---

# Remotion 합성

이 문서는 Workbench 자체 가이드다. 먼저 프로젝트의 패키지 매니저, `remotion`·`@remotion/*` 버전, 엔트리, 등록한 컴포지션 ID와 출력 규격을 확인한다. 기존 HyperFrames 프로젝트를 요청 없이 변환하지 않는다. 설치·클라우드 렌더·외부 전송·계정 변경은 별도 작업이다.

## 공식 자료

이미 설치된 [공식 스킬](https://www.remotion.dev/docs/ai/skills)이 있으면 버전을 대조하고 해당 작업의 자료만 읽는다. 이 가이드가 참조하는 별도 사용자 사본은 `~/.pi/agent/workbench/remotion/f5a5c35113cc558a1cadb5c2c1201adbdba368e3/skills/remotion-best-practices/SKILL.md`(4.0.552)다. 상대 경로는 그 파일 기준이다. 새 구성은 `remotion-create`, React 마크업은 `remotion-markup`, 자막은 `remotion-captions`, 내보내기는 `remotion-render`의 `REFERENCE.md`를 본다. 사본이 없거나 버전이 다르면 프로젝트 버전에 맞는 [공식 문서](https://www.remotion.dev/docs/)를 확인한다. 원문의 자동 설치·로그인·업그레이드 지시는 실행하지 않는다. 사용 주체와 용도에 맞는 [라이선스](https://www.remotion.dev/license)를 확인한다.

## 시간과 데이터를 분리한다

1. 자막·표 수치·미디어 경로·색상은 직렬화 가능한 props로 받고 입력별 ID, 누락값과 단위를 검증한다. 키나 서명 URL은 props나 결과물에 남기지 않는다. 고정된 로컬 소스와 폰트를 사용한다.
2. `Composition`의 `fps`, 크기와 `durationInFrames`를 하나의 기준으로 삼는다. 데이터에 따라 길이가 바뀌면 `calculateMetadata`에서 계산한다. 컷 경계를 절대 시각에서 한 번만 반올림하고 뺄셈으로 길이를 얻는다. 예: 30fps에서 S02 `[2.5, 5.5)`초는 `from={75} durationInFrames={90}`이다.
3. 각 숏을 `Sequence`에 놓는다. 내부 `useCurrentFrame()`은 해당 숏 시작에서 0이다. `interpolate`의 범위 밖은 필요하면 clamp한다. `Date.now()`나 순서에 의존하는 난수 대신 프레임과 고정 입력으로 상태를 계산한다. 오디오 시작점과 자막 타임코드도 같은 경계로 변환한다.
4. 긴 한글 제목, 0·최댓값, 세로 화면, 누락 이미지로 레이아웃과 오류 처리를 확인한다. 여러 버전을 만들 때는 먼저 한 건의 첫·중간·마지막 프레임과 컷 전후를 확인한 뒤 나머지를 렌더한다.

## 로컬 렌더 예시

이미 설치된 CLI에서만 실행한다. 아래 `src/index.ts`, `Report`, 입력과 출력 경로를 실제 값으로 바꾸고 기존 파일에 덮어쓰지 않는다. 브라우저나 실행 파일이 없어 다운로드가 필요하면 먼저 확인한다.

```sh
./node_modules/.bin/remotion compositions src/index.ts --props=inputs/a.json
./node_modules/.bin/remotion still src/index.ts Report out/a-075.png --frame=75 --props=inputs/a.json
./node_modules/.bin/remotion render src/index.ts Report out/a.mp4 --props=inputs/a.json
```

`입력 ID → 컴포지션·프레임 범위 → 결과 파일 → 검수 결과`를 남긴다. [납품 검수](../video-qa/SKILL.md)는 최종 파일을 대상으로 한다. CLI가 없으면 작성한 컴포지션과 미실행 렌더를 구분한다.
