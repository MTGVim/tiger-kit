#!/usr/bin/env node
/** Run a built blind gallery in isolated Chrome: hidden names, layout, saving, export/import and reveal. */
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';
import {withPage} from '../../../../tk-explain/references/html/scripts/chrome-capture.mjs';

const pause = ms => new Promise(resolve => setTimeout(resolve, ms));

// Runs before the page: record what a reader would never notice, and answer dialogs from here.
const PRELOAD = `window.__tk = {errors: [], outside: [], dialogs: [], accept: false};
  window.WebSocket = class { constructor(url) { __tk.outside.push(String(url)); throw new Error('blocked'); } };
  addEventListener('error', e => __tk.errors.push(String(e.message || 'failed to load ' + (e.target.src || e.target.href)).slice(0, 200)), true);
  addEventListener('unhandledrejection', e => __tk.errors.push(String(e.reason).slice(0, 200)));
  // Read the result from the link instead of saving a file.
  addEventListener('click', e => { if (e.target.download) { __tk.saved = [e.target.download, fetch(e.target.href).then(r => r.text())]; e.preventDefault(); } }, true);
  window.confirm = text => { __tk.dialogs.push(text); return __tk.accept; };
  // Never touch the real clipboard; a refusal must leave the text selectable.
  Object.defineProperty(navigator, 'clipboard', {value: {writeText: () => Promise.reject(new Error('denied'))}});`;

// What a reader or a screen reader meets, hidden panels included. The answer itself sits encoded in a script.
// Values only, each with where it was found: ids and attribute names belong to the page frame and may share a word with a candidate name.
const SURFACE = `[['title', document.title], ...[...document.querySelectorAll('body, body *')].filter(e => !e.closest('script, style')).flatMap(e => [
  ...[...e.childNodes].filter(n => n.nodeType === 3).map(n => ['text', n.data]),
  ...[...e.attributes].filter(a => /^(alt|title|aria-label|aria-description|placeholder|href|src|download|poster|data-(html-src|media-src|item|candidate))$/.test(a.name))
    .map(a => [a.name, a.value.startsWith('data:') ? '' : a.value])])]`;

// The page may add a joint-entry mark, the item title and the producing model around the name.
const named = (text, name) => [text, text.replace('🔁 ', '')].some(t => t === name || t.startsWith(name + ' · ') || t.startsWith(name + 'LLM 모델: '));

// Short names match only as whole words; a file name may join the words with - or _. Hashes can spell a name such as Ada.
const leaks = (texts, words) => words.flatMap(word => {
  const plain = word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/[\s_-]+/g, '(?:[\\s_-]|%20)+');
  const pattern = new RegExp(word.length >= 3 ? plain : `(?<![A-Za-z0-9])${plain}(?![A-Za-z0-9])`, 'i');
  return texts.map(([where, text]) => [where, text.replace(/[a-f0-9-]{16,}/g, '')]).filter(([, text]) => pattern.test(text)).map(([where, text]) => `${word} in ${where}: ${text.slice(Math.max(0, text.search(pattern) - 40)).slice(0, word.length + 60).trim()}`);
});

