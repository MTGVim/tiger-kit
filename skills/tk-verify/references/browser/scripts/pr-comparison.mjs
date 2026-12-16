import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'

const BLUE = '#0969da'
const digest = bytes => createHash('sha256').update(bytes).digest('hex')
const nonempty = value => typeof value === 'string' && value.trim().length > 0

async function measure(page, clip, marks) {
  return Promise.all(marks.map(async ([selector, label]) => {
    assert(nonempty(selector) && nonempty(label), '표시할 대상과 라벨이 필요합니다.')
    const targets = await page.locator(selector).all()
    const boxes = await Promise.all(targets.map(target => target.boundingBox()))
    assert(boxes.length && boxes.every(b => b && b.width > 0 && b.height > 0), '표시할 대상이 보이지 않습니다.')
    const x = Math.min(...boxes.map(b => b.x)), y = Math.min(...boxes.map(b => b.y))
    const width = Math.max(...boxes.map(b => b.x + b.width)) - x
    const height = Math.max(...boxes.map(b => b.y + b.height)) - y
    return { selector, label, box: { x: x - clip.x, y: y - clip.y, width, height } }
  }))
}

export async function captureSide(page, { commit, clip, marks, observe, expected, result }) {
  assert(typeof commit === 'string' && /^[a-f0-9]{7,64}$/.test(commit), '커밋 해시가 필요합니다.')
  assert(Array.isArray(marks) && marks.length <= 2, '한 화면에 두 곳까지 표시합니다.')
  assert(typeof observe === 'function' && expected !== undefined && nonempty(result), '결과 문장과 관찰 조건이 필요합니다.')
  const viewport = page.viewportSize()
  assert(viewport, '고정된 화면 크기가 필요합니다.')
  const { x, y, width, height } = clip
  assert([x, y, width, height].every(Number.isInteger) && x >= 0 && y >= 0 && width > 0 &&
    height > 0 && x + width <= viewport.width && y + height <= viewport.height, '캡처 범위가 화면을 벗어납니다.')
  await page.evaluate(() => document.fonts.ready.then(() => true))
  async function snapshot() {
    assert.deepEqual(page.viewportSize(), viewport, '캡처 중 화면 크기가 달라졌습니다.')
    const observed = await observe(page)
    assert.deepEqual(observed, expected, '관찰한 결과가 예상과 다릅니다.')
    const state = await page.evaluate(() => ({ dpr: devicePixelRatio, scrollX, scrollY, zoom: visualViewport.scale }))
    assert.equal(state.zoom, 1, '화면 확대율을 확인하세요.')
    return { ...state, observed, marks: await measure(page, clip, marks) }
  }
  const evidence = await snapshot()
  const png = await page.screenshot({ clip, type: 'png', scale: 'device', caret: 'initial' })
  assert.deepEqual(await snapshot(), evidence, '캡처 중 화면이 달라졌습니다.')
  const metadata = { commit, result, viewport, clip: { x, y, width, height }, ...evidence, sha256: digest(png) }
  assert.deepEqual(JSON.parse(JSON.stringify(metadata)), metadata, '관찰값은 JSON으로 보존할 수 있어야 합니다.')
  return { png, metadata: { ...metadata, metadataSha256: digest(JSON.stringify(metadata)) } }
}

const css = width => `
  * { box-sizing: border-box; }
  body { margin: 0; padding: 24px; width: ${width + 260}px; background: #fff; color: #1f2328; font: 15px/1.45 "Apple SD Gothic Neo", "Noto Sans KR", sans-serif; word-break: keep-all; overflow-wrap: anywhere; }
  h1 { margin: 0 0 12px; font-size: 23px; line-height: 1.3; }
  .input { display: flex; align-items: center; gap: 40px; padding: 12px 16px; background: #f6f8fa; border-radius: 6px; }
  .input b { margin-right: 10px; }
  .input table { border-collapse: collapse; background: #fff; font-size: 14px; line-height: 1.3; }
  .input td { padding: 3px 12px; border: 1px solid #c4c9d0; }
  .input td:first-child { color: #57606a; background: #eef0f3; }
  h2 { display: flex; align-items: baseline; gap: 10px; margin: 22px 0 10px; font-size: 17px; line-height: 1.4; }
  h2 span { white-space: nowrap; padding: 2px 9px; color: #fff; background: var(--color); border-radius: 4px; font-size: 14px; }
  .none { padding: 2px 18px; font-size: 15px; font-weight: 400; color: #57606a; border: 1px solid #c4c9d0; border-radius: 4px; }
  .shot { position: relative; width: ${width}px; }
  .shot img { display: block; width: 100%; outline: 1px solid #c4c9d0; }
  .frame { position: absolute; border: 2.5px solid var(--color); border-radius: 6px; }
  .line { position: absolute; height: 2px; background: var(--color); }
  .label { position: absolute; left: ${width + 18}px; width: 194px; transform: translateY(-50%); color: var(--color); font-weight: 700; text-wrap: balance; }
  footer { margin-top: 18px; font-size: 13px; color: #57606a; }`

function escape(value) {
  assert(nonempty(value), '표시할 문구가 비어 있습니다.')
  return value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
}

function markHtml({ box, label }, width) {
  assert([box.x, box.y, box.width, box.height].every(Number.isFinite) &&
    box.width > 0 && box.height > 0, '표시 좌표를 확인하세요.')
  const right = box.x + box.width + 4, middle = box.y + box.height / 2
  return `<div class="frame" style="left:${box.x - 4}px;top:${box.y - 4}px;width:${box.width + 8}px;height:${box.height + 8}px"></div>
    <div class="line" style="left:${right}px;top:${middle - 1}px;width:${width + 12 - right}px"></div>
    <div class="label" style="top:${middle}px">${escape(label)}</div>`
}

