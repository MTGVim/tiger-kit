#!/usr/bin/env node
/** Play every video in a local HTML page or a registered local Page to its end and compare its downloads with the originals. */
import {createHash} from 'node:crypto';
import {mkdtemp, readdir, readFile, realpath, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {basename, join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';
import {withPage} from './chrome-capture.mjs';

const MEDIA_NAME = /\.(mp4|m4v|webm|mov|gif|mp3|m4a|wav)$/i;
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));

async function until(read, ms) {
  const deadline = Date.now() + ms;
  for (;;) {
    const value = await read();
    if (value || Date.now() > deadline) return value;
    await pause(100);
  }
}

/** Click an element's center as a user would; false when it is hidden or covered. */
async function click(page, element) {
  const point = await page.evaluate(`(async () => {
    const element = ${element};
    element.scrollIntoView({block: 'center', behavior: 'instant'});
    await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
    const box = element.getBoundingClientRect(), x = box.x + box.width / 2, y = box.y + box.height / 2;
    const hit = box.width && box.height && document.elementFromPoint(x, y);
    // A player may lay its own start button over the video, inside the same frame.
    return hit && (element.contains(hit) || element.parentElement.contains(hit)) ? {x, y} : null;
  })()`);
  if (!point) return false;
  const {x, y} = await page.offset();
  for (const type of ['mousePressed', 'mouseReleased']) {
    await page.cdp('Input.dispatchMouseEvent', {type, x: point.x + x, y: point.y + y, button: 'left', clickCount: 1});
  }
  return true;
}

async function playVideo(page, index, expectLoop) {
  const video = `document.querySelectorAll('video')[${index}]`;
  const row = {index};
  const state = () => page.evaluate(`(() => { const v = ${video}, s = v.tkSeen;
    return {time: v.currentTime, duration: v.duration, width: v.videoWidth, height: v.videoHeight, controls: v.controls,
      loop: v.loop, paused: v.paused, finished: s.ended || s.wrapped, idle: v.paused && !v.readyState && v.networkState !== 2,
      error: v.error && (v.error.message || 'code ' + v.error.code)}; })()`);
  const playing = async () => {
    const s = await state();
    return s.error || s.finished || s.width && s.time > Math.min(.35, s.duration / 2) ? s : null;
  };
  // Autoplay may be about to start, running or over: settle it, then replay from the beginning.
  // Chrome holds muted autoplay back until the video is on screen.
  await page.evaluate(`${video}.scrollIntoView({block: 'center', behavior: 'instant'})`);
  const autoplay = await page.evaluate(`${video}.autoplay`) &&
    await until(() => page.evaluate(`!${video}.paused || ${video}.ended`), 3000);
  if (autoplay) {
    await page.evaluate(`(() => { const v = ${video}; v.pause(); v.currentTime = 0; })()`);
    await until(() => page.evaluate(`!${video}.seeking`), 5000);
    await pause(100);
  }
  await page.evaluate(`(() => { const v = ${video}, s = v.tkSeen = {};
    v.addEventListener('playing', () => { s.playing = true; });
    v.addEventListener('ended', () => { s.ended = true; });
    v.addEventListener('seeking', () => { if (s.playing && v.currentTime < .1) s.wrapped = true; }); })()`);
  if (autoplay) await page.evaluate(`void ${video}.play().catch(() => {})`);
  row.started = autoplay ? 'autoplay' : 'click';
  let now = null;
  if (autoplay || await click(page, video)) {
    // Native controls ignore a click on the picture until something is loaded, and always inside a cross-origin frame.
    const started = Date.now();
    now = await until(async () => await playing() || Date.now() - started > 2000 && (s => s.idle || page.framed && s.controls && s.paused)(await state()) && 'idle', 10000);
  }
  if (!now || now === 'idle') {
    if (!(await state()).controls) return {...row, problem: 'clicking the video did not start playback'};
    row.started = 'script';
    await page.evaluate(`void ${video}.play().catch(() => {})`, {userGesture: true});
    now = await until(playing, 10000);
  }
  if (!now || now.error) return {...row, problem: now ? `playback error: ${now.error}` : 'playback did not start'};
  Object.assign(row, {width: now.width, height: now.height, duration_s: now.duration, loop: now.loop});
  if (!Number.isFinite(now.duration)) return {...row, problem: 'duration is not finite'};
  // Play through instead of seeking: damage in the middle only shows when it is decoded.
  const rate = Math.min(8, Math.max(1, now.duration / 2));
  await page.evaluate(`${video}.playbackRate = ${rate}`);
  let last;
  const end = await until(async () => { last = await state(); return last.error || last.finished; }, now.duration / rate * 3000 + 15000);
  if (!end || last.error) {
    await page.evaluate(`${video}.pause()`);
    return {...row, playback: 'failed', problem: `playback stopped at ${last.time.toFixed(2)} s: ${last.error || 'the end was not reached'}`};
  }
  await pause(600);
  row.playback = (await state()).paused ? 'stopped' : 'looped';
  await page.evaluate(`${video}.pause()`);
  if ((row.playback === 'looped') !== expectLoop) row.problem = `expected ${expectLoop ? 'looped' : 'stopped'}`;
  return row;
}

