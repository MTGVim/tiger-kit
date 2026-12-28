import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'

const BLUE = ['#edf5ff', '#095aba']
const RED = ['#fff1f2', '#d1001f']
const GREEN = ['#ecfaf4', '#00714f']
const digest = bytes => createHash('sha256').update(bytes).digest('hex')
export const nonempty = value => typeof value === 'string' && value.trim().length > 0
// 세로형은 바뀐 일부를 확대하고, 가로형은 화면 전체를 좌우로 보여 줍니다. pr-motion.mjs도 같은 크기와 색을 씁니다.
export const SIZE = { tall: { width: 720, height: 1280 }, wide: { width: 1280, height: 720 } }
export const NAMES = ['변경 전', '변경 후']
export const colorsFor = (kind, index) => kind === 'fix' ? (index ? GREEN : RED) : BLUE

async function measure(page, clip, marks) {
  async function bounds(selector) {
    assert(nonempty(selector), '대상 선택자가 필요합니다.')
    const targets = await page.locator(selector).all()
    const boxes = await Promise.all(targets.map(target => target.boundingBox()))
    assert(boxes.length && boxes.every(b => b && b.width > 0 && b.height > 0), '표시할 대상이 보이지 않습니다.')
    const x = Math.min(...boxes.map(b => b.x)), y = Math.min(...boxes.map(b => b.y))
    const width = Math.max(...boxes.map(b => b.x + b.width)) - x
    const height = Math.max(...boxes.map(b => b.y + b.height)) - y
    return { x: x - clip.x, y: y - clip.y, width, height }
  }
  return Promise.all(marks.map(async ([selector, label, scope]) => {
    assert(nonempty(label), '표시할 설명이 필요합니다.')
    const box = await bounds(selector)
    return { selector, label, box, scope: scope ? await bounds(scope) : box }
  }))
}

// 실제 글자와 조작 영역의 위치만 보존합니다.
function occupiedRects(clip) {
  const rects = []
  const controls = new Set([
    'button', 'checkbox', 'combobox', 'gridcell', 'link', 'listbox', 'menuitem', 'menuitemcheckbox',
    'menuitemradio', 'option', 'radio', 'scrollbar', 'searchbox', 'slider', 'spinbutton', 'switch',
    'tab', 'textbox', 'treeitem', 'img',
  ])
  const transparent = new WeakMap()
  function composedParent(node) {
    return node.assignedSlot ?? node.parentElement ?? node.parentNode?.host
  }
  function isTransparent(element) {
    if (!element) return false
    if (!transparent.has(element)) {
      const { display, opacity } = getComputedStyle(element)
      transparent.set(element, (display !== 'contents' && opacity === '0') || isTransparent(composedParent(element)))
    }
    return transparent.get(element)
  }
  function isVisible(element) {
    return element && getComputedStyle(element).visibility === 'visible' && !isTransparent(element)
  }
  function add({ x, y, width, height }) {
    x -= clip.x
    y -= clip.y
    if (width > 0 && height > 0 && x < clip.width && y < clip.height && x + width > 0 && y + height > 0)
      rects.push({ x, y, width, height })
  }
  function scan(root) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT)
    const range = document.createRange()
    while (walker.nextNode()) {
      const node = walker.currentNode
      if (node.nodeType === Node.TEXT_NODE) {
        if (!node.textContent.trim() || !isVisible(composedParent(node))) continue
        range.selectNodeContents(node)
        for (const rect of range.getClientRects()) add(rect)
      } else {
        // 일반 구역의 포커스 이동용 tabindex="-1"은 구역 안의 빈 공간까지 차지하지 않습니다.
        const roles = node.getAttribute('role')?.toLowerCase().split(/\s+/)
        const isControl = node.matches('button, input, textarea, select, a[href], label, summary, [contenteditable]:not([contenteditable=false]), [onclick], img, video, canvas, iframe, svg') ||
          (node.hasAttribute('tabindex') && node.tabIndex >= 0) || roles?.some(role => controls.has(role))
        if (isControl && isVisible(node)) add(node.getBoundingClientRect())
        if (node.shadowRoot) scan(node.shadowRoot)
      }
    }
  }
  scan(document.body)
  return rects
}