async function check(page, url, keyPath, {forbid, screens}) {
  const keyText = await readFile(keyPath, 'utf8'), key = JSON.parse(keyText);
  // A bare number would match scores and counts everywhere.
  const words = [...Object.values(key.candidates).flatMap(c => [c.id, c.name]).filter(word => word && !/^\d+$/.test(word)), ...forbid];
  const js = expression => page.evaluate(expression);
  const click = id => js(`document.getElementById('${id}').click()`);
  const problems = [];
  const expect = (ok, problem) => { if (!ok) problems.push(problem); };
  await page.cdp('Page.addScriptToEvaluateOnNewDocument', {source: PRELOAD});
  // A reload clears the page's own records, so collect them first.
  const collect = async () => problems.push(...await js(`[...__tk.errors.splice(0).map(e => 'page error: ' + e), ...[...__tk.outside.splice(0),
    ...performance.getEntriesByType('resource').map(e => e.name).filter(n => /^https?:/.test(n))].map(n => 'outside request: ' + n.slice(0, 120))]`));
  const load = async () => { await page.goto(url); await pause(300); };
  // Leave first: goto returns at once when the address is unchanged.
  const reload = async () => { await collect(); await page.cdp('Page.navigate', {url: 'about:blank'}); await load(); };
  const attach = async (id, text) => {
    await js(`(() => { const input = document.getElementById('${id}'), files = new DataTransfer(); files.items.add(new File([${JSON.stringify(text)}], 'chosen.json', {type: 'application/json'}));
      input.files = files.files; input.dispatchEvent(new Event('change', {bubbles: true})); })()`);
    await pause(500);
  };
  const unlock = async () => { if (await js(`typeof embeddedAnswerKeyCode === 'string' && !embeddedAnswerKeyCode`)) await attach('key-file', keyText); };
  const exported = async () => {
    const [name, text] = await js(`(__tk.saved = null, document.querySelector('[data-result-download]').click(), __tk.saved ? Promise.all(__tk.saved) : [])`);
    if (!text) throw new Error('result download did not start');
    return {name, text, data: JSON.parse(text)};
  };

  await load();
  const data = await js(`(d => ({study: d.study, mode: d.mode || 'gallery', items: d.items.map(i => i.cards.map(c => c.candidate))}))(JSON.parse(document.getElementById('comparison-data').textContent))`);
  if (data.study !== key.study) throw new Error('the answer key belongs to another comparison');
  const versus = data.mode === 'versus';
  const fits = async label => expect(await js('document.documentElement.scrollWidth <= innerWidth'), `${label}: the page is wider than the screen`);
  const stages = await js(`document.querySelectorAll('#versus-stages button').length`);
  // False when that stage cannot be opened, such as a final with fewer than two winners.
  const stage = index => js(`(() => { const b = document.querySelectorAll('#versus-stages button')[${index}]; b.click(); return !b.disabled; })()`);
  const scan = async when => problems.push(...leaks(await js(SURFACE), words).map(leak => `name visible ${when} — ${leak}`));

  try {
    await scan('on the first screen');
    for (const [width, height] of [[375, 812], [1440, 900]]) {
      await page.setViewportSize({width, height});
      for (const theme of ['light', 'dark']) {
        await js(`document.querySelector('input[name="ht-theme"][value="${theme}"]').click()`);
        await pause(250);
        await fits(`${width}px ${theme}`);
        expect(await js('document.documentElement.dataset.theme') === theme, `${width}px: the ${theme} theme did not apply`);
        if (screens) await writeFile(join(screens, `${width}-${theme}.png`), await page.screenshot({clip: {x: 0, y: 0, width, height}}), {flag: 'wx'});
      }
    }

    // Leave work unfinished first: the reveal must warn, and refusing it must keep every name hidden.
    const ratings = `[...document.querySelectorAll('.sample')].filter(s => s.querySelector('[data-score]'))
      .map(s => [s.querySelector('[data-score]').value, s.querySelector('[data-note]').value, !!s.querySelector('[data-favorite]')?.checked])`;
    // Give every candidate its own mean and leave the last card unrated.
    const rate = () => js(`[...document.querySelectorAll('.sample')].filter(s => s.querySelector('[data-score]')).forEach((s, i, all) => {
      const set = (selector, field, value) => { const e = s.querySelector(selector); if (e) { e[field] = value; e.dispatchEvent(new Event('input', {bubbles: true})); } };
      const order = ${JSON.stringify(Object.keys(key.candidates))}, earlier = all.slice(0, i).filter(o => o.dataset.candidate === s.dataset.candidate).length;
      if (i < all.length - 1) set('[data-score]', 'value', String(order.indexOf(s.dataset.candidate) % 4 + 1 + earlier % 2));
      if (!i) { set('[data-note]', 'value', '검사 메모'); set('[data-favorite]', 'checked', true); } })`);
    // Alternate sides so that both buttons are used. False when nothing is left to press.
    const step = i => js(`(() => { const e = ['${i % 2 ? 'choose-right' : 'choose-left'}', 'bye', 'next-stage'].map(id => document.getElementById(id)).find(e => e && !e.hidden && !e.disabled);
      e?.click(); return !!e; })()`);
    const states = () => js(`[...document.querySelectorAll('#versus-stages button')].map(b => b.textContent.split(' · ').at(-1))`), open = state => /^(진행 중|대기)$/.test(state);
    const progress = d => versus ? JSON.stringify([d.items.map(i => i.events), d.final]) : JSON.stringify(d.ratings);
    if (versus) { await step(0); await pause(650); } else await rate();
    const unfinished = versus ? (await states()).slice(0, data.items.length).some(open) : (await js(ratings)).length > 0;
    await unlock();
    if (unfinished) {
      await click('reveal');
      expect(await js('__tk.dialogs.length') === 1, 'revealing an unfinished comparison did not ask for confirmation');
      await scan('after the reveal was refused');
    }

    // The advance animation ran once above; skip it for the remaining matches.
    await page.cdp('Emulation.setEmulatedMedia', {features: [{name: 'prefers-reduced-motion', value: 'reduce'}]});
    await page.setViewportSize({width: 375, height: 812});
    for (let i = 1; versus && i < 1000; i++) {
      await scan('during the matches');
      await fits('375px match');
      if (!await step(i)) break;
      await pause(5);
    }
    const ended = await states(), played = ended.slice(0, data.items.length);
    expect(!played.some(open) && (played.filter(s => s === '완료').length < 2 || ended.at(-1) === '완료'), 'some matches or the final could not be played');
    await scan('before the reveal');
    for (let i = 0; i < stages; i++) if (await stage(i)) await scan('before the reveal');
    const before = await exported(), values = [['file name', before.name]];
    JSON.parse(before.text, (field, value) => { if (typeof value === 'string') values.push([field, value]); return value; });
    problems.push(...leaks(values, words).map(leak => `name in the exported result — ${leak}`));
    const wanted = await js(ratings);
    if (wanted.length && !versus) expect(wanted[0][1] === '검사 메모' && before.data.ratings.length === wanted.length &&
      before.data.ratings.every((r, i) => String(r.score ?? '') === wanted[i][0]), 'the exported scores differ from the entered ones');
    const restored = async problem => expect(progress((await exported()).data) === progress(before.data) && JSON.stringify(await js(ratings)) === JSON.stringify(wanted), problem);
    await js(`document.querySelector('[data-result-copy]').click()`);
    await pause(200);
    expect(await js(`(() => { const e = document.activeElement; return e.tagName === 'TEXTAREA' && e.selectionEnd - e.selectionStart === e.value.length && e.value.length > 2; })()`),
      'a refused clipboard did not leave the result selected for copying');

    await reload();
    await restored('a reload lost the saved result');
    // Import into an empty page, or the saved copy would pass for the imported one.
    await js('localStorage.clear()');
    await reload();
    await attach('import-file', before.text);
    await restored('importing the exported result did not restore it');

    await unlock();
    await js('__tk.accept = true');
    const names = new Map(Object.entries(key.candidates).map(([token, c]) => [token, c.name]));
    if (versus) {
      for (let i = 0; i < stages; i++) {
        if (!await stage(i)) continue;
        const final = i === data.items.length, where = final ? 'the final' : `item ${i + 1}`;
        // The cards still on screen are the ones the final result must name.
        const tokens = final ? await js(`[...document.querySelectorAll('#final-grid .sample')].filter(s => !s.hidden).map(s => s.dataset.candidate)`)
          : data.items[i];
        await click('reveal');
        const rows = await js(`[...document.querySelectorAll('#summary ${final ? 'li' : '[data-tk-row-name]'}')].map(e => e.textContent)`);
        expect(tokens.length && rows.length === tokens.length && rows.every((text, n) => named(text, names.get(tokens[n]))), `wrong or missing names after the reveal in ${where}`);
        await fits(`375px result of ${where}`);
        if (i < stages - 1) await click('reveal');
      }
    } else {
      await click('reveal');
      // Match each name to its own card, not merely its presence somewhere on the page.
      const rows = await js(`[...document.querySelectorAll('.sample')].map(s => [s.dataset.candidate, s.querySelector('.identity').textContent])`);
      expect(rows.length === data.items.flat().length && rows.every(([token, text]) => named(text, names.get(token))), 'wrong or missing names after the reveal');
      const means = await js(`[...document.querySelectorAll('#summary tbody tr')].map(r => [r.cells[0].textContent, r.cells[1].textContent])`);
      for (const [token, name] of names) {
        const scores = before.data.ratings.filter(r => r.candidate === token && r.score).map(r => r.score);
        const mean = scores.length ? (scores.reduce((a, b) => a + b, 0) / scores.length).toFixed(2) : '미평가';
        expect(means.some(([label, value]) => named(label, name) && value === mean), `wrong mean after the reveal: ${name}`);
      }
      await fits('375px result');
    }
    await page.setViewportSize({width: 1440, height: 900});
    await pause(250);
    await fits('1440px result');
    await js(`Storage.prototype.setItem = () => { throw new DOMException('full', 'QuotaExceededError'); }`);
    // Opening a stage saves too.
    if (versus) await stage(0); else await rate();
    if (versus || wanted.length) expect(await js(`document.getElementById('status').textContent.includes('저장이 차단')`), 'a refused save was not reported');
  } catch (error) { problems.push(`check stopped: ${error.message}`); }
  await collect();
  return {status: problems.length ? 'fail' : 'pass', mode: data.mode, items: data.items.length, problems: [...new Set(problems)], unchecked: [
    'audio and video playback, saving files to disk, HTML samples and their capture toggle', 'sending both through, joint winners, undo, skipping the final',
    'refusing to reveal a versus comparison that one choice finishes', 'keyboard use, links, annotations and failed cards',
    'a wrong answer key or import file', 'text and images added by CSS, sample labels in the versus result', 'how the screens look and cues inside media, images and linked files']};
}

try {
  const {values, positionals: [input, ...rest]} = parseArgs({allowPositionals: true,
    options: {key: {type: 'string'}, forbid: {type: 'string', multiple: true, default: []}, screens: {type: 'string'}}});
  if (!input || rest.length || !values.key) throw new Error('Usage: check-gallery.mjs gallery.html --key answer-key.json [--forbid word ...] [--screens new-directory]');
  if (values.screens) await mkdir(values.screens);
  const result = await withPage(page => check(page, pathToFileURL(input).href, values.key, values), {pipe: true, timeout: 180000});
  console.log(JSON.stringify(result, null, 1));
  if (result.status !== 'pass') process.exitCode = 1;
} catch (error) {
  console.error(error.message);
  process.exitCode ||= 2;
}