const downloadLinks = page => page.evaluate(`[...document.querySelectorAll('a[download]')].map((a, i) => ({i,
  name: a.download || (a.protocol === 'data:' || a.getAttribute('href')?.startsWith('#') ? '' : decodeURIComponent(a.pathname.split('/').pop())),
  local: a.protocol === 'file:', media: /^(data:(video|audio)|#tk-media-)/.test(a.getAttribute('href'))}))`);

async function compareDownload(page, link, original, want, scratch) {
  const row = {original: basename(original), link: link.name};
  const dir = await mkdtemp(join(scratch, 'download-'));
  await page.cdp('Browser.setDownloadBehavior', {behavior: 'allowAndName', downloadPath: dir});
  if (!await click(page, `document.querySelectorAll('a[download]')[${link.i}]`)) return {...row, problem: 'download link is hidden or covered'};
  const saved = await until(async () => (await readdir(dir)).length, 10000);
  const file = saved && await until(async () => (await readdir(dir)).find(name => !name.endsWith('.crdownload')), 60000);
  // Chrome opens a separate file: target in the tab unless page script serves the embedded copy.
  if (!file) return {...row, problem: saved ? 'download did not finish' : link.local
    ? 'link targets a separate local file, which a file:// page does not save' : 'download did not start'};
  let got;
  row.match = await until(async () => { got = await readFile(join(dir, file)); return got.equals(want); }, 2000);
  row.bytes = got.length;
  row.sha256 = createHash('sha256').update(got).digest('hex');
  if (!row.match) row.problem = `downloaded bytes differ from the original (${want.length} bytes)`;
  return row;
}

async function compareDownloads(page, originals, scratch) {
  const links = await downloadLinks(page), rows = [], used = new Set();
  const media = links.filter(link => link.media || MEDIA_NAME.test(link.name));
  for (const original of originals) {
    let targets = links.filter(link => link.name === basename(original));
    if (!targets.length && originals.length === 1 && media.length === 1) targets = media;
    if (!targets.length) rows.push({original: basename(original),
      problem: `no download link with this name; found ${JSON.stringify(media.map(link => link.name))}`});
    const want = await readFile(original);
    for (const link of targets) { used.add(link.i); rows.push(await compareDownload(page, link, original, want, scratch)); }
  }
  return {downloads: rows, unchecked: links.filter(link => !used.has(link.i)).map(link => link.name)};
}