export async function captureSide(page, { commit, path, clip, marks, observe, expected, result }) {
  assert(typeof commit === 'string' && /^[a-f0-9]{7,64}$/.test(commit), '커밋 해시가 필요합니다.')
  assert(Array.isArray(path) && path.length && path.every(nonempty), '화면의 현재 위치를 배열로 지정하세요.')
  assert(Array.isArray(marks), '표시 대상을 배열로 지정하세요.')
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
    assert.equal(state.dpr, 2, '원본을 deviceScaleFactor: 2로 캡처하세요.')
    const occupied = await page.evaluate(occupiedRects, clip)
    return { ...state, observed, occupied, marks: await measure(page, clip, marks) }
  }
  const evidence = await snapshot()
  const png = await page.screenshot({ clip, type: 'png', scale: 'device', caret: 'initial' })
  assert.deepEqual(await snapshot(), evidence, '캡처 중 화면이 달라졌습니다.')
  const metadata = { commit, path, result, viewport, clip: { x, y, width, height }, ...evidence, sha256: digest(png) }
  assert.deepEqual(JSON.parse(JSON.stringify(metadata)), metadata, '관찰값은 JSON으로 보존할 수 있어야 합니다.')
  return { png, metadata: { ...metadata, metadataSha256: digest(JSON.stringify(metadata)) } }
}

