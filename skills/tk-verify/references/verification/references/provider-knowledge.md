<a id="provider-integration-knowledge"></a>
# 제공자 통합 지식

선택한 제공자의 절만 읽습니다. 절 목록은 [선택한 제공자 절](#selected-provider-section)에 있습니다. Registry capability는 가능한 기능이며 런타임 지원표가 아닙니다. 현재 버전, 호스트/플랫폼, 권한과 행동별 의미를 확인합니다. 설치와 누락된 권한은 범위가 제한된 `tk-wizard` 설정 인계에 속합니다. 검증 탐색 중 설치하거나 무제한 모드를 켜거나 focus를 바꾸는 설정을 열지 않습니다. 기억한 API 이름 대신 registry의 정본 문서와 제공된 호스트 지침을 사용합니다.

<a id="selected-provider-section"></a>
## 선택한 제공자 절

탐색이나 상호작용 전에는 아래 중 선택한 절만 읽습니다.

- [Playwright CLI](#playwright-cli)
- [Chrome DevTools MCP](#chrome-devtools-mcp)
- [Playwright](#playwright)
- [Browser CDP](#browser-cdp)
- [BrowserSkill](#browserskill)
- [BrowserMCP](#browsermcp)
- [Cua Driver](#cua-driver)
- [Codex Native](#codex-native)
- [Claude Native](#claude-native)
- [Open Computer Use](#open-computer-use)
- [Munim Computer Use](#munim-computer-use)

계약을 고칠 때만 [증류 출처](#distillation-provenance)를 읽습니다.

<a id="distillation-provenance"></a>
## 증류 출처

계약 유지보수에는 다음 고정 revision의 출처를 사용한 뒤 설치된 제공자 버전의 정본 문서를 갱신하여 확인합니다. TigerKit의 기존 headless/근거 소유권을 유지합니다. 독립 postcondition 점검과 백그라운드/권한 확대 경계를 적용합니다. Upstream 설치기, 전역 입력 예시와 자동 런타임/권한 확대는 제외합니다.

- Cua [독립 postcondition 예시](https://github.com/trycua/cua/blob/0f29c142d7fe3e05ea0ce276cee11b3a9725ba01/libs/cua-driver/examples/agent-sdks/native_driver.py)와 공식 백그라운드/플랫폼 및 검증 안내를 확인했습니다. 예시의 전역 데스크톱 입력은 승인된 백그라운드 adapter가 아닙니다. 불확실한 응답을 검증하는 동작만 유지합니다.
- 제공자 registry URL은 유지보수자/공식 출처로 검토했습니다. Host-native 지원은 실제 도구 노출을 조건으로 합니다. 이 문서로 native 호스트의 실제 검증을 수행했다고 주장하지 않습니다.
- Cua macOS drag(2026-10-05): `trycua/cua` revision `61ec8ac1d80df191bccd7fc9e9275123a809b2f7`,
  `libs/cua-driver/rust/crates/platform-macos/src/tools/drag.rs`(구현, schema와 거부 테스트), `libs/cua-driver/rust/Skills/cua-driver/MACOS.md`,
  `docs/content/docs/cua-driver/reference/mcp-tools/pointer.mdx`와 commit 근거를 확인했습니다. 독립 postcondition과 정확한 권한을 유지하고 foreground 전용 예외를 적용합니다. 데스크톱 범위 입력과 자동 권한 확대는 제외합니다. Native 테스트는 검사했지만 다시 실행하지 않았습니다.
- Cua macOS launch(2026-10-02): `trycua/cua` revision `8d4e7a08618611453794035f7ff6187f99f0c1e9`,
  `libs/cua-driver/rust/Skills/cua-driver/MACOS.md`,
  `libs/cua-driver/rust/crates/platform-macos/src/tools/launch_app.rs`와
  `libs/cua-driver/rust/crates/cua-driver-e2e/tests/installed_app_launch_macos_test.rs`를 확인했습니다. 제공자 소유 launch와 독립 focus 점검을 유지합니다. 사용자가 제공한 raw 실행 파일 wrapper 사례를 정확한 식별과 정리 점검을 통해 적용하며 활성화 우회책은 제외합니다. 시스템 임시 경로 조회와 wrapper 성공은 제공된 사건 근거이며 upstream의 보편적인 주장이 아닙니다. Native 테스트는 검사했지만 다시 실행하지 않았습니다.

- Cua scroll/token/snapshot(2026-10-07): `trycua/cua` revision
  `5227ad637590a15976413b1a33f8693fac0e9a7e`, macOS `tools/scroll.rs`, `tools/mod.rs`
  및 `tools/get_window_state.rs`, core `snapshot_store.rs`와 `window_state_view.rs`를 확인했습니다. 독립 postcondition과 foreground 권한을 유지합니다. 명시적 scroll 거부, token 소유 프로세스 식별과 선택적인 범위 제한 diff 읽기를 적용합니다. 전역 입력, 자동 권한 확대와 제공자 간 가정은 제외합니다. 공통 token/window-view 테스트는 검사했지만 다시 실행하지 않았습니다. macOS 실제 전달은 여기서 검증되지 않았습니다.

- Cua macOS 백그라운드 scroll과 축약 메뉴(2026-10-13): `trycua/cua`
  revision `ea32762c9207912eaa73622fda62835d9aef6206`과
  `c1c2b5fee428c3a39bebe5e77549c3d3525a608d`를 확인했습니다. 버전 조건부 AX scroll, 행동별 관찰 이동과 대상별 메뉴 조회를 유지합니다. 자동 foreground fallback은 제외합니다.
- Cua 다른 Space 캡처, 백그라운드 hover와 AX 문서 편집(2026-10-13):
  `trycua/cua` revision `a1637f5e2d7ed156f4f74130484c3ea9140bec3f`,
  `e1ed4f41cdc0bf77dc7d7e8f828ae775c75bf834`와
  `adadbe2f53b9227f95493d2a9a28a2911177001e`를 확인했습니다. 최신성, 행동 권한과 디스크 영속성 경계를 유지합니다. 암묵적 inspector 설정, 창 활성화와 제공자 내부 구현 복사는 제외합니다. Native 호스트 동작은 검증되지 않았습니다.

- 제공자와 무관한 macOS 실행(2026-11-02): `trycua/cua` revision `e6a88bf12766b6ab85e4ab51aac6e5007588e747`의 `platform-macos/src/tools/launch_app.rs`, `src/focus_steal.rs`와 `src/apps/nsworkspace.rs`를 확인했습니다. 비활성화 실행 요청, 알림 우선 복원과 만료 시간을 적용하되 provider 내부 코드, wildcard 억제와 응답 후 detached watchdog은 복사하지 않습니다. 패키지 helper는 정확한 bundle/executable만 감시하고 5초 안에 관찰을 마친 뒤 결과를 반환합니다. 복원과 무중단 focus 보존을 구별합니다. Native 실행은 여기서 검증되지 않았습니다.

- Playwright CLI 전환(2026-11-03): `microsoft/playwright-cli` revision
  `c2d8d199459d1480491bebf0a6b3587136b673fa`의 README·package.json·공식 Skill·running-code 참조·
  skillCheck.js·통합 테스트와 `microsoft/playwright-mcp` revision
  `ec572ee8354015293bed67145db21eed386e876d`의 README를 대조했습니다. 당시 npm 배포판은
  `@playwright/cli@0.1.23`입니다. **keep:** headless·실행 소유권·독립 postcondition·비밀/발행 경계를
  유지합니다. **adapt:** CLI 기본 선택, 선택적 공식 Skill과 버전별 도움말을 적용합니다. **omit:**
  자동 설치·권한 확대·사용자 프로필 attach·Skill 본문 복제와 MCP schema 상시 로딩을 도입하지 않습니다.
  PR #497 당시의 CLI/브라우저 부재와 Playwright `1.62.1` 도움말 진단은 역사적 근거이며,
  배포판 CLI의 실행 검증이 아닙니다. 후속 실험에서는 공식 CLI `0.1.23`과 실제 의존
  Playwright/`playwright-core` `1.65.0-alpha-2026-10-30`, 기존 Chrome `156.0.8078.74`를
  격리 headless 세션으로 실행했습니다. 별도 라이브러리 비교도 같은 버전으로 고정했습니다.
  공식 Skill 없이 CLI 도움말로 일반 입력·POST·파일 선택, SortableJS/HTML drag와 공개 API의
  Chrome 성능 trace를 실제 확인했습니다. 인증된 GitHub 첨부는 별도의 `Unverified`로 남깁니다.
  **adapt:** 성공한 기능을 같은 CLI 세션으로 대체합니다. **omit:** 비교적 쉬운 fixture의 성공을
  모든 앱의 보장으로 확대하거나 호환성 ID를 기술적 필수 의존성으로 취급하지 않습니다.

- 원격 디버깅 연결(2026-11-02): [Chromium `d7abebf49569e8b6d1cd24fba645b1dec8fd6bf6`](https://github.com/chromium/chromium/blob/d7abebf49569e8b6d1cd24fba645b1dec8fd6bf6/chrome/browser/devtools/remote_debugging_server.cc)의
  loopback socket factory·port fallback·포트 0 처리와 같은 revision의 `remote_debugging_server_unittest.cc`를
  읽었습니다. **keep:** 제공자의 전송 방식과 실제 endpoint를 유지합니다. **adapt:** 직접 실행의
  실행 소유 PID/프로필 대조를 연결 전 관문으로 구체화합니다. **omit:** 고정 포트·주소 옵션만으로
  소유권을 보장하는 가정과 새 실행 관리 체계를 도입하지 않습니다. Chromium 테스트 실행과 실제
  브라우저의 포트 충돌 재현은 이 문서 확인으로 입증되지 않습니다.

- 프로토콜 화면 녹화(2026-11-02): [CDP `92be9c279a8ff3af17009705bb357241932128e4`의 Page](https://github.com/ChromeDevTools/devtools-protocol/blob/92be9c279a8ff3af17009705bb357241932128e4/pdl/domains/Page.pdl)와
  같은 revision의 `Network.pdl` 시간 타입을 확인했습니다. **keep:** 이벤트별 ack·원래 시각·유휴
  화면의 마지막 프레임 유지와 제공자 소유권을 유지합니다. **adapt:** 선택한 프로토콜의 실제 시간
  필드와 움직임 구간의 전달 속도를 확인합니다. **omit:** 고정 30fps 수신 보장, optional 필드 지원
  가정과 반복 스크린샷으로 동영상을 대체하는 동작은 도입하지 않습니다. 실제 브라우저의 screencast
  프레임률은 프로토콜 명세만으로 검증되지 않습니다.

<a id="playwright-cli"></a>
## Playwright CLI

일반 웹 검증의 기본 실행 도구는 Microsoft `@playwright/cli`의 `playwright-cli`입니다. TigerKit은
검증 범위·판정·안전을, CLI는 조작·관찰을, 공식 Skill은 사용 방법을 담당합니다. 공식 Skill을
필수 의존성으로 삼거나 본문을 복제하지 않습니다. 실제 호스트에 노출된 공식 Skill이 있으면 읽고,
없으면 설치된 `playwright-cli --version`, `--help`와 필요한 명령의 `--help`로 진행합니다.
패키지 이름이 비슷한 제3자 CLI, `playwright test`, MCP와 구별합니다. 바이너리가 없으면
`npx`로 내려받거나 라이브러리 내부 경로를 우회 실행하지 않고 `tk-wizard`에 인계합니다.

### 실행과 관찰

- 실행 소유의 충돌 없는 `-s=<run-id>`를 모든 호출에 유지합니다. 첫 호출은 대상 URL 없이
  `open`으로 시작하고, 지원되는 명시적 `--config=<owned-file>`에
  `browser.isolated: true`, `browser.launchOptions.headless: true`와 실행 소유 `outputDir`를
  둡니다. 실제 설치 버전의 설정 schema와 기본 설정·환경 변수 영향을 확인합니다. 런타임의
  headless·프로필/컨텍스트·브라우저 버전과 실행 소유권을 입증한 뒤 `goto`로 대상에 진입합니다.
  실제 실행 모드는 관찰 가능한 실행 근거로 확인합니다. `--headed`, `--persistent`,
  `--profile`, `attach`, CDP endpoint와 extension 연결을 기본 경로에 섞지 않습니다.
- 번들 브라우저가 없다는 오류가 나도 자동으로 설치하지 않습니다. 이미 설치된 브랜드 브라우저가
  있으면 설치 버전의 설정 schema를 확인한 뒤, 같은 Playwright CLI의 실행 소유 설정에
  `browser.launchOptions.channel`(예: `"chrome"`)을 지정하는 무설치 선택지를 제시할 수 있습니다.
  채널을 자동으로 바꾸거나 사용자 프로필에 연결하지 않습니다. 선택한 채널에서도 명시적 headless와
  격리를 유지하고, 프로세스 인수·UA 및 컨텍스트 근거로 실제 headless 모드와 실행 소유 임시 프로필을
  확인합니다. 결과에 사용한 채널을 기록합니다. 입증할 수 없으면 `Unverifiable`로 남기며, 설치가
  필요하면 기존대로 `tk-wizard`에 인계합니다.
- 동일 세션의 CLI 호출은 같은 브라우저 상태를 재사용합니다. 기본 세션 이름이나 별도 녹화용
  브라우저를 만들지 않습니다. 시나리오 간 쿠키·저장소는 자동 초기화되지 않으므로 필요한 격리를
  설치 버전이 지원하는 컨텍스트 경계로 입증합니다. 재사용에는 실행·대상·인증 범위가 같아야 합니다.
- `snapshot`의 접근성 정보와 최신 요소 ref로 식별하고 `eval`로 필요한 DOM·기하만 관찰합니다.
  `click`, `hover`, `press`, `type`, `fill`, `drag`, `resize`, `screenshot`의 지원 옵션을 확인합니다.
  ref는 탐색/재렌더링 후 다시 관찰하며 스냅샷은 독립적인 픽셀 근거를 대신하지 않습니다.
- `console`과 요청 목록·상세 명령은 버전별 도움말로 확인합니다(명령 이름이 달라질 수 있습니다).
  HTTP 4xx/5xx와 전송 실패를 구분하고 상태·실패 이유 및 JavaScript 예외를 직접 확인합니다.
  기본 로그가 필요한 예외/요청을 보존하지 않으면 같은 세션의 공식 `run-code`에서 동작 **전에**
  `pageerror`, `request`, `response`, `requestfailed` 관찰자를 등록하고 리디렉션/탐색 뒤에도 확인합니다.
- 상세 요청 출력·console·snapshot·trace에는 비밀이 포함될 수 있습니다. 민감 페이지에서는 CLI가
  자동 저장/반환하는 로그까지 먼저 제한하고, 원시 헤더·본문을 출력하는 상세 명령을 실행하지 않습니다.
  필요한 비민감 필드만 허용 목록으로 추출합니다. 안전한 수집을 보장할 수 없으면 해당 분기를 중단합니다.
- 영역 캡처에는 `screenshot <ref>` 또는 같은 세션의 locator screenshot을 우선합니다. 스크롤 후
  대상 사각형·viewport·DPR과 실제 픽셀을 대조합니다. 테마는 지원 명령 또는 `run-code`의
  `page.emulateMedia`로 바꾸고 실제 렌더링을 확인합니다. viewport 크기만으로 모바일 입력·DPR까지
  검증했다고 주장하지 않습니다. 입력 후에는 요청/응답과 독립 postcondition을 확인합니다.

### 확장 기능과 정리

공식 `run-code`는 단일 `async page => { ... }` 함수이며 Node 전체 환경이 아닙니다.
`require`·`process`·파일시스템을 가정하지 않고 설치 버전의 제한을 확인합니다. `eval`은 페이지
문맥이며 브라우저 측 `run-code`와 다릅니다. 코드 실행도 인증·권한 확대·상태 변경 승인을 면제하지 않습니다.

영상은 호출한 검증 담당자의 동작 근거 시간 계약을 충족한 경우에만 manifest로 인계합니다.
`video-start`/`video-stop`의 파일 생성·컨테이너 fps는 이벤트별 원래 시각·전달 fps가 아닙니다.
CLI `0.1.23`에서는 같은 페이지의 `run-code`에서 CDP Session 이벤트와 원본 PNG 바이트를
실제 수집했습니다. 정밀 캡처는 호출한 캡처 담당자의 동작 근거 계약을 따릅니다. `tk-verify`는
그 소유의 `capture_motion.py`로 이 경로를 구현합니다. 이 도우미는 공식 CLI의 제한된 바이트 전달을 사용하며 Node
파일시스템·새 브라우저·별도 endpoint·MCP를 요구하지 않습니다. 원래 시각을 보존하는 CDP
이벤트 API 자체와 직접 연결을 구별합니다. 설치 버전에서 실패하면 그 미디어만 제한하고
자동으로 다른 제공자·브라우저를 실행하지 않습니다.

`tracing-start`/`tracing-stop`은 동작 진단용 Playwright Trace이며 Chrome DevTools Performance
Trace와 다릅니다. CPU 표본·레이아웃·페인트·User Timing이 실제 과제에 필요할 때만
[Chrome 성능 분석](performance-trace.md)을 읽고 같은 페이지의 공개 `browser.startTracing` /
`stopTracing` API를 사용합니다. 직접 CDP 연결이나 별도 MCP를 기본 요구 사항으로 두지 않습니다.
실제 누락 데이터를 입증한 경우에만 최소 특수 경로를 검토하며 일반 검증은 계속합니다.

종료 시 녹화·trace·관찰자·route를 정리하고 이 실행이 만든 세션만 `-s=<run-id> close`로 닫습니다.
연결한 외부 브라우저에는 문서화된 detach를 사용합니다. `close-all`, `kill-all`이나 다른 실행의
`delete-data`를 사용하지 않습니다. 실제 종료와 잔여물을 확인하며 인증 상태 파일은 비밀 규칙을 따릅니다.

<a id="chrome-devtools-mcp"></a>
## Chrome DevTools MCP

기존 명시적 설정을 읽기 위한 호환성 항목입니다. 이 저장소의 drag·성능·로컬 렌더링 과제를 위해
새로 설치할 기술적 필요는 입증되지 않았습니다. 기본 권고나 신규 설치 안내로 제시하지 않습니다.
설정된 launch/attach 모드와 유효 headless 설정을 검사합니다. 관리되는 pipe에는 TCP endpoint가 필요하지 않습니다. 전용 persistent profile에는 격리 한계를 밝혀야 합니다. 네트워크/console/DOM과 성능 도구는 설치 버전과 노출된 도구 목록에 따라 달라집니다. 브라우저 환경 참조의 attach, 소유권과 인증 요구 사항을 보존합니다.

<a id="playwright"></a>
## Playwright

기존 `playwright` ID는 선택적 MCP/저장소 어댑터입니다. 기본 CLI ID는 `playwright-cli`입니다.
저장소에 설치된 Playwright와 MCP를 구별합니다. Headless 옵션, 브라우저 바이너리, context 격리, transport와 실제 네트워크/console 도구를 확인합니다. 격리된 profile은 시나리오별로 격리된 context의 증거가 아닙니다. 최신 페이지 근거에서 selector를 확인합니다. 준비 상태를 탐지하려고 브라우저나 npm 패키지를 다운로드하지 않습니다.

<a id="browser-cdp"></a>
## Browser CDP

설치된 브라우저 CLI나 Puppeteer adapter는 현재 문서화된 진입점을 노출해야 합니다. Protocol URL에 더해 버전이 일치하는 help/저장소 지침을 사용합니다. 다른 CLI의 flag에서 해당 CLI의 flag를 추론하지 않습니다. 실제 CDP endpoint에는 브라우저 호출 전에 headless와 실행 소유권 증명이 필요하며, 관찰된 launch 경계 근거 후 명시적인 attach 선택이 필요합니다.

`Page.captureScreenshot`에서는 scroll된 페이지의 `clip`을 전달하기 전에 viewport 상대 대상 사각형을 문서 좌표로 변환합니다. 실제 픽셀을 검사합니다. `captureBeyondViewport: true`이면 보이는 viewport 밖의 fixed 요소가 캡처에 나타날 수 있습니다. Screenshot을 튜토리얼 overlay와 독립적으로 유지하고 캡처 한계를 보고합니다.

<a id="installed-chrome-cli-capture-caveats"></a>
### 설치된 Chrome CLI 캡처 주의 사항

제공된 2026-10-07 사건에서는 CLI `--screenshot`이 scroll된 빈 영역을 캡처했고, 높이 20000px 캡처가 멈췄으며, 유효 너비가 500px로 제한되었습니다. 이는 환경별 관찰이며 Chrome/CDP의 보편적인 한계가 아닙니다. 실제 viewport와 설치 버전의 동작을 검증합니다. 제한된 캡처와, 사용 가능하다면 제공자가 지원하는 영역 캡처를 우선합니다. 캡처를 위해 앞선 콘텐츠를 숨기는 것은 정확한 원본/상태를 보존하고 제품 화면을 복원하는 명시적으로 기록된 `capture_only_mutation`으로만 허용됩니다. 변경되지 않은 기하 구조를 입증할 수는 없습니다. 측정 도우미 자체가 문서 너비를 늘릴 수 있습니다. 먼저 측정하고 도우미가 영역을 벗어나지 않게 하며 최종 overflow 점검 전에 제거합니다. 빈 픽셀이나 잘린 픽셀은 수용 판정을 입증하지 않습니다.

시작 전에 `--user-data-dir`을 감시되는 소스 트리 밖의 literal 절대 실행 소유 경로로 선택하고 산출물 경로 소유권 점검 아래 같은 literal 경로로 삭제합니다. `mktemp`나 명령 치환으로 생성한 뒤 변수를 통해 삭제하지 않습니다. 즉시 정리와 남은 프로세스 점검을 유지합니다.

<a id="browserskill"></a>
## BrowserSkill

`bsk` CLI에는 extension/daemon과 선택된 Chrome/Edge profile이 필요합니다. 현재 upstream은 보이는 agent 창을 사용하며 사용자 tab을 빌릴 수 있습니다. 이는 선택적인 로그인 상태 자동화이며 TigerKit의 headless 전용 브라우저 수용 판정에는 적합하지 않습니다. 자동 fallback으로 사용자 profile을 빌리거나 extension 연결을 시작하지 않습니다. 불일치와 대안을 보고합니다.

<a id="browsermcp"></a>
## BrowserMCP

기본 권고 밖의 역사적/참고 메타데이터로 유지합니다. 명시적 요청 전에 유지보수 활동과 현재 문서를 다시 확인합니다. 참조 항목만으로 현재 준비 완료를 주장하거나 extension 연결을 headless 제공자로 취급하지 않습니다.

<a id="cua-driver"></a>
## Cua Driver

웹 검증은 Playwright가 시작한 헤드리스 브라우저만으로 실행할 수 있습니다. 실제 데스크톱 창을 백그라운드에서 확인할 때는 앱이 실행되는 그래픽 세션에 접근할 제공자가 필요합니다. Cua Driver의 `connect`는 에이전트에 MCP와 지원되는 스킬을 등록합니다. 설치 중 등록을 거절했어도 셸에서 `cua-driver call`을 사용할 수 있습니다. 셸 호출에는 대상 그래픽 세션에서 실행 중인 로컬 데몬과 필요한 앱 접근 권한이 있어야 합니다. [Cua Driver 빠른 시작](https://cua.ai/docs/cua-driver/quickstart) · [그래픽 세션과 원격 연결](https://cua.ai/docs/cua-driver/guides/vms-and-remote)

시작 또는 재시작 후 같은 세션에서 `cua-driver --version`으로 CLI 버전을 확인하고 `cua-driver status`로 데몬 응답을 확인합니다. macOS에서는 `cua-driver permissions status --json`이 반환한 실제 데몬의 Accessibility와 Screen Recording 상태를 확인합니다. 앱 목록 조회가 승인된 환경에서 설치 버전의 동작을 확인한 뒤 `cua-driver call list_apps '{}'`로 대상 앱을 찾습니다. 앱 목록은 대상 식별과 셸 호출의 데몬 호환성을 확인하는 근거입니다. 권한 동의 화면이 나타나면 별도 권한 확인 단계로 넘깁니다. 검증하려는 창의 접근성, 캡처와 백그라운드 전달은 실제 대상에서 확인합니다. [Cua Driver 운영 안내](https://cua.ai/docs/cua-driver/guides/operate)

Windows에는 대화형 사용자 세션이 필요하며 Linux 경로는 접근성과 디스플레이 지원에 따라 달라집니다. 백그라운드 전달은 앱과 세션의 지원 범위에 따릅니다. 최신 semantic token을 우선합니다. 창 범위 좌표에도 현재 캡처/배율과 관찰된 안전한 전달이 필요합니다. 다른 Space의 SwiftUI/canvas와 Wayland raw-key 한계가 시나리오를 막을 수 있습니다. Foreground 전달에는 별도 승인을 받습니다. 응답이 불확실하면 독립 postcondition을 확인한 뒤 입력 재시도 여부를 결정합니다.

<a id="semantic-identity-and-snapshot-reads"></a>
### 시맨틱 식별과 스냅샷 읽기

설치된 action schema가 허용하면 현재 `element_token`은 자체 process/window 식별 정보를 해석합니다. 해당 snapshot을 정확한 후보와 대조한 후에만 중복 `pid`를 생략합니다. 명시적인 `pid`나 window ID가 충돌하면 입력을 중단합니다. 어느 식별 정보도 몰래 우선하게 하지 않습니다. 알 수 없거나 오래된 token에는 식별 정보 추측이 아니라 새 읽기가 필요합니다. Snapshot 읽기와 좌표 action에는 각각 요구되는 process/window 필드를 유지합니다.

지원되는 Cua `get_window_state`에서는 전체 읽기(`since` 없음)로 시작하고 충분하다면 축약 tree 표현 하나를 사용합니다. 같은 process/window와 query/node/depth 범위가 안정적이면 알려진 전체 기준과 일관된 diff 연결에 대해 선택적으로 `since:<snapshot_id>`를 사용합니다. `since_status`, 잘림과 재색인 여부를 확인합니다. 새 snapshot ID와 현재 token을 사용하며 대체된 token을 재사용하지 않습니다. 범위 변경, 오래되거나 알 수 없는 기준, 잘림, 불확실한 연결 또는 부족한 근거가 있으면 기준을 관찰할 만큼 충분한 범위의 전체 읽기가 필요합니다. 전체란 diff 기준이 없다는 뜻이며 반드시 `full_output:true`라는 뜻은 아닙니다. Diff는 독립적인 현재 상태 근거가 될 수 있지만 빈 diff나 action 성공은 기준을 입증하지 않습니다. 시각적 기준에는 여전히 검사한 현재 픽셀이 필요합니다. 다른 제공자에 대해 이 capability를 추론하지 않습니다.

macOS의 다른 Space 캡처 지원은 현재 픽셀이나 accessibility 상태를 보장하지 않습니다. Chromium에서 다른 Space의 action이 성공하거나 screenshot에 `on_current_space:false` 또는 명시적인 오래된 상태 메모가 있으면 최신 postcondition 근거가 아닙니다. 숨겨진 페이지는 painting이나 AX 갱신을 멈출 수 있습니다. Action 전달과 상태 최신성을 분리합니다. 현재 UI 기준을 수용하기 전에 검증된 최신 읽기를 확보합니다. 그렇지 않으면 `Unverifiable` 또는 `Blocked`를 보고합니다. 검증만을 위해 다른 Space를 활성화하지 않습니다.

최근 Cua 기본 창 읽기는 닫힌 메뉴를 최상위 제목으로 축약할 수 있습니다. 기본 tree에 닫힌 메뉴의 자식이 없다는 사실은 메뉴 항목이 없다는 증거가 아닙니다. 범위가 제한된 `query`로 숨겨진 항목을 찾고 `invoke_menu`로 실행합니다. 기준에 실제로 전체 tree가 필요할 때만 `full_output`을 요청합니다. 열린 메뉴는 현재 읽기에서 노출되면 계속 관찰할 수 있습니다. 다른 제공자가 이 메뉴 표현을 공유한다고 가정하지 않습니다.

<a id="macos-electronchromium-scroll"></a>
### macOS Electron/Chromium 스크롤

macOS Electron/Chromium에서는 백그라운드 wheel 전달이 실패할 수 있지만 지원되는 Cua 버전은 accessibility hit-testing과 `AXScrollToVisible`로 scroll할 수 있습니다. 백그라운드 지원을 판단하기 전에 설치된 action schema, 버전과 응답을 확인합니다. 지원되는 백그라운드 경로를 우선하며 관찰된 이동을 요구합니다. 이전 또는 알 수 없는 버전의 지원을 추론하지 않습니다. 실제 `background_unavailable`이나 이동 없음 결과는 성공이 아닙니다. 동일한 백그라운드 재시도를 중단합니다. 권한 확대 전에 정확히 일치하는 기존 foreground 권한을 재사용하거나 요청합니다. 그렇지 않으면 기준을 `Blocked`로 남깁니다. `foreground_fallback:true`를 자동으로 켜지 않습니다. 이 action 계약을 drag, 다른 표면, 플랫폼이나 제공자에 일반화하지 않습니다.

<a id="macos-background-hover"></a>
### macOS 백그라운드 호버

Cua는 AX alternate UI, Electron page hover와 Electron main-process inspector 기반 hover에 대해 서로 다른 macOS 경로를 노출할 수 있습니다. 선택 전에 설치된 제공자의 실제 capability와 결과를 확인합니다. `hover`는 수동적 관찰이 아니라 action입니다. 이미 지원되는 제공자 내부 경로가 새 inspector port, 애플리케이션 launch flag, debugging 권한이나 런타임 설정을 허용하지는 않습니다. Action에 그런 권한 확대가 필요하면 자동으로 활성화하지 않습니다. 성공한 hover 응답을 믿는 대신 기대한 UI 변화를 독립적으로 관찰합니다.

<a id="macos-ax-document-text-writes"></a>
### macOS AX 문서 텍스트 쓰기

Accessibility 텍스트 쓰기는 앱의 문서 편집 모델이나 저장 파일을 갱신하지 않고 보이는 필드만 갱신할 수 있습니다. 수용 기준에 파일 영속성이 포함되면 실제 저장된 문서 상태를 검증합니다. 특히 autosave 문서에서는 AX 텍스트와 편집 표시만으로 부족합니다. 제공자의 `document_edited` 경고를 보존하고 최신 저장/readback이 불가능하면 영속성을 미검증으로 표시합니다. 일반 텍스트 입력 기준에는 무관한 디스크 점검이 필요하지 않습니다.

<a id="macos-drag"></a>
### macOS 드래그

macOS에서 Cua 창 범위 픽셀 `drag`는 foreground 전용이며 best-effort 백그라운드 action이 아닙니다. 먼저 백그라운드 drag를 시도하지 않습니다. `background_unavailable`로 거부되며 아무것도 보내지 않습니다. Gesture 자체가 필요하면 입력 전에 정확히 일치하는 기존 foreground 권한을 재사용하거나 요청합니다. 그렇지 않으면 `Blocked`를 반환합니다. 정확한 `window_id`와 최신 캡처 좌표를 연결하고 일시적인 최상위 창과 물리 pointer 이동을 고지하며, driver의 복원 시도 후 최신 상태, focus와 독립 postcondition을 검증합니다. 값 변경 결과가 목적이라면 동등할 때 지원되는 semantic action을 우선합니다. macOS AX에는 일반적인 semantic drag가 없습니다. 다른 action과 플랫폼에는 각각 관찰된 전달 계약을 적용합니다. 전역 데스크톱 입력으로 대체하지 않습니다.

<a id="macos-launch"></a>
### macOS 실행

Native 앱 launch에는 설치 버전의 `launch_app` schema와 포함된 `MACOS.md`를 읽고 문서화된 `launch_app({bundle_id})` 경로를 우선합니다. 검토한 구현은 `activates = false`로 실행을 요청하고 대상이 스스로 활성화되면 이전 최상위 앱을 다시 활성화합니다. 자체 활성화를 원천 차단하지 않으며 `self_activation_suppressed`는 복원 결과일 수 있습니다. true만으로 무중단 focus 보존을 입증하지 않습니다. 이전 최상위 앱/focus와 launch 후 최신 상태를 독립적으로 비교합니다. false이거나 필드가 없으면 긍정적인 증거가 아닙니다.

이 실행 규칙은 선택한 제공자와 무관하게 macOS 앱 launch에 적용합니다. Shell `open`, AppleScript 활성화나 자체 활성화하는 저장소 명령을 단독 대안으로 쓰지 않습니다. 제공자에 활성화 없는 실행 경로가 없으면 설치된 이 패키지의 [실행 helper](../scripts/launch-macos-background.js)를 사용할 수 있습니다. macOS의 JXA/AppKit을 사용하며 Swift 설치나 다른 입력 제공자는 필요하지 않습니다.

```bash
/usr/bin/osascript -l JavaScript <tk-verify>/references/verification/scripts/launch-macos-background.js --bundle-id <exact-bundle-id>
/usr/bin/osascript -l JavaScript <tk-verify>/references/verification/scripts/launch-macos-background.js --path <absolute-app-or-wrapped-executable-path>
```

`<tk-verify>/references/verification`는 현재 설치된 소유 패키지 경로입니다. 원시 executable은 아래 규칙으로 먼저 만든 `.app` wrapper 안의 정확한 실행 파일만 받습니다. 이미 실행 중인 대상은 중복 실행하거나 활성화하지 않고 거부하므로 기존 창을 재사용합니다. Helper는 `NSWorkspace.OpenConfiguration.activates = false`로 요청하기 전에 정확한 bundle/executable 대상의 활성화 알림을 구독하고 polling을 보조로 사용합니다. 감시는 실행 요청부터 최대 5초이며, 대상의 `isFinishedLaunching`을 관찰한 뒤의 활성화도 같은 기간 안에서 집계한 뒤 종료합니다. 응답 뒤에 감시 프로세스를 남기지 않습니다. 사용자가 다른 앱으로 전환하면 이전 앱으로 되돌리지 않고 중단합니다.

JSON의 `pid`, `prior_frontmost_pid`, `final_frontmost_pid`, `self_activation_suppressed`, `activation_count`, `late_activations`, `ok`와 `error`를 읽습니다. `late_activations`는 정확한 대상의 `isFinishedLaunching`을 처음 관찰한 뒤에 확인한 활성화 횟수입니다. 별도 큐에서 실행되는 completion callback에는 의존하지 않습니다. `NSApplication`의 실행 완료 신호를 보내지 않는 앱은 timeout으로 중단하며 창의 준비 상태는 별도로 확인합니다. `self_activation_suppressed: true`는 감시 종료 시 이전 앱으로 돌아왔다는 뜻이며 `activation_count: 0`이나 같은 key window를 보장하지 않습니다. `osascript`의 exit 0도 launch 성공을 뜻하지 않습니다. `ok: false`, 누락된 식별 정보, timeout이나 focus 변경이면 검증을 중단합니다. 복원되었더라도 `activation_count > 0`이면 무중단 백그라운드 실행 성공으로 처리하지 않습니다. Helper 결과와 별개로 실행 전후 frontmost 앱, focus/key window와 정확한 후보 process/window의 준비 상태를 선택한 제공자로 독립 검증하고, 바뀌었거나 확인할 수 없으면 중단합니다.

되돌리기 방식은 대상 앱이 몇 프레임 동안 앞으로 나와 사용자 키 입력을 받을 수 있고, 복원 자체도 이전 앱을 activate하는 focus 변경입니다. 사용자가 감시 중 대상을 직접 선택한 경우와 자체 활성화를 구별할 수도 없습니다. 5초 뒤의 지연 활성화는 감시하지 않습니다. 이러한 한계는 제공자의 복원 경로에도 적용하며 정확한 foreground 승인을 대신하지 않습니다. Helper는 앱 실행만 담당합니다. 실행 후 상호작용 제공자를 말없이 바꾸거나 raw 입력을 허용하지 않습니다.

Bundle이 없는 이미 컴파일된 raw 후보에는 실행 소유 `.app` wrapper가 정확히 그 실행 파일을 복사(symlink가 아님)하고 별도의 `CFBundleIdentifier`를 사용하여 설치된 release가 조회에서 선택되지 않게 할 수 있습니다. 필요한 자원, library, 작업 디렉터리와 런타임 설정을 보존합니다. 이동으로 후보가 달라지거나 지원되지 않는 signing/설정 우회책이 필요하다면 동등성을 주장하지 말고 중단합니다. 제공자 launch나 helper 실행 전에 등록된 식별 정보가 이 wrapper의 정확한 경로와 후보로 해석되는지 검증하고 반환된 process/window를 연결합니다. 등록만으로 조회를 입증하지 못합니다. 플랫폼이 시스템 임시 경로를 무시하면 `<state-root>/tmp/` 같은 점검된 실행 소유 비시스템 임시 위치를 사용합니다. 등록이 미해결이면 `Blocked`입니다. 등록은 일시적이며 실행 소유입니다. 앱 설치나 기존 식별자의 대체가 아닙니다. 정리 시 이 실행의 등록만 해제하고 wrapper를 삭제합니다. 설치된 release의 등록을 해제하거나 제거하지 않습니다.

다른 제공자/플랫폼에는 자체적인 현재 launch 근거가 필요합니다. 이 macOS 의미가 해당 호환성을 입증하지 않습니다.

<a id="codex-native"></a>
## Codex Native

현재 공식 computer-use 문서와 실제 호스트가 알리는 API를 읽습니다. Native 앱 접근이 활성화되어 호출할 수 있을 때만 이 제공자를 노출합니다. 브라우저 전용 capability로는 native 창을 검증할 수 없습니다. Standalone Codex CLI, 앱 이름이나 설치된 SDK는 내장 데스크톱 접근을 입증하지 못합니다. 전달이나 권한이 알 수 없거나 비활성화되어 있으면 시나리오를 차단합니다.

<a id="claude-native"></a>
## Claude Native

실제 호스트의 공식 CLI 안내와 거기서 연결하는 Desktop 안내를 읽습니다. 현재 CLI 자격 조건은 Desktop 및 비대화형 세션과 다릅니다. 앱별 권한과 도구 노출을 관찰해야 합니다. CLI computer use는 세션 동안 다른 앱을 숨기고 데스크톱 접근을 잠글 수 있습니다. 보장된 백그라운드 상호작용으로 안내하지 않습니다. 호스트 prompt와 정확한 작업 승인을 따릅니다. 앱 거부를 우회하거나 Cowork/CLI/Desktop이 모든 capability를 공유한다고 가정하지 않습니다.

<a id="open-computer-use"></a>
## Open Computer Use

유지보수자 README와 노출된 도구 schema를 사용합니다. Accessibility, 경로 지정/백그라운드 입력, 화면 캡처와 전역 action은 OS마다 다릅니다. 선택 사항으로 유지합니다. 백그라운드 전용 기준에 선택하기 전에 최신 앱/창 식별 정보와 실제 전달을 입증합니다.

<a id="munim-computer-use"></a>
## Munim Computer Use

유지보수자 README와 실제 플랫폼/도구 schema를 사용합니다. 다른 곳에는 백그라운드 지원 경로가 있어도 일부 Windows 경로와 Linux pointer 입력은 실제 pointer를 움직일 수 있습니다. 로그인 상태의 브라우저 extension 연결은 독립적인 신뢰 경계입니다. 선택 사항으로 유지하며 일괄적인 백그라운드 또는 플랫폼 간 capability 주장을 피합니다.