/** The frame that holds the registered document: Open Artifacts shows it inside its own shell. */
async function registeredFrame(page) {
  const top = (await page.cdp('Page.getFrameTree')).frameTree.frame.id;
  let found = [];
  await until(async () => {
    found = [];
    for (const frame of page.frames().filter(frame => frame.frameId !== top)) {
      const ready = await page.evaluate(`document.readyState === 'complete' && document.querySelectorAll('video').length`,
        {contextId: frame.contextId}).catch(() => 0);
      if (ready) found.push(frame);
    }
    return found.length;
  }, 20000);
  if (found.length !== 1) throw new Error(found.length ? 'videos are in several frames; check this Page by hand' : 'no video appeared in the Page; confirm it is still registered');
  const [{contextId, frameId}] = found;
  await page.cdp('DOM.enable');
  return {
    framed: true,
    cdp: page.cdp,
    evaluate: (expression, options) => page.evaluate(expression, {contextId, ...options}),
    async offset() {
      const {backendNodeId} = await page.cdp('DOM.getFrameOwner', {frameId});
      const {quads: [[x, y]]} = await page.cdp('DOM.getContentQuads', {backendNodeId});
      return {x, y};
    },
  };
}

export async function checkMedia(input, originals, {expectLoop = false, width = 1280} = {}) {
  const registered = /^http:/i.test(input) ? new URL(input) : null;
  if (registered && (registered.hostname !== '127.0.0.1' || !registered.port)) throw new Error('only a Page served at http://127.0.0.1:<port>/ can be checked');
  const url = registered ? registered.href : pathToFileURL(await realpath(input)).href;
  const scratch = await mkdtemp(join(tmpdir(), 'tk-check-media-'));
  try {
    return await withPage(async top => {
      await top.cdp('Page.addScriptToEvaluateOnNewDocument', {source: `window.__tkErrors = [];
        addEventListener('error', e => __tkErrors.push(String(e.message).slice(0, 300)));
        // A dialog would block every later command.
        for (const name of ['alert', 'confirm', 'prompt']) window[name] = () => { __tkErrors.push(name + '() dialog'); };
        addEventListener('unhandledrejection', e => __tkErrors.push(String(e.reason).slice(0, 300)));`});
      await top.goto(url);
      const page = registered ? await registeredFrame(top) : {...top, offset: () => ({x: 0, y: 0})};
      const count = await page.evaluate(`document.querySelectorAll('video').length`);
      const videos = [];
      for (let i = 0; i < count; i++) videos.push(await playVideo(page, i, expectLoop));
      const {downloads, unchecked} = await compareDownloads(page, originals, scratch);
      const rest = await page.evaluate(`({errors: __tkErrors, audio: document.querySelectorAll('audio').length,
        iframes: document.querySelectorAll('iframe').length})`);
      const problems = [...videos, ...downloads].some(row => row.problem) || !count || rest.errors.length;
      return {status: problems ? 'fail' : 'pass', ...(registered ? {url: input} : {}), videos, downloads, page_errors: rest.errors,
        unchecked: {audio: rest.audio, iframes: rest.iframes, downloads: unchecked}};
    }, {viewport: {width, height: 900}, pipe: true, timeout: 600000, localPort: registered?.port});
  } finally {
    await rm(scratch, {recursive: true, force: true});
  }
}

const usage = 'Usage: check-media.mjs page.html|http://127.0.0.1:<port>/a/<id> [original.mp4 ...] [--expect-loop] [--width 320-3840]';
try {
  const {values, positionals: [input, ...originals]} = parseArgs({allowPositionals: true,
    options: {'expect-loop': {type: 'boolean'}, width: {type: 'string', default: '1280'}}});
  const width = Number(values.width);
  if (!input || !Number.isInteger(width) || width < 320 || width > 3840) throw new Error(usage);
  await Promise.all(originals.map(file => readFile(file)));
  const result = await checkMedia(input, originals, {expectLoop: values['expect-loop'], width});
  console.log(JSON.stringify(result));
  if (result.status !== 'pass') process.exitCode = 1;
} catch (error) {
  console.error(error.message);
  process.exitCode ||= 2;
}