function render({ panels, format, title, steps, sheet, mock, clip }) {
  function el(parent, tag, text, cls) {
    const node = document.createElement(tag)
    if (cls) node.className = cls
    if (text !== undefined) node.textContent = text
    parent.append(node)
    return node
  }
  function check(ok, message) {
    if (!ok) throw new Error(message)
  }
  const right = b => b.x + b.width, bottom = b => b.y + b.height
  const inside = (b, area) => b.x >= area.x && b.y >= area.y && right(b) <= right(area) && bottom(b) <= bottom(area)
  const intersects = (b, c) => b.x < right(c) && right(b) > c.x && b.y < bottom(c) && bottom(b) > c.y
  const pad = (b, n) => ({ x: b.x - n, y: b.y - n, width: b.width + 2*n, height: b.height + 2*n })
  const area = { x: 0, y: 0, width: clip.width, height: clip.height }
  const cssBox = (node, { x, y, width, height }) => Object.assign(node.style, {
    left: x + 'px', top: y + 'px', width: width + 'px', height: height + 'px',
  })
  const body = document.body
  body.className = format
  el(body, 'h1', title)
  const main = el(body, 'main')
  const views = panels.map(side => {
    const section = el(main, 'section')
    section.style.cssText = `--bg:${side.colors[0]};--fg:${side.colors[1]}`
    const head = el(section, 'div', undefined, 'head')
    el(head, 'span', side.name, 'chip')
    el(head, 'strong', side.marks.length ? side.result : '없음')
    const path = el(section, 'div', undefined, 'path')
    side.path.forEach((name, i) => {
      if (i) path.append(' › ')
      el(path, i === side.path.length - 1 ? 'b' : 'span', name)
    })
    const view = el(section, 'div', undefined, 'view')
    side.marks.forEach((mark, i) => el(section, 'div', (side.marks.length > 1 ? i + 1 + '. ' : '') + mark.label, 'caption'))
    return view
  })
  const footer = el(body, 'footer')
  function note(key, value) {
    const row = el(footer, 'div')
    el(row, 'b', key)
    row.append(' ' + value)
  }
  for (const [key, value] of steps) note(key, value)
  if (sheet) {
    const row = el(el(footer, 'table'), 'tr')
    for (const value of sheet) el(row, 'td', value)
  }
  note('커밋', panels.map(side => side.commit.slice(0, 10)).join(' → ') + (mock ? ' · 모의 데이터' : ' · 모의 데이터 미사용'))
  check(document.documentElement.scrollWidth <= innerWidth && document.documentElement.scrollHeight <= innerHeight
    && views.every(view => view.clientHeight >= 260), '글이 길어 화면을 보여 줄 자리가 부족합니다. 문장을 줄이거나 비교를 나누세요.')

  // 전후 대상을 한 범위로 담을 수 있으면 같은 범위를, 멀리 떨어졌으면 같은 배율로 각자의 위치를 보여 줍니다.
  const width = Math.min(...views.map(view => view.clientWidth)), height = Math.min(...views.map(view => view.clientHeight))
  function fit(boxes) {
    check(boxes.every(b => inside(b, area)), '대상이나 이름표가 캡처를 벗어납니다.')
    const x = Math.min(...boxes.map(b => b.x)), y = Math.min(...boxes.map(b => b.y))
    const box = { x, y, width: Math.max(...boxes.map(right)) - x, height: Math.max(...boxes.map(bottom)) - y }
    return { box, scale: Math.min(2, width / (box.width + 16), height / (box.height + 16)) }
  }
  let targets = [area, area], scale = Math.min(width / clip.width, height / clip.height)
  if (format === 'tall') {
    const boxes = panels.map(side => side.marks.flatMap(m => [pad(m.box, 4), m.scope]))
    const own = boxes.map((list, i) => fit(list.length ? list : boxes[1 - i])), common = fit(boxes.flat())
    const shared = common.scale >= 1.2
    scale = shared ? common.scale : Math.min(...own.map(o => o.scale))
    check(scale >= 1.2, '세로형으로 읽기에는 범위가 넓습니다. wide로 바꾸거나 비교를 나누세요.')
    targets = own.map(o => shared ? common.box : o.box)
  }
  views.forEach((view, index) => {
    const side = panels[index], target = targets[index]
    const w = Math.min(clip.width, view.clientWidth / scale), h = Math.min(clip.height, view.clientHeight / scale)
    const crop = { width: w, height: h,
      x: Math.max(0, Math.min(clip.width - w, target.x + target.width/2 - w/2)),
      y: Math.max(0, Math.min(clip.height - h, target.y + target.height/2 - h/2)) }
    const toView = b => ({ x: (b.x - crop.x)*scale, y: (b.y - crop.y)*scale, width: b.width*scale, height: b.height*scale })
    const shot = el(view, 'div', undefined, 'shot')
    Object.assign(shot.style, { width: w*scale + 'px', height: h*scale + 'px' })
    const img = el(shot, 'img')
    img.src = side.src
    cssBox(img, toView(area))
    const frames = side.marks.map(m => pad(m.box, 4))
    const occupied = side.occupied.map(toView)
    const busy = [...frames.map(f => pad(toView(f), 4)), ...occupied], canvas = { x: 0, y: 0, width: w*scale, height: h*scale }
    frames.forEach((frame, i) => {
      check(frame.width > 8 && frame.height > 8 && inside(frame, crop), '테두리가 캡처를 벗어납니다.')
      check(!frames.slice(0, i).some(b => intersects(b, frame)), '테두리가 겹칩니다.')
      const stroke = 4, b = pad(toView(frame), stroke), n = 30 // 테두리 선은 대상 바깥에 그립니다.
      const edges = [b.y, bottom(b) - stroke].map(y => ({ x: b.x, y, width: b.width, height: stroke }))
        .concat([b.x, right(b) - stroke].map(x => ({ x, y: b.y, width: stroke, height: b.height })))
        .map(edge => {
          const x = Math.max(0, edge.x), y = Math.max(0, edge.y)
          return { x, y, width: Math.min(canvas.width, right(edge)) - x, height: Math.min(canvas.height, bottom(edge)) - y }
        })
        .filter(edge => edge.width > 0 && edge.height > 0)
      const mark = toView(side.marks[i].box)
      check(!occupied.some(rect => !inside(rect, mark) && edges.some(edge => intersects(edge, rect))),
        '테두리가 주변 글자나 조작 요소를 가립니다. 표시 대상을 넓히세요.')
      const outline = el(shot, 'div', undefined, 'frame')
      outline.style.borderWidth = stroke + 'px'
      cssBox(outline, b)
      if (frames.length < 2) return
      // 번호는 다른 값이나 조작 요소를 가리지 않는 테두리 바깥에만 둡니다.
      const place = [b.x - n - 4, right(b) + 4].flatMap(x => [b.y, bottom(b) - n].map(y => [x, y]))
        .concat([b.y - n - 4, bottom(b) + 4].flatMap(y => [b.x, right(b) - n].map(x => [x, y])))
        .map(([x, y]) => ({ x, y, width: n, height: n }))
        .find(spot => inside(spot, canvas) && !busy.some(other => intersects(other, spot)))
      check(place, '번호를 놓을 빈 곳이 없습니다. 비교를 나누세요.')
      cssBox(el(shot, 'div', i + 1, 'number'), place)
      busy.push(place)
    })
  })
}