function panel(name, { png, metadata }, color, marks) {
  const { clip, result, sha256 } = metadata
  assert(Buffer.isBuffer(png) && png.subarray(0, 8).toString('hex') === '89504e470d0a1a0a', 'PNG 버퍼가 필요합니다.')
  assert.equal(digest(png), sha256, '원본 PNG가 바뀌었습니다.')
  const heading = `<section style="--color:${color}"><h2><span>${name}</span>`
  if (!marks.length) return `${heading}<div class="none">없음</div></h2></section>`
  return `${heading}${escape(result)}</h2><div class="shot"><img src="data:image/png;base64,${png.toString('base64')}">
    ${marks.map(mark => markHtml(mark, clip.width)).join('')}</div></section>`
}

async function checkLayout(page, panels) {
  const shots = await page.locator('.shot').evaluateAll(async shots => {
    await document.fonts.ready
    await Promise.all(shots.map(shot => shot.querySelector('img').decode()))
    const rect = el => el.getBoundingClientRect().toJSON()
    return shots.map(shot => ({
      shot: rect(shot),
      frames: [...shot.querySelectorAll('.frame')].map(rect),
      lines: [...shot.querySelectorAll('.line')].map(rect),
      labels: [...shot.querySelectorAll('.label')].map(rect),
    }))
  })
  assert.equal(shots.length, panels.length)
  shots.forEach(({ shot, frames, lines, labels }, i) => {
    const { clip, marks } = panels[i]
    assert(shot.width === clip.width && Math.abs(shot.height - clip.height) < 0.5, '원본과 합성 화면의 크기가 다릅니다.')
    marks.forEach(({ box }, j) => {
      const frame = frames[j], label = labels[j], line = lines[j]
      const x = shot.x + box.x, y = shot.y + box.y
      assert(frame.left < x && frame.top < y && frame.right > x + box.width && frame.bottom > y + box.height &&
        frame.left >= shot.left && frame.top >= shot.top && frame.right <= shot.right && frame.bottom <= shot.bottom,
      '테두리가 대상을 감싸지 못하거나 캡처를 벗어납니다.')
      assert(label.left >= shot.right && label.right <= shot.right + 212 && label.top >= shot.top &&
        label.bottom <= shot.bottom, '라벨이 여백을 벗어납니다.')
      const overlaps = other => line.left < other.right && line.right > other.left &&
        line.top < other.bottom && line.bottom > other.top
      assert(!frames.some((other, k) => j !== k && overlaps(other)), '연결선이 다른 표시를 가립니다.')
      if (j) assert(label.top >= labels[0].bottom || label.bottom <= labels[0].top, '라벨이 겹칩니다.')
    })
  })
}

export async function composeComparison(browser, { kind, title, steps, sheet, mock, before, after, alternative }) {
  assert(['fix', 'new', 'removed', 'change'].includes(kind) && typeof mock === 'boolean', '변경 유형과 모의 데이터 여부를 확인하세요.')
  assert(Array.isArray(steps) && steps.length >= 2, '입력 조건과 조작이 필요합니다.')
  const a = before.metadata, b = after.metadata
  for (const { metadataSha256, ...data } of [a, b]) {
    assert.equal(digest(JSON.stringify(data)), metadataSha256, '캡처 기록이 바뀌었습니다.')
    assert(Number.isInteger(data.clip.width) && data.clip.width > 0, '캡처 너비를 확인하세요.')
  }
  for (const key of ['viewport', 'clip', 'dpr', 'zoom', 'scrollX', 'scrollY']) {
    assert.deepEqual(a[key], b[key], `${key} 조건이 다릅니다.`)
  }
  assert(a.commit !== b.commit, '서로 다른 두 커밋이 필요합니다.')
  assert(kind === 'new' ? !a.marks.length : a.marks.length, 'AS-IS 표시를 확인하세요.')
  const marks = kind === 'removed' ? [{ box: a.marks[0].box, label: alternative }, ...b.marks] : b.marks
  assert(marks.length > 0 && marks.length <= 2, 'TO-BE에는 한두 곳을 표시합니다.')
  const width = a.clip.width
  const html = `<!doctype html><html lang="ko"><meta charset="utf-8"><style>${css(width)}</style>
    <h1>${escape(title)}</h1>
    <div class="input"><div>${steps.map(([key, value]) => `<div><b>${escape(key)}</b>${escape(value)}</div>`).join('')}</div>
      ${sheet ? `<table>${sheet.map((cell, i) => `<tr><td>${i + 1}<td>${escape(cell)}`).join('')}</table>` : ''}</div>
    ${panel('AS-IS', before, kind === 'fix' ? '#cf222e' : BLUE, a.marks)}
    ${panel('TO-BE', after, kind === 'fix' ? '#1a7f37' : BLUE, marks)}
    <footer>AS-IS ${escape(a.commit)} · TO-BE ${escape(b.commit)} · ${mock ? '모의 데이터' : '모의 데이터 미사용'}</footer>`
  const page = await browser.newPage({ viewport: { width: width + 260, height: 600 }, deviceScaleFactor: 2, offline: true })
  try {
    await page.setContent(html)
    await checkLayout(page, [...(a.marks.length ? [a] : []), { ...b, marks }])
    return await page.screenshot({ fullPage: true })
  } finally {
    await page.close()
  }
}
