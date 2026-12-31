# PR용 전후 비교 이미지

[PR용 시각적 비교](../../verification/references/verification.md#visual-comparison)에 따라 변경 유형(`kind`)과 독자가 확인할 대상을 고릅니다. 설명에는 내부 코드값 대신 사용자가 겪는 결과를 씁니다.

| 변경 유형 | 표시 기준 |
| --- | --- |
| 버그 수정 `fix` | 변경 전은 배경 `#fff1f2`와 글자·선 `#d1001f`, 변경 후는 `#ecfaf4`와 `#00714f`입니다. |
| 신규 `new` | 파랑으로 표시합니다. 기존 기능이 없음을 확인하고 변경 전에 ‘없음’, 변경 후에 새 위치와 사용 결과를 표시합니다. |
| 삭제 `removed` | 파랑으로 표시합니다. 변경 전의 첫 테두리가 있던 자리에 변경 후에도 테두리를 두르고 `alternative`에 확인한 대체 방법이나 ‘대체 방법 없음’을 씁니다. |
| 합의가 필요한 변경 `change` | 두 화면 모두 파랑으로 표시합니다. |

## 캡처와 합성

[시각 근거](visual.md)에 따라 양쪽 화면의 크기와 스크롤 위치를 맞춥니다. 바뀐 대상과 주변이 함께 들어가는 화면을 2배 해상도로 캡처합니다. 판단에 어떤 주변 요소가 필요한지 확인한 다음 형식과 표시 대상을 직접 선택합니다. 정지 이미지와 [움직이는 비교](pr-motion.md)는 같은 형식을 씁니다.

- 일부만 바뀌면 기본값인 세로형 `tall`(720×1280)을 씁니다. 위에 변경 전, 아래에 변경 후를 놓고 표시 대상을 같은 배율로 확대합니다. 전후 대상이 멀리 떨어졌으면 각자의 위치를 보여 줍니다. 대상이 너무 넓어 글자를 읽기 어려우면 도구가 실패로 알리므로 가로형으로 바꾸거나 비교를 나눕니다.
- 배치·이동이나 화면 전체를 봐야 하면 가로형 `format: 'wide'`(1280×720)를 씁니다. 왼쪽에 변경 전, 오른쪽에 변경 후의 캡처 전체를 놓습니다.

가짜 응답으로 캡처할 때는 관찰한 응답 값을 씁니다. 관찰하지 못한 값은 먼저 읽기 전용으로 찾고, 찾지 못하면 이미지 설명에 `추정값`을 표시합니다.

두 형식 모두 화면마다 현재 위치와 사용자가 겪는 결과를, 화면 바로 아래에 표시한 대상의 설명을 씁니다. 표시가 둘 이상이면 테두리 옆 빈 곳에 번호를 붙이고, 빈 곳이 없으면 합성에 실패합니다. 완성본은 2배 해상도로 저장합니다.

<a id="cli-comparison"></a>
### CLI 설치본으로 비교하기

[제공자 선택](../../../../tk-computer-use/references/provider-selection.md)과 [실행 환경](../../../../tk-browser-use/references/environment.md)에 따라 Node.js와 설치된 Chromium의 직접 실행 권한, 실행 소유 임시 프로필과 headless 모드를 확인합니다. 기본 제공자 `playwright-cli`의 `run-code`에서는 파일 모듈을 가져오지 못할 수 있습니다. 일반 Node 스크립트에서 CLI의 실제 설치 폴더에 있는 Playwright와 [비교 도구](../scripts/pr-comparison.mjs)를 불러옵니다. 필요한 패키지나 브라우저가 없으면 설치·복구 승인을 먼저 확인합니다.

다음은 이미 사용할 수 있는 Chrome으로 합성을 시험하는 예입니다. 승인된 빈 작업 폴더에서 쓰기 잠금을 확보하고 아래 코드를 `compare.mjs`로 저장합니다. `helper`에 설치된 비교 도구의 절대 경로를 지정하고 실행합니다.

```sh
cli=$(command -v playwright-cli) &&
root=$(node -p 'require("node:path").dirname(require("node:fs").realpathSync(process.argv[1]))' "$cli") &&
node compare.mjs "$root/node_modules/playwright/index.mjs" "$helper"
```

```js
import { pathToFileURL } from 'node:url'
import { mkdir, writeFile } from 'node:fs/promises'
const { chromium } = await import(pathToFileURL(process.argv[2]))
const { captureSide, composeComparison } = await import(pathToFileURL(process.argv[3]))
const browser = await chromium.launch({ channel: 'chrome', headless: true })
try {
  const capture = async (dir, commit, expected, result) => {
    const page = await browser.newPage({ viewport: { width: 480, height: 240 }, deviceScaleFactor: 2 })
    await page.setContent(`<main style="padding:20px"><strong>이메일 알림</strong><p><span>${expected}</span></p></main>`)
    const side = await captureSide(page, {
      commit, result, expected, path: ['설정', '알림'], clip: { x: 0, y: 0, width: 480, height: 240 },
      observe: p => p.locator('span').innerText(),
      marks: [['span', result, 'strong']],
    })
    await mkdir(dir)
    await writeFile(dir + '/original.png', side.png)
    await writeFile(dir + '/metadata.json', JSON.stringify(side.metadata))
    return side
  }
  const before = await capture('baseline', 'aaaaaaa', '사용 안 함', '취소해도 알림이 꺼져 있습니다')
  const after = await capture('after', 'bbbbbbb', '사용', '취소하면 알림이 다시 켜집니다')
  const png = await composeComparison(browser, {
    before, after, kind: 'fix', mock: true, title: '알림 설정을 바꾸고 취소했을 때',
    steps: [['입력', '이메일 알림 끄기'], ['조작', '취소 누르기']],
  })
  await writeFile('comparison.png', png, { flag: 'wx' })
} finally {
  await browser.close()
}
```

시험용 화면과 해시는 발행 근거에서 제외합니다. 실제로는 해당 커밋의 빌드를 열고 같은 조작을 재현한 뒤 결과가 안정되면 캡처합니다. 선택자와 입력, 관찰값은 기록과 이미지에 남으므로 민감 정보가 없는 값만 사용합니다.

- `observe`는 화면을 바꾸지 않고 JSON으로 보존할 수 있는 값을 반환합니다. 캡처 직전과 직후에 `expected`와 대조합니다. 신규의 변경 전과 삭제의 변경 후에서는 대상 개수가 0인지 등 부재를 직접 확인하고 `marks: []`를 사용합니다. 다운로드 내용, 다시 열었을 때의 저장값과 대체 방법은 별도로 확인합니다.
- `path`는 `['주문 목록', '주문 1042']`처럼 화면 이름을 이동한 순서대로 적은 현재 위치입니다.
- `clip`은 현재 화면 안의 CSS 픽셀 단위 정수 범위입니다. 기본으로 화면 전체를 지정합니다. `marks`의 각 항목에는 대상 선택자와 설명, 필요하면 이름표 선택자를 넣습니다. 선택한 요소들을 한 테두리로 감싸므로 대상 주위에 4px 여유를 둡니다. `sheet`에는 보여 줄 입력 행을 배열로 넣습니다.
- 원본 PNG와 해시·좌표·관찰값을 담은 JSON을 각각 `baseline/`과 `after/`에 보존합니다. 도구는 네트워크를 끈 별도 페이지에서 합성합니다. 새 PNG를 따로 저장하고 [발행 근거](../../verification/references/publication-evidence.md)에 원본 두 경로를 연결합니다.

## 완성본 확인

도구는 관찰값 불일치, 캡처 중 좌표 변화, 원본이나 기록 변경, 테두리 이탈과 겹침, 글이 넘치는지 검사합니다. 표시 번호가 DOM에서 측정한 글자·조작 요소·다른 표시를 가리는지도 검사합니다. 실패하면 근거를 보존하고 대상, 형식 또는 캡처 범위를 바로잡아 다시 확인합니다.

원본과 합성 PNG를 열어 제목과 설명이 실제 관찰값에 맞는지, 테두리가 의도한 대상을 감싸는지 확인합니다. PR에 표시할 폭(세로형 380px, 가로형 본문 전체)으로 줄여도 설명을 읽을 수 있나요? 밝고 어두운 화면 모두 글자 대비가 4.5:1 이상인가요? 가상 요소나 그림 속 글자처럼 DOM 좌표만으로 판단하기 어려운 값까지 가림을 직접 확인한 뒤에만 주석을 `checked`로 기록합니다.

삭제한 위치에 다른 값이 옮겨 왔거나 스크롤과 대상 이동 때문에 비교할 수 없으면 공통 기준점이 보이도록 다시 캡처합니다. 여전히 비교할 수 없으면 한계를 기록하고 필수 근거의 발행을 보류합니다.

## 출처와 적용 판단

Playwright의 [캡처 구현](https://github.com/microsoft/playwright/blob/bc164873ac80976fdef1f27fa9ca05a376ab712b/packages/playwright-core/src/server/screenshotter.ts)과 [캡처 검사](https://github.com/microsoft/playwright/blob/bc164873ac80976fdef1f27fa9ca05a376ab712b/tests/page/page-screenshot.spec.ts)를 대조했습니다. 화면 안에서 자르는 방식은 유지하고(`keep`), 원본과 좌표를 함께 보존해 별도 페이지에서 표시를 합성합니다(`adapt`). 제품 페이지 전체를 자동으로 캡처하는 방식은 제외했습니다(`omit`).

[Playwright CLI의 의존성](https://github.com/microsoft/playwright-cli/blob/d959ce0253a77c2d3762a7d723991c27b42911b4/package.json)에서 Playwright를 확인했습니다. 설치본을 재사용하고(`keep`), 파일을 불러와야 하는 비교 작업만 일반 Node에서 실행합니다(`adapt`). 프로젝트에 별도 패키지를 추가하는 단계는 제외했습니다(`omit`).
