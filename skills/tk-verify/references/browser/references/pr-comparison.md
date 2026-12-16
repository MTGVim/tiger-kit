# PR용 전후 비교 이미지

[PR용 시각적 비교](../../verification/references/verification.md#visual-comparison) 기준에 맞게 `kind`를 고릅니다.

| 변경 유형 | 표시 기준 |
| --- | --- |
| 버그 수정 `fix` | AS-IS는 빨강, TO-BE는 초록으로 표시합니다. |
| 신규 `new` | 파랑으로 표시합니다. 변경 전 기능이 없음을 확인하고 AS-IS에는 ‘없음’을 씁니다. TO-BE에는 새 기능의 위치와 사용 결과를 보여 줍니다. |
| 삭제 `removed` | 파랑으로 표시합니다. AS-IS의 첫 테두리가 있던 자리에 TO-BE에서도 테두리를 두르고 `alternative`에 확인한 대체 방법이나 ‘대체 방법 없음’을 씁니다. |
| 합의가 필요한 동작 변경 `change` | 두 화면 모두 파랑으로 표시합니다. |

## 캡처와 합성

[시각 근거](visual.md)의 재현 조건과 원본 보존 절차를 따릅니다. 양쪽의 스크롤 위치도 일치시킵니다.

[비교 도구](../scripts/pr-comparison.mjs)는 호출자가 준비한 Node.js와 Playwright Chromium 세션을 사용합니다. [제공자 선택](../../verification/references/provider-selection.md)과 [실행 환경](environment.md)에 따라 현재 경로에서 Playwright의 `Page`와 `Browser` 객체를 사용할 수 있는지 확인합니다. 별도 실행이나 설치가 필요하면 먼저 해당 권한을 확인합니다. 관찰값, 선택자와 입력 예시는 근거 파일과 이미지에 남으므로 민감 정보가 없는 값만 사용합니다. 다음은 두 화면에 같은 태그를 붙여넣고 결과가 안정된 뒤 호출하는 예입니다. `helperUrl`은 설치된 비교 도구의 파일 URL입니다. `baseSha`와 `headSha`에는 실행 중인 빌드에서 확인한 커밋을 넣습니다.

```js
const { captureSide, composeComparison } = await import(helperUrl)
const sheet = ['신규', '긴급 처리', '보류', '완료']
const clip = { x: 160, y: 0, width: 540, height: 330 }
const observe = page => page.locator('li').allTextContents()
const before = await captureSide(basePage, {
  commit: baseSha, clip, observe, expected: ['신규', '긴급', '처리', '보류', '완료'],
  result: '4줄을 복사했는데 5줄로 들어갑니다',
  marks: [['li:nth-child(2), li:nth-child(3)', '‘긴급 처리’가 두 줄로 나뉩니다']],
})
const after = await captureSide(headPage, {
  commit: headSha, clip, observe, expected: sheet,
  result: '4줄을 복사하면 4줄로 들어갑니다',
  marks: [['li:nth-child(2)', '‘긴급 처리’가 한 줄로 들어갑니다']],
})
const comparison = await composeComparison(browser, {
  before, after, kind: 'fix', mock: true, sheet,
  title: '띄어쓰기가 있는 태그를 붙여넣을 때',
  steps: [['입력', '시트에서 복사한 태그 4줄'], ['조작', '태그 추가 화면의 입력칸에 붙여넣기']],
})
```

- `observe`는 화면을 바꾸지 않고 결과를 읽어 JSON으로 보존할 수 있는 값으로 반환합니다. 캡처 직전과 직후에 각각 `expected`와 비교합니다. 신규의 AS-IS와 삭제의 TO-BE에서는 사라진 대상의 개수가 0인지 등 부재를 직접 확인하고 `marks: []`를 사용합니다. 다운로드 내용, 다시 열었을 때의 저장값과 대체 방법은 별도로 실행해 확인합니다.
- `clip`은 현재 화면 안의 CSS 픽셀 단위 정수 범위입니다. `marks`의 선택자가 여러 요소를 찾으면 한 테두리로 감쌉니다. 표시할 영역에 테두리를 위한 4px 여유를 둡니다. `sheet`는 입력 행을 보여 줄 때만 넣습니다.
- 각 캡처는 원본 PNG 버퍼 `png`와 기록 `metadata`를 반환합니다. 기록에는 원본 해시, 캡처 범위, 잘라 낸 화면 기준 좌표, 관찰값과 결과 문장이 포함됩니다. 호출자가 승인된 근거 경로와 쓰기 잠금을 확인하고 원본과 JSON을 각각 `baseline/`과 `after/`에 보존한 뒤 합성합니다. 합성은 네트워크를 끈 별도 페이지에서 원본 위에 표시를 얹고 새 PNG 버퍼를 반환합니다. 별도 파일로 저장하고 [발행 근거](../../verification/references/publication-evidence.md)에 원본 두 경로를 연결합니다.

## 완성본 확인

도구는 관찰값 불일치, 캡처 중 좌표 변화, 원본이나 기록 변경, 테두리 이탈, 라벨 겹침과 여백 이탈, 다른 표시를 가로지르는 연결선을 검사합니다. 실패하면 해당 근거를 보존하고 입력이나 자르는 범위를 바로잡아 다시 확인합니다.

원본과 합성 PNG를 열어 제목과 결과 문장이 실제 관찰값에 맞는지, 각 테두리가 의도한 대상을 감싸는지, 라벨과 연결선이 판단에 필요한 값을 가리지 않는지 확인합니다. 선택자로 지정하지 않은 값의 가림과 문장의 의미는 직접 확인해야 합니다. 확인을 마친 뒤에만 주석을 `checked`로 기록합니다.

삭제 후에는 이전 좌표에 다른 값이 옮겨 왔는지 확인합니다. 다른 값을 빈자리로 표시하거나 스크롤과 대상 이동 때문에 위치를 비교할 수 없으면 공통 기준점이 보이도록 두 화면을 다시 캡처합니다. 여전히 비교할 수 없으면 한계를 기록하고 필수 근거의 발행을 보류합니다.

## 출처와 적용 판단

Playwright의 [캡처 구현](https://github.com/microsoft/playwright/blob/bc164873ac80976fdef1f27fa9ca05a376ab712b/packages/playwright-core/src/server/screenshotter.ts)과 [캡처 검사](https://github.com/microsoft/playwright/blob/bc164873ac80976fdef1f27fa9ca05a376ab712b/tests/page/page-screenshot.spec.ts)를 대조했습니다. 화면 안에서 자르는 방식은 유지하고(`keep`), 원본과 좌표를 함께 보존해 별도 페이지에서 표시를 합성합니다(`adapt`). 제품 페이지 전체를 자동으로 캡처하는 방식은 제외했습니다(`omit`).
