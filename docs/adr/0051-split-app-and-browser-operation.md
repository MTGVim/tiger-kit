# ADR 0051 · 앱과 브라우저 조작을 tk-verify에서 나눈다

상태 · 2026-12-31 채택. [ADR 0015](0015-consolidate-skill-entrypoints.md)의 웹·데스크톱 검증 통합 가운데 조작 절차의 위치를 바꿉니다.

## 배경

데스크톱과 브라우저 조작 절차가 `tk-verify` 안에만 있어, 검증이 아닌 조작 요청에서는 에이전트가 이 절차를 찾지 못했습니다. 로그인이 필요한 파일을 사용자의 브라우저로 받으면서 절차를 읽지 않아, 주소를 열 때마다 브라우저가 앞으로 나와 사용자를 방해한 일이 있었습니다.

## 결정

- `tk-computer-use`는 데스크톱 앱과 창의 조작, 포커스 보존, 공유 상태 안전, 제공자 선택과 선호 설정 도우미를 소유합니다.
- `tk-browser-use`는 웹 페이지 조작과 파일 받기, headless 환경, 세션, 인증과 브라우저 제공자의 지식을 소유합니다.
- `tk-verify`는 기준별 판정, 근거와 보고를 소유하고 두 스킬의 절차를 읽습니다.
- 사용자의 로그인된 브라우저는 검증이 아닌 일반 작업에서 별도 승인을 받은 경우에만 씁니다. 검증의 headless 조건에는 예외를 두지 않습니다.
- 선호 설정 파일 `~/.config/tigerkit/verify.json`과 `tk-browser-verify` 보호 입력 경로는 기존 설치와 호환되도록 그대로 둡니다.

Cua Driver의 [Windows](https://github.com/trycua/cua/blob/c50e1fa46f94b3771b674da5f0695c280045b64a/libs/cua-driver/rust/Skills/cua-driver/WINDOWS.md)와 [브라우저](https://github.com/trycua/cua/blob/c50e1fa46f94b3771b674da5f0695c280045b64a/libs/cua-driver/rust/Skills/cua-driver/BROWSER.md) 안내에서 백그라운드 우선, 주소를 여는 셸 명령을 피하는 원칙과 기존 프로필 연결을 사용자가 허용하는 경계는 그대로 따릅니다(`keep`). 앞 창은 도구의 응답과 별개로 관찰합니다(`adapt`). 기존 프로필의 디버깅 연결 절차와 도구별 명령 목록은 옮기지 않습니다(`omit`).

## 다시 검토할 조건

조작 요청에서 두 스킬이 여전히 선택되지 않거나, 검증 요청이 조작 스킬로 잘못 가는 일이 실제로 생기면 설명과 경계를 다시 정합니다.
