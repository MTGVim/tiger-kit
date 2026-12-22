# PR용 움직이는 비교

정지 비교 이미지만으로 전하기 어려운 변화를 짧은 WebP로 보여 줍니다. 조작 횟수, 창이 열리는 순서, 로딩처럼 시간에 따라 바뀌는 상태가 대상입니다. [PR용 전후 비교 이미지](pr-comparison.md)를 먼저 만들고 그 옆에 더합니다. 비교 이미지는 움직임을 볼 수 없는 독자를 위한 필수 근거로 유지합니다.

## 만들지 판단하기

다음 중 하나라도 해당하면 움직이는 비교를 생략하고 이유를 발행 미리보기에 한 줄로 적습니다. 정지 비교 이미지는 그대로 진행합니다.

- 분기점과 최종 커밋에서 같은 데이터와 조작으로 녹화할 수 없습니다.
- 신규 기능처럼 비교할 기존 조작이 없습니다.
- 개인정보나 비밀을 가린 상태로 녹화할 수 없습니다.
- 20초나 10MB 안에 담을 수 없습니다. 단계를 줄여도 넘으면 생략합니다.
- 앱이 iframe 표시를 막거나 필요한 도구를 준비할 수 없습니다.
- 사용자나 저장소 설정이 `evidenceMedia.enabled: false`를 명시했습니다. 값이 없을 때의 기본값은 생략 사유가 아닙니다.

## 화면 규격

정지 이미지와 같은 형식, 변경 유형과 색을 씁니다.

| 항목 | 규격 |
| --- | --- |
| 세로형 `tall` | 720×1280입니다. 일부만 바뀔 때 기본으로 씁니다. 전체 화면에서 시작해 누르거나 입력할 곳을 카메라가 확대하며 따라갑니다. |
| 가로형 `wide` | 1280×720입니다. 배치·이동이나 화면 전체의 변화를 한눈에 봐야 할 때 쓰며 카메라를 고정합니다. |
| 순서 | 변경 전, 변경 후, 정지 비교 이미지 4초 순입니다. |
| 상단 | 전후 구분, 클릭 횟수와 `주문 목록 › 주문 1042`처럼 현재 위치를 표시합니다. |
| 하단 | 자막을 한 번에 한 문장씩 보여 줍니다. |
| 조작 | 커서, 클릭 물결과 입력한 키를 표시합니다. 비밀번호 같은 비밀 입력칸의 글자는 가립니다. |
| 파일 | 초당 30프레임의 무손실 WebP이며 계속 반복합니다. 전체 20초, 10MB 이하입니다. |

내레이션은 사용자가 요청할 때만 넣습니다. 이때는 출력 이름을 `.mp4`로 지정해 소리 없는 영상을 만들고 [tk-video](../../../../tk-video/SKILL.md)에 음성과 합성 고지 조립을 맡깁니다.

## 녹화와 합성

[비교 도구 실행 조건](pr-comparison.md#cli-comparison)과 같은 Node.js, Playwright와 Chrome을 사용합니다. `ffmpeg`와 WebP 도구 모음의 `img2webp`, `webpmux`도 필요합니다. 녹화 전에 `command -v ffmpeg img2webp webpmux`로 확인하고, 없으면 설치 승인을 먼저 받습니다.

```js
const { recordSide, composeMotion } = await import(pathToFileURL(motionHelper)) // scripts/pr-motion.mjs
const record = async (side, commit, url, steps) => {
  const context = await browser.newContext({ storageState }) // 승인된 로그인 상태와 모의 응답은 여기에 설정합니다.
  try {
    return await recordSide(context, {
      side, commit, url, steps, kind: 'fix', format: 'tall', dir: `motion-${side}`,
      observe: frame => frame.locator('#address').innerText(), expected: '1204호',
    })
  } finally {
    await context.close()
  }
}
const before = await record('before', baseCommit, baseUrl, [
  { path: ['주문 목록'], caption: '주문 상세로 들어갑니다.', click: '#order-1042' },
  { path: ['주문 목록', '주문 1042'], caption: '창에서 주소를 고칩니다.', focus: '.dialog', type: '1204호', click: '#save' },
  { path: ['주문 목록', '주문 1042'], caption: '저장됐습니다.', focus: '#address' },
])
const after = await record('after', headCommit, headUrl, afterSteps)
await composeMotion({ before, after, card: 'comparison.png', output: 'comparison.webp' })
```

- 단계마다 `path`(현재 위치)를 적습니다. 세로형에서는 누를 곳도 `focus` 안에 들어가야 하며, 앱이 클릭을 받지 못하면 녹화가 실패합니다. `focus`는 카메라가 담을 선택자, 선택자 배열 또는 `{x, y, width, height}`이며 생략하면 `click` 대상을 따라갑니다. 다음 화면의 요소를 `focus`로 지정하면 그 요소가 보일 때까지 기다립니다.
- 한 단계 안에서 `type`, `press`, `click` 순서로 실행합니다. `type`은 이미 포커스를 받은 칸에 입력하므로 필요하면 앞 단계에서 누릅니다. 큰 행의 한 지점을 누를 때는 `at: {x, y}`를, 화면을 더 보여 줄 때는 `hold`(밀리초)를 씁니다.
- 마지막 단계의 `focus`에는 결과를 입증하는 값을 넣습니다.
- 앱 화면이 1280×720이 아니면 전후에 같은 `app: {width, height}`를 지정합니다. 모바일은 실제 확인한 화면 크기를 씁니다.
- `observe`는 녹화가 끝난 앱 화면에서 실제 결과를 읽습니다. `expected`와 다르면 실패합니다.
- 앱과 같은 출처의 빈 주소에 비교 틀을 띄우고 그 안의 iframe에서 앱을 실행합니다. 제품 파일은 바꾸지 않습니다. 이 틀과 효과를 `capture_only_mutation`에 기록합니다.

## 녹화 범위와 판정

[동작 근거](motion-evidence.md)의 인증, 데이터 변경 승인, 개인정보 보호와 정리 조건을 그대로 적용합니다. 정지 비교 이미지와 움직이는 비교에 필요한 조작은 하나의 승인 범위로 묶어 미리 확인합니다. 승인된 범위에서 되돌릴 수 있는 조작이나 모의 응답을 쓰는 조작만 녹화를 위해 다시 실행합니다. 결제처럼 되돌릴 수 없는 조작은 모의 응답으로 바꾸거나 움직이는 비교를 생략합니다.

통과 여부는 효과가 없는 원본 캡처와 실행 중 확인한 값으로 판정합니다. 움직이는 비교는 설명 자료이며, 조작을 읽도록 넣은 대기는 앱의 실제 속도가 아닙니다. 녹화하지 않은 장면을 정지 화면으로 채우지 않습니다.

## 완성본 확인

완성한 WebP를 처음부터 끝까지 재생하고 주요 시점의 화면을 열어 확인합니다.

- 전후의 데이터, 입력값과 결과가 정지 비교 이미지와 같은가요?
- 클릭 횟수와 현재 위치가 실제 조작과 맞고, 자막을 읽을 시간이 있나요?
- 카메라가 누르는 곳과 결과를 모두 보여 주고, 키 표시가 판단에 필요한 값을 가리지 않나요?
- 개인정보, 비밀이나 내부 주소가 어느 장면에도 보이지 않나요?

하나라도 어긋나면 해당 단계를 고쳐 다시 녹화합니다. 검사한 파일의 경로, 두 커밋, 크기, 길이와 함께 발행 담당자에게 선택 자료로 넘깁니다.
