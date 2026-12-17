import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'

const BLUE = ['#edf5ff', '#095aba', '#4085cc']
const RED = ['#fff1f2', '#d1001f', '#ee6f80']
const GREEN = ['#ecfaf4', '#00714f', '#45a888']
const digest = bytes => createHash('sha256').update(bytes).digest('hex')
const nonempty = value => typeof value === 'string' && value.trim().length > 0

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

export async function captureSide(page, { commit, clip, marks, observe, expected, result }) {
  assert(typeof commit === 'string' && /^[a-f0-9]{7,64}$/.test(commit), '커밋 해시가 필요합니다.')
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
  const metadata = { commit, result, viewport, clip: { x, y, width, height }, ...evidence, sha256: digest(png) }
  assert.deepEqual(JSON.parse(JSON.stringify(metadata)), metadata, '관찰값은 JSON으로 보존할 수 있어야 합니다.')
  return { png, metadata: { ...metadata, metadataSha256: digest(JSON.stringify(metadata)) } }
}

function render({ panels, format, title, steps, sheet, mock, clip, positions }) {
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
  const area = { ...clip, x: 0, y: 0 }
  const cssBox = (node, { x, y, width, height }) => Object.assign(node.style, {
    left: x + 'px', top: y + 'px', width: width + 'px', height: height + 'px',
  })
  function panel(parent, side) {
    const section = el(parent, 'section')
    const [bg, fg, line] = side.colors
    section.style.cssText = `--bg:${bg};--fg:${fg};--line:${line}`
    return section
  }
  function shot(section, side, crop, scale, frames) {
    const box = el(section, 'div', undefined, 'shot')
    box.style.width = crop.width * scale + 'px'
    box.style.height = crop.height * scale + 'px'
    const img = el(box, 'img')
    img.src = side.src
    function put(node, b) {
      cssBox(node, { x: (b.x - crop.x)*scale, y: (b.y - crop.y)*scale,
        width: b.width*scale, height: b.height*scale })
    }
    put(img, area)
    for (const frame of frames) {
      check(frame.width > 8 && frame.height > 8 && inside(frame, crop), '테두리가 캡처를 벗어납니다.')
      put(el(box, 'div', undefined, 'frame'), frame)
    }
    return box
  }
  function zoom() {
    const headings = el(document.body, 'div', undefined, 'row')
    for (const side of panels) el(panel(headings, side), 'h2', side.name + ' · ' + (side.marks.length ? side.result : '없음'))
    panels[1].marks.forEach((_, i) => {
      const marks = panels.map(side => side.marks[i]).filter(Boolean)
      const boxes = marks.flatMap(m => [pad(m.box, 4), m.scope])
      check(boxes.every(b => inside(b, area)), '대상이나 이름표가 캡처를 벗어납니다.')
      const x = Math.max(0, Math.floor(Math.min(...boxes.map(b => b.x))) - 8)
      const y = Math.max(0, Math.floor(Math.min(...boxes.map(b => b.y))) - 8)
      const width = Math.min(clip.width, Math.ceil(Math.max(...boxes.map(right))) + 8) - x
      const height = Math.min(clip.height, Math.ceil(Math.max(...boxes.map(bottom))) + 8) - y
      const row = el(document.body, 'div', undefined, 'row')
      for (const side of panels) {
        const section = panel(row, side), mark = side.marks[i]
        const scale = Math.min(2.5, section.clientWidth / width)
        shot(section, side, { x, y, width, height }, scale, mark ? [pad(mark.box, 4)] : [])
        if (mark) el(section, 'div', mark.label, 'caption')
      }
    })
  }
  function context(side, index) {
    const section = panel(document.body, side)
    el(section, 'h2', side.name + ' · ' + (side.marks.length ? side.result : '없음'))
    const frames = side.marks.map(m => pad(m.box, 4))
    const canvas = el(section, 'div', undefined, 'canvas')
    const picture = shot(canvas, side, area, 1, frames)
    const busy = [...frames, ...side.occupied]
    let left = 0, top = 0, end = area.width, floor = area.height
    frames.forEach((frame, i) => {
      check(!frames.slice(0, i).some(b => intersects(b, frame)), '테두리가 겹칩니다.')
      const label = el(canvas, 'div', side.marks[i].label, 'label')
      const { width, height } = label.getBoundingClientRect()
      const cx = frame.x + frame.width/2, cy = frame.y + frame.height/2
      const requested = positions?.[index]?.[i]
      // 화살촉을 포함한 전 구간을 검사합니다. 바깥 여백은 필요할 때만 늘립니다.
      const choices = ['right', 'left', 'bottom', 'top', 'outside-right', 'outside-left', 'outside-bottom', 'outside-top']
      const placed = choices.some(choice => {
        if (requested && choice !== requested) return false
        const outside = choice.startsWith('outside-')
        const dir = choice.split('-').at(-1)
        const horizontal = dir === 'left' || dir === 'right'
        const positive = dir === 'right' || dir === 'bottom'
        const start = horizontal ? (positive ? right(frame) : frame.x) : (positive ? bottom(frame) : frame.y)
        const edge = positive ? (horizontal ? area.width : area.height) : 0
        const distance = outside ? Math.abs(edge - start) + 28 : 28
        const tip = start + (positive ? distance : -distance)
        const rect = { width, height, x: horizontal ? tip - (positive ? 0 : width) : cx - width/2,
          y: horizontal ? cy - height/2 : tip - (positive ? 0 : height) }
        const arrow = horizontal
          ? { x: Math.min(start, tip), y: cy - 6, width: distance, height: 12 }
          : { x: cx - 6, y: Math.min(start, tip), width: 12, height: distance }
        if ((!outside && !inside(rect, area)) || busy.some(b => intersects(b, rect) || intersects(b, arrow))) return false
        cssBox(label, rect)
        const line = el(canvas, 'div', undefined, 'arrow')
        cssBox(line, { x: horizontal ? start : cx, y: horizontal ? cy : start, width: distance, height: 2 })
        line.style.transform = `rotate(${{ right: 0, left: 180, top: -90, bottom: 90 }[dir]}deg)`
        busy.push(rect, arrow)
        left = Math.min(left, rect.x)
        top = Math.min(top, rect.y)
        end = Math.max(end, right(rect))
        floor = Math.max(floor, bottom(rect))
        return true
      })
      check(placed, '라벨 또는 화살표가 화면 요소를 가리거나 범위를 벗어납니다.')
    })
    Object.assign(picture.style, { position: 'absolute', left: '0', top: '0' })
    canvas.style.marginLeft = -left + 'px'
    canvas.style.marginTop = 12 - top + 'px'
    canvas.style.height = floor + 'px'
    return end - left
  }
  const body = document.body
  el(body, 'h1', title)
  const input = el(body, 'div', undefined, 'input')
  const list = el(input, 'div')
  for (const [key, value] of steps) el(list, 'div', key + '　' + value)
  if (sheet) {
    const table = el(input, 'table')
    sheet.forEach((value, i) => {
      const row = el(table, 'tr')
      el(row, 'td', i + 1)
      el(row, 'td', value)
    })
  }
  if (format === 'zoom') zoom()
  else body.style.width = Math.max(680, ...panels.map(context)) + 48 + 'px'
  el(body, 'footer', panels.map(s => s.name + ' ' + s.commit).join(' · ') + (mock ? ' · 모의 데이터' : ' · 모의 데이터 미사용'))
  return body.offsetWidth
}