const css = `
  * { box-sizing:border-box }
  body { margin:0; height:100vh; padding:22px 24px; display:flex; flex-direction:column; gap:14px; color:#111827; background:#fff; font:23px/1.4 "Apple SD Gothic Neo","Noto Sans KR",sans-serif; word-break:keep-all; overflow-wrap:anywhere }
  h1 { margin:0; font-size:36px; line-height:1.25 }
  main { flex:1; min-height:0; display:flex; gap:20px }
  .tall main { flex-direction:column }
  section { flex:1; min-width:0; min-height:0; display:flex; flex-direction:column; gap:8px }
  .head { display:flex; align-items:center; justify-content:space-between; gap:18px; color:var(--fg); font-size:27px; line-height:1.25 }
  .head strong { text-align:right }
  .chip { flex:none; padding:4px 14px; border:2px solid var(--fg); border-radius:9px; background:var(--bg); font-weight:800 }
  .path { color:#57606a }
  .path b { color:#111827 }
  .view { flex:1; min-height:0; display:grid; place-items:center; border:2px solid var(--fg); border-radius:10px; overflow:hidden; background:#eef0f3 }
  .shot { position:relative; overflow:hidden }
  .caption { padding:5px 12px; border-radius:6px; color:var(--fg); background:var(--bg); font-weight:bold }
  img,.frame,.number { position:absolute }
  .frame { border-style:solid; border-color:var(--fg) }
  .number { display:grid; place-content:center; border-radius:50%; background:var(--fg); color:#fff; font-size:19px; font-weight:bold }
  footer { color:#334155; font-size:22px }
  table { border-collapse:collapse }
  td { padding:2px 10px; border:1px solid #c4c9d0 }
  .wide { font-size:20px; gap:12px }
  .wide h1 { font-size:32px }
  .wide footer { font-size:19px }
  .wide .view { place-items:start center }`

export async function composeComparison(browser, { kind, title, steps, sheet, mock, before, after, alternative, format = 'tall' }) {
  assert(['fix', 'new', 'removed', 'change'].includes(kind) && typeof mock === 'boolean', '변경 유형과 모의 데이터 여부를 확인하세요.')
  assert(Object.hasOwn(SIZE, format), '비교 형식은 tall 또는 wide입니다.')
  assert(nonempty(title) && Array.isArray(steps) && steps.length >= 2 && steps.every(([k, v]) => nonempty(k) && nonempty(v))
    && (!sheet || sheet.every(nonempty)), '제목, 입력 조건과 조작이 필요합니다.')
  const a = before.metadata, b = after.metadata
  for (const { png, metadata: { metadataSha256, ...data } } of [before, after]) {
    assert.equal(digest(JSON.stringify(data)), metadataSha256, '캡처 기록이 바뀌었습니다.')
    assert(Buffer.isBuffer(png) && png.length >= 24 && png.subarray(0, 8).toString('hex') === '89504e470d0a1a0a', 'PNG 버퍼가 필요합니다.')
    assert.equal(digest(png), data.sha256, '원본 PNG가 바뀌었습니다.')
    assert(Number.isInteger(data.clip.width) && data.clip.width > 0, '캡처 너비를 확인하세요.')
    assert(data.dpr === 2 && png.readUInt32BE(16) === data.clip.width*2 && png.readUInt32BE(20) === data.clip.height*2,
      '원본 PNG가 캡처 범위의 2배 크기인지 확인하세요.')
  }
  for (const key of ['viewport', 'clip', 'dpr', 'zoom', 'scrollX', 'scrollY']) {
    assert.deepEqual(a[key], b[key], `${key} 조건이 다릅니다.`)
  }
  assert(a.commit !== b.commit, '서로 다른 두 커밋이 필요합니다.')
  assert(kind === 'new' ? !a.marks.length : a.marks.length, '변경 전 표시를 확인하세요.')
  if (kind === 'removed') {
    const box = a.marks[0].box
    assert(!b.occupied.some(rect => rect.x < box.x + box.width && rect.x + rect.width > box.x &&
      rect.y < box.y + box.height && rect.y + rect.height > box.y), '삭제한 자리에 다른 값이나 조작 요소가 있습니다.')
  }
  const marks = kind === 'removed' ? [{ ...a.marks[0], label: alternative }, ...b.marks] : b.marks
  assert(marks.length && marks.every(m => nonempty(m.label)), '변경 후 표시와 설명을 확인하세요.')
  if (format === 'tall' && kind !== 'new') assert.equal(a.marks.length, marks.length, '확대할 전후 대상을 순서대로 짝지어 주세요.')
  const panels = [before, after].map(({ metadata, png }, i) => ({
    ...metadata, name: NAMES[i], marks: i ? marks : a.marks,
    colors: colorsFor(kind, i), src: 'data:image/png;base64,' + png.toString('base64'),
  }))
  const page = await browser.newPage({ viewport: SIZE[format], deviceScaleFactor: 2, offline: true })
  try {
    await page.setContent(`<!doctype html><html lang="ko"><meta charset="utf-8"><style>${css}</style><body></body></html>`)
    await page.evaluate(render, { panels, format, title, steps, sheet, mock, clip: a.clip })
    await page.evaluate(() => Promise.all([document.fonts.ready, ...[...document.images].map(img => img.decode())]).then(() => true))
    return await page.screenshot()
  } finally {
    await page.close()
  }
}
