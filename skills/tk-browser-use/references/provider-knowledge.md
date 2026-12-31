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

계약을 고칠 때만 [증류 출처](#distillation-provenance)를 읽습니다.

<a id="distillation-provenance"></a>
## 증류 출처

계약 유지보수에는 다음 고정 revision의 출처를 사용한 뒤 설치된 제공자 버전의 정본 문서를 갱신하여 확인합니다. TigerKit의 기존 headless/근거 소유권을 유지합니다. 독립 postcondition 점검과 백그라운드/권한 확대 경계를 적용합니다. Upstream 설치기, 전역 입력 예시와 자동 런타임/권한 확대는 제외합니다.

- 제공자 registry URL은 유지보수자/공식 출처로 검토했습니다. Host-native 지원은 실제 도구 노출을 조건으로 합니다. 이 문서로 native 호스트의 실제 검증을 수행했다고 주장하지 않습니다.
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
