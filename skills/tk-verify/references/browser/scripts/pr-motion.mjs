// 같은 조작을 변경 전후 앱에서 녹화해 PR용 움직이는 비교 파일로 묶습니다. 사용법은 ../references/pr-motion.md에 있습니다.
import assert from 'node:assert/strict'
import { execFile } from 'node:child_process'
import { createHash } from 'node:crypto'
import { access, mkdir, mkdtemp, readFile, readdir, rename, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { promisify } from 'node:util'
import { NAMES, SIZE, colorsFor, nonempty } from './pr-comparison.mjs'

const run = async (command, args) => (await promisify(execFile)(command, args, { maxBuffer: 1 << 24 })).stdout
const wait = ms => new Promise(done => setTimeout(done, ms))
const FPS = 30, CARD_SECONDS = 4, MAX_SECONDS = 60, MAX_BYTES = 10_000_000
const stageHtml = await readFile(new URL('./pr-motion-stage.html', import.meta.url), 'utf8')
const overlay = await readFile(new URL('./capture-overlay.js', import.meta.url), 'utf8')

export async function recordSide(context, { side, commit, kind, format = 'tall', url, app = { width: 1280, height: 720 }, steps, observe, expected, dir }) {
  const index = ['before', 'after'].indexOf(side)
  assert(index >= 0 && Object.hasOwn(SIZE, format), '전후 구분과 비교 형식을 확인하세요.')
  assert(['fix', 'new', 'removed', 'change'].includes(kind), '변경 유형을 확인하세요.')
  assert(typeof commit === 'string' && /^[a-f0-9]{7,64}$/.test(commit), '커밋 해시가 필요합니다.')
  assert(typeof observe === 'function' && expected !== undefined, '마지막 화면을 확인할 조건이 필요합니다.')
  assert(Array.isArray(steps) && steps.length && nonempty(steps[0].caption) && steps.every(step =>
    Array.isArray(step.path) && step.path.length && step.path.every(nonempty)), '단계마다 현재 위치가, 첫 단계에는 자막이 필요합니다.')
  assert(steps.every(({ mark }) => !mark || (mark.target && nonempty(mark.label))), 'mark에는 표시할 대상과 이름표가 필요합니다.')
  await mkdir(dir) // 이전 녹화를 덮어쓰지 않습니다.
  let page
  try {
    page = await context.newPage()
    await page.setViewportSize(SIZE[format])
    const stageUrl = new URL('/__tigerkit-pr-stage', url).href
    await page.route(stageUrl, route => route.fulfill({ contentType: 'text/html; charset=utf-8', body: stageHtml }))
    await page.addInitScript(`if (window !== top && parent === top) addEventListener('DOMContentLoaded', () => {${overlay}\n})`)
    await page.goto(stageUrl)
    const stage = (method, ...args) => page.evaluate(([m, a]) => window.__tigerkitStage[m](...a), [method, args])
    await stage('open', { format, names: NAMES, index, colors: colorsFor(kind, index), ...app, url })
    const frame = await (await page.$('iframe')).contentFrame()
    await frame.evaluate(() => document.fonts.ready.then(() => true))

    async function rect(target, scroll = 'center') {
      if (!target) return null
      if (typeof target === 'object' && !Array.isArray(target)) return target
      const boxes = []
      for (const selector of [target].flat()) {
        const node = frame.locator(selector).first()
        await node.waitFor({ state: 'visible' })
        boxes.push(await node.evaluate((el, scroll) => {
          const seen = b => b.top >= 0 && b.left >= 0 && b.bottom <= innerHeight && b.right <= innerWidth
          if (scroll && !seen(el.getBoundingClientRect())) el.scrollIntoView({ block: scroll, inline: 'nearest', behavior: 'instant' })
          const b = el.getBoundingClientRect()
          return { x: b.x, y: b.y, right: b.right, bottom: b.bottom }
        }, scroll))
      }
      const x = Math.min(...boxes.map(b => b.x)), y = Math.min(...boxes.map(b => b.y))
      return { x, y, width: Math.max(...boxes.map(b => b.right)) - x, height: Math.max(...boxes.map(b => b.bottom)) - y }
    }
    // 카메라가 담을 범위에는 표시할 대상도 넣습니다.
    async function frameOf(step) {
      const targets = [step.focus ?? step.click, step.mark?.target].filter(Boolean), boxes = []
      if (!targets.length) return null
      for (const [i, target] of targets.entries()) await rect(target, i ? 'nearest' : 'center') // 앞 대상이 화면 밖으로 밀려나지 않게 합니다.
      for (const target of targets) boxes.push(await rect(target, false)) // 스크롤이 모두 끝난 뒤에 위치를 잽니다.
      const fits = (start, size, limit) => size > limit || (start >= -1 && start + size <= limit + 1) // 화면보다 큰 대상은 일부만 보여도 됩니다.
      assert(targets.length < 2 || boxes.every(b => fits(b.x, b.width, app.width) && fits(b.y, b.height, app.height)), 'focus와 mark를 한 화면에 담을 수 없습니다. 단계를 나누세요.')
      const x = Math.min(...boxes.map(b => b.x)), y = Math.min(...boxes.map(b => b.y))
      return { x, y, width: Math.max(...boxes.map(b => b.x + b.width)) - x, height: Math.max(...boxes.map(b => b.y + b.height)) - y }
    }
    const moved = i => i > 0 && i < steps.length && steps[i].path.join() !== steps[i - 1].path.join()
    async function describe(step) {
      assert(await stage('path', step.path), '현재 위치가 한 줄을 넘습니다. 이름을 줄이세요.')
      if (step.caption) assert(await stage('caption', step.caption), '자막이 자막 자리를 넘습니다. 문장을 줄이세요.')
    }

    const helper = async (method, ...args) => {
      await frame.waitForFunction(() => window.__tigerkitCapture) // 새 화면에서는 요소가 도우미보다 먼저 보일 수 있습니다.
      if (method) await frame.evaluate(([m, a]) => window.__tigerkitCapture[m](...a), [method, args])
    }

    await stage('look')
    await describe(steps[0])
    await wait(600)
    const session = await context.newCDPSession(page), received = []
    session.on('Page.screencastFrame', event => {
      received.push([event.metadata.timestamp, event.data])
      session.send('Page.screencastFrameAck', { sessionId: event.sessionId }).catch(() => {})
    })
    await session.send('Page.startScreencast', { format: 'png' })
    await wait(700)
    for (const [i, step] of steps.entries()) {
      const focus = await frameOf(step)
      if (i) await describe(step)
      if (moved(i)) { // 저절로 바뀐 화면도 전체를 먼저 보여 줍니다.
        await stage('look', null, true)
        await wait(450)
      }
      await stage('look', focus)
      await helper()
      if (step.mark) {
        await wait(620)
        assert(await stage('mark', await rect(step.mark.target, false), step.mark.label), '이름표를 놓을 자리가 없습니다. 이름을 줄이거나 focus를 넓히세요.')
        await wait(1500)
        if (step.type || step.press || step.click) await stage('mark')
      }
      if (step.type) {
        await wait(620)
        for (const char of step.type) {
          // 한글처럼 keydown이 없는 글자는 표시할 글자를 직접 알려 줍니다. 비밀 입력칸이면 도우미가 가립니다.
          if (/^[ -~]$/.test(char)) await page.keyboard.type(char)
          else {
            await page.keyboard.insertText(char)
            await helper('text', char)
          }
          await wait(150)
        }
        await wait(250)
      }
      if (step.press) {
        await wait(620)
        await page.keyboard.press(step.press)
        if (!step.click && moved(i + 1)) await stage('look', null, true)
        await wait(250)
      }
      if (step.click) {
        const box = await rect(step.click), at = step.at ?? { x: box.width/2, y: box.height/2 }, x = box.x + at.x, y = box.y + at.y
        await helper('point', x, y)
        await wait(step.type ? 520 : 640)
        if (i && step.caption && !step.type && !step.mark) await wait(450) // 새 자막을 읽을 시간
        const count = await stage('clicks')
        // 누르는 모습은 이전 화면에서 보이고, 화면이 바뀌면 카메라는 곧바로 전체로 돌아갑니다.
        await page.mouse.click(...await stage('toPage', x, y), { delay: 180 })
        if (moved(i + 1)) await stage('look', null, true)
        assert(await stage('clicks') === count + 1, `앱이 클릭을 받지 못했습니다: ${JSON.stringify(step.click)}. 누를 곳을 focus에 포함하고, 앱이 다른 출처로 이동하지 않았는지 확인하세요.`)
        await wait(180) // 늦게 바뀌는 화면에서 이전 위치를 재지 않도록 기다립니다.
      }
      await wait(step.hold ?? (i === steps.length - 1 ? 1200 : 0))
    }
    const end = Date.now() / 1000
    await session.send('Page.stopScreencast')
    const clicks = await stage('clicks')
    // 종료를 기다리는 동안에도 프레임이 들어오고, 부하가 있으면 이웃한 프레임이 뒤바뀌어 옵니다. 촬영 시각으로 정렬합니다.
    const frames = received.filter(([at]) => at < end).sort(([a], [b]) => a - b)
    const observed = await observe(frame)
    assert.deepEqual(observed, expected, '녹화한 마지막 화면이 예상과 다릅니다.')
    assert(frames.length, '녹화한 화면이 없습니다.')
    // PNG의 기본 시간 단위는 1/25초라서, 1/1000초로 바꾸지 않으면 30fps 화면이 빠집니다.
    let list = 'ffconcat version 1.0\n'
    for (const [i, [at, data]] of frames.entries()) {
      await writeFile(path.join(dir, `${i}.png`), Buffer.from(data, 'base64'))
      list += `file ${i}.png\noption framerate 1000\nduration ${Math.max(.0005, (frames[i + 1]?.[0] ?? end) - at).toFixed(4)}\n`
    }
    await writeFile(path.join(dir, 'frames.txt'), `${list}file ${frames.length - 1}.png\noption framerate 1000\n`)
    const record = { side, commit, kind, format, app, page: new URL(url).pathname, clicks, observed, seconds: end - frames[0][0], frames: frames.length }
    await writeFile(path.join(dir, 'record.json'), JSON.stringify(record, null, 2))
    return { ...record, dir }
  } catch (error) {
    await rm(dir, { recursive: true, force: true }) // 이번에 만든 폴더만 지워 같은 이름으로 다시 녹화할 수 있게 합니다.
    throw error
  } finally {
    await page?.close()
  }
}

export async function composeMotion({ before, after, card, output }) {
  assert(before.side === 'before' && after.side === 'after' && before.commit !== after.commit, '서로 다른 커밋의 전후 녹화가 필요합니다.')
  for (const key of ['kind', 'format', 'app']) assert.deepEqual(before[key], after[key], `${key} 조건이 다릅니다.`)
  const { width, height } = SIZE[before.format], type = path.extname(output)
  assert(['.webp', '.mp4'].includes(type), '출력은 .webp 또는 .mp4입니다.')
  await access(output).then(() => { throw new Error(`이미 있는 파일입니다: ${output}`) }, () => {})
  const png = await readFile(card)
  assert(png.readUInt32BE(16) * height === png.readUInt32BE(20) * width, '정지 비교 이미지의 형식이 녹화와 다릅니다.')
  const seconds = before.seconds + after.seconds + CARD_SECONDS
  assert(seconds <= MAX_SECONDS, `전체 ${seconds.toFixed(1)}초입니다. ${MAX_SECONDS}초 안에 들도록 단계를 줄이세요.`)
  const work = await mkdtemp(path.join(path.dirname(path.resolve(output)), '.pr-motion-')), draft = path.join(work, 'out' + type)
  try {
    const size = `fps=${FPS},scale=${width}:${height}:flags=lanczos,setsar=1,format=rgb24`
    const input = ['-v', 'error', ...[before, after].flatMap(side => ['-f', 'concat', '-safe', '0', '-i', path.join(side.dir, 'frames.txt')]),
      '-loop', '1', '-framerate', String(FPS), '-t', String(CARD_SECONDS), '-i', card, '-filter_complex',
      `[0:v]${size},trim=0:${before.seconds}[a];[1:v]${size},trim=0:${after.seconds}[b];[2:v]${size}[c];[a][b][c]concat=n=3:v=1`]
    if (type === '.mp4') await run('ffmpeg', [...input, '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', draft])
    else {
      await run('ffmpeg', [...input, path.join(work, '%05d.png')])
      const files = (await readdir(work)).sort().map(name => path.join(work, name))
      // 손실 압축은 효과가 사라진 자리에 자국을 남기므로 무손실로 저장합니다.
      await run('img2webp', ['-loop', '0', '-kmin', '9', '-kmax', '60', '-lossless', '-m', '1', '-d', String(Math.round(1000 / FPS)), ...files, '-o', draft])
      const info = await run('webpmux', ['-info', draft])
      assert(info.includes(`Canvas size: ${width} x ${height}`) && Number(info.match(/Number of frames: (\d+)/)?.[1]) > 1, 'WebP에 움직이는 화면이 없습니다.')
    }
    const bytes = await readFile(draft)
    assert(bytes.length <= MAX_BYTES, `파일이 ${(bytes.length / 1e6).toFixed(1)}MB로 GitHub 한도 10MB를 넘습니다. 단계를 줄이세요.`)
    await rename(draft, output)
    return { output, width, height, seconds: Number(seconds.toFixed(1)), bytes: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex'), clicks: [before.clicks, after.clicks] }
  } finally {
    await rm(work, { recursive: true, force: true })
  }
}
