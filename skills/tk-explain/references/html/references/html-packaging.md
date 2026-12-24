# HTML 다운로드와 미디어 내장

[HTML 출력](html-output.md)을 따르는 페이지에 다운로드·공유를 제공하거나 영상·이미지·자막을 넣을 때 해당 절만 읽습니다.

<a id="download-and-file-sharing"></a>
## 다운로드와 파일 공유

직접 작성한 HTML에 다운로드·공유를 제공하려면 [공용 내보내기 JavaScript](../assets/html-theme.js)와 필요한 CSS를 인라인으로 포함합니다. 숨긴 `button[data-ht-download]`에 접근성 이름을 붙이고, 공유를 제공할 때는 숨긴 `button[data-ht-share]`를 추가합니다. `[data-ht-export-status]`에 결과를 알립니다. `.ht-document-actions`에서 테마 왼쪽에 다운로드를 둡니다. 공용 전달 셸에서 조작 위치와 표시 여부는 [피드백 studio](feedback-studio.md#shell-tools)를 따릅니다. 셸만 따로 주입했다면 아래 명령을 실행합니다.
`python3 <tk-explain>/references/html/scripts/package_html.py --root <artifact-directory> --name document.html document.html`.
`<tk-explain>/references/html`은 호출자가 아니라 현재 설치된 모음의 해당 소유 스킬로 해석합니다.
연결된 페이지에는 `--name course.zip index.html lessons/one.html`을 사용하고 모든 로컬 의존성을 허용 목록에 넣습니다.
상대 경로를 보존하고 무관한 파일과 비밀은 제외합니다.
편집 후 원본을 내장합니다. 한 파일은 HTML로, 여러 파일은 압축 해제 후에도 내보내기 제어가 작동하는 ZIP으로 다운로드합니다.
단일 HTML은 [공용 전달 절차](feedback-studio.md#deliver-procedure)의 `deliver_page.py`로 만들 수 있습니다. 이 도우미는 전달본에서 피드백 기능과 원고 경로만 뺀 HTML을 다운로드에 넣고, 실제 내장 바이트가 공유본과 일치하는지 검사합니다.
직접 작성한 다중 파일 묶음은 후처리한 최종 파일을 같은 허용 목록으로 패키징한 뒤 위 명령에 `--check`를 추가해 검사합니다.
`--check`는 읽기 전용이며 각 HTML에 정확히 하나의 디코딩 가능한 payload가 있고 진입 경로·manifest·내장 파일이
명시한 이름과 최종 허용 목록 바이트에 대응하는지 확인합니다. 누락·손상·중복·불일치이면 전달하지 않습니다.
원본 중복과 STORE는 크기를 늘립니다. 큰 모음은 아카이브로 전달하고 뷰어 버튼의 한계를 공개합니다.

파일 시스템/네트워크에 접근하지 않습니다. JavaScript 없이는 동작을 숨기고 실패는 실시간 상태에 표시합니다.
`file://`가 아닌 보안 컨텍스트에서 `navigator.canShare`가 실제 HTML/ZIP `File`을 받아들일 때만 공유를 표시합니다.
클릭 시 로컬/미리보기 URL이 아니라 해당 파일로 `navigator.share`를 엽니다.
공유를 지원하지 않거나 실패하면 다운로드를 유지하고 취소는 조용히 처리합니다.
자동 호스팅/발행을 하지 않습니다. 바이트, ZIP 무결성/링크/재내보내기와 공유 대체 동작을 렌더링과 별도로 검증합니다.

<a id="self-contained-media"></a>
## 단일 HTML에 미디어 넣기

영상, 이미지, 포스터, 자막이 들어 있는 공유본은 HTML 하나로 엽니다. 원본 MP4·이미지·SRT와 작업 파일은 [작업공간 묶음](../../../../tk-artifacts/references/artifact-paths.md)에 보관합니다. 공유본용 MP4와 WebP 등은 먼저 압축하고 음성, 자막과 작은 글자를 확인합니다. 준비한 미디어는 데이터 URL로, 플레이어 자막 큐는 UTF-8 JSON으로 내장합니다. `deliver_page.py`는 `data-media-src` 재생기와 `data-media-download` 링크가 같은 로컬 파일을 가리키면 그 파일을 한 번만 넣으므로, 중복을 줄이는 후처리는 하지 않습니다. Base64는 바이트 수가 약 3분의 1 늘어나므로 호스트가 허용하는 최종 HTML 크기를 확인합니다.

HTML 파일만 빈 폴더에 복사해 실제 브라우저의 `file://`와 요청한 열람 호스트에서 검사합니다. 재생, 탐색, 이미지 표시, 첫 발화부터 자막 표시, 다운로드가 적용되면 실행까지 확인합니다. 상한을 넘으면 화면과 음질을 확인하며 공유 사본을 줄이거나 독립 HTML 여러 편으로 나눕니다. 각 HTML이 필요한 미디어를 자체 보유하도록 합니다.

<a id="media-check"></a>
### 재생과 다운로드 검사

```sh
node <tk-explain>/references/html/scripts/check-media.mjs <page.html|등록 Page의 view_url> [원본.mp4 ...] [--expect-loop] [--width 390]
```

설치된 Chrome을 음소거하고 외부 연결을 막은 채 로컬 HTML의 모든 영상을 클릭해 빠른 배속으로 끝까지 재생합니다. 다운로드가 있는 HTML에는 내장하기 전 원본을 함께 넘깁니다. 도우미가 이름이 같은 링크를 모두 눌러 받은 파일의 바이트를 원본과 대조합니다. 영상마다 크기, 길이와 종료 동작(`stopped`·`looped`)을 JSON으로 출력하고, `problem`이나 `page_errors`가 있으면 1로 끝납니다. 기본 재생 막대만 있는 영상은 화면 클릭 대신 스크립트로 재생할 수 있으며 이때 `started`가 `script`입니다. 자동 재생 영상은 클릭하지 않고 처음부터 다시 재생하므로(`autoplay`) 클릭 조작은 직접 확인합니다.

`unchecked`에 나온 소리 파일, 내부 프레임과 다운로드는 따로 검사합니다. 영상 밖의 버튼으로만 재생하는 페이지는 `clicking the video did not start playback`으로 실패하므로 그 버튼으로 직접 확인합니다. 자막 표시, 탐색과 피드백도 직접 확인합니다.

`http://127.0.0.1:<포트>/a/<id>` 형식의 등록 Page 주소를 넘기면 그 주소의 포트에만 연결을 열고 Page 안의 문서를 같은 방법으로 검사합니다. 기본 재생 막대만 있는 영상은 이때 항상 스크립트로 재생합니다. 결과를 등록 기록에 남기는 명령은 [최종 검증](../../../../tk-artifacts/references/library.md#최종-검증)에 있습니다.