const css = `
  * { box-sizing:border-box }
  body { margin:0; padding:24px; color:#1f2328; font:18px/1.45 "Apple SD Gothic Neo","Noto Sans KR",sans-serif; word-break:keep-all; overflow-wrap:anywhere }
  h1 { margin:0 0 12px; font-size:26px }
  h2,.caption,.label { margin:0; padding:8px 12px; font-size:18px; color:var(--fg); background:var(--bg); font-weight:bold }
  .input { display:flex; align-items:center; gap:32px; padding:12px; background:#f6f8fa }
  table { border-collapse:collapse; background:white }
  td { padding:2px 10px; border:1px solid #c4c9d0 }
  .row { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:20px }
  section { margin-top:16px }
  .canvas,.shot { position:relative }
  .shot { overflow:hidden; margin:auto; outline:1px solid #d0d7de }
  img,.frame,.label,.arrow { position:absolute }
  .frame { border:2px solid var(--line); border-radius:5px }
  .label { width:196px; border-radius:6px; text-wrap:balance }
  .arrow { transform-origin:0 0; background:var(--line) }
  .arrow::before { content:""; position:absolute; top:-4px; border:5px solid transparent; border-left:none; border-right:9px solid var(--line) }
  footer { margin-top:18px; font-size:15px; color:#57606a }`

export async function composeComparison(browser, { kind, title, steps, sheet, mock, before, after, alternative, format = 'zoom', positions }) {
  assert(['fix', 'new', 'removed', 'change'].includes(kind) && typeof mock === 'boolean', '변경 유형과 모의 데이터 여부를 확인하세요.')
  assert(['zoom', 'context'].includes(format), '비교 형식을 확인하세요.')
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
  assert(kind === 'new' ? !a.marks.length : a.marks.length, 'AS-IS 표시를 확인하세요.')
  if (kind === 'removed') {
    const box = a.marks[0].box
    assert(!b.occupied.some(rect => rect.x < box.x + box.width && rect.x + rect.width > box.x &&
      rect.y < box.y + box.height && rect.y + rect.height > box.y), '삭제한 자리에 다른 값이나 조작 요소가 있습니다.')
  }
  const marks = kind === 'removed' ? [{ ...a.marks[0], label: alternative }, ...b.marks] : b.marks
  assert(marks.length && marks.every(m => nonempty(m.label)), 'TO-BE 표시와 설명을 확인하세요.')
  if (format === 'zoom' && kind !== 'new') assert.equal(a.marks.length, marks.length, '확대할 전후 대상을 순서대로 짝지어 주세요.')
  const panels = [before, after].map(({ metadata, png }, i) => ({
    ...metadata, name: i ? 'TO-BE' : 'AS-IS', marks: i ? marks : a.marks,
    colors: kind === 'fix' ? (i ? GREEN : RED) : BLUE, src: 'data:image/png;base64,' + png.toString('base64'),
  }))
  const page = await browser.newPage({ viewport: { width: 1060, height: 600 }, deviceScaleFactor: 2, offline: true })
  try {
    await page.setContent(`<!doctype html><html lang="ko"><meta charset="utf-8"><style>${css}</style><body></body></html>`)
    const width = await page.evaluate(render, { panels, format, title, steps, sheet, mock, clip: a.clip, positions })
    const height = await page.evaluate(async () => {
      await document.fonts.ready
      await Promise.all([...document.images].map(img => img.decode()))
      return document.body.offsetHeight
    })
    return await page.screenshot({ fullPage: true, clip: { x: 0, y: 0, width, height } })
  } finally {
    await page.close()
  }
}
