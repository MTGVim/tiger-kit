#!/usr/bin/env node
/** Offline report browser checks using the installed Chrome capture backend. */
import {readFile, writeFile, mkdir, mkdtemp} from 'node:fs/promises';
import {basename, join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {withPage, evaluate} from './chrome-capture.mjs';

async function main() {
  const [input, evidenceDir, widthsJson, runtimeFile] = process.argv.slice(2);
  if (!input || !evidenceDir || !widthsJson || !runtimeFile) throw Error('required arguments: html evidence widths runtime');
  const widths = JSON.parse(widthsJson);
  const runtime = JSON.parse(await readFile(runtimeFile, 'utf8'));
  const results = [], network = new Set();
  await mkdir(evidenceDir, {recursive: true});
  const captureDir = await mkdtemp(join(evidenceDir, 'chrome-pipe-'));
  for (const width of widths) {
    await withPage(async page => {
      await page.setViewportSize({width, height: 900});
      await page.watchWorkers();
      await page.goto(pathToFileURL(input).href);
      for (const theme of ['light', 'dark']) {
        const changed = await evaluate(page, '(() => { const theme=' + JSON.stringify(theme) +
          '; const dock=document.querySelector(".fs-reading-controls .fs-theme, [data-tk-report-controls] .fs-theme");' +
          'const control=document.querySelector("[data-ht-theme-control] input[value=\\""+theme+"\\"]");' +
          'if(dock){ const dark=document.documentElement.dataset.theme==="dark" || (!document.documentElement.dataset.theme && matchMedia("(prefers-color-scheme:dark)").matches);' +
          'if((theme==="dark")!==dark) dock.click(); else return true;' +
          'return document.documentElement.dataset.theme===theme;}' +
          'if(control){control.click();return document.documentElement.getAttribute("data-theme")===theme;}' +
          'document.documentElement.setAttribute("data-theme",theme);return true;})()');
        if (!changed) throw Error('theme control did not change data-theme');
        for (const ratio of [0, 0.25, 0.5, 0.75, 1]) {
          const row = await evaluate(page, '(async () => { (' + runtime.scroll + ')(' + ratio +
            '); await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))); return (' + runtime.inspect + ')();})()');
          row.theme = theme;
          row.ratio = ratio;
          row.page_errors = page.errors.slice();
          if ([0, 0.5, 1].includes(ratio) && [360, 375, 1440].includes(width)) {
            await evaluate(page, "Promise.all(document.getAnimations().filter(animation => " +
              "animation.effect?.target?.hasAttribute('data-tk-floating')).map(animation => animation.finished.catch(() => {})))");
            const name = join(basename(captureDir), width + '-' + theme + '-' + ratio + '.png');
            const png = await page.screenshot({clip: {x: 0, y: 0, width, height: 900}});
            await writeFile(join(evidenceDir, name), png, {flag: 'wx'});
            row.screenshot = name;
          }
          results.push(row);
        }
      }
      for (const url of page.requests) if (/^(https?|wss?|ftp):/i.test(url)) network.add(url);
    }, {viewport: {width, height: 900}, pipe: true});
  }
  process.stdout.write(JSON.stringify({views: results, blocked_network: [...network].sort(),
    visual_inspection: 'not performed by this script',
    delivery_transport: 'Chrome pipe local file navigation; network blocked by proxy and Chrome settings; file:// behavior tested'}));
}
main().catch(error => { console.error(error.stack || error.message); process.exitCode = 2; });
