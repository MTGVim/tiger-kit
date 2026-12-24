#!/usr/bin/env python3
"""Check final report/gallery HTML. No installation or remote requests.

Without --browser, checks are static only. --browser uses installed Python
Playwright with Chromium over loopback, or the offline Chrome pipe fallback. Browser screenshots still require
human/visual inspection; this tool does not declare that inspection complete.
"""
import argparse
import hashlib
from html.parser import HTMLParser
import json
import mimetypes
import os
import secrets
import sys
import posixpath
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
from pathlib import Path
import re
from urllib.parse import urlsplit, unquote

from html_controls import component_assets, external_link, safe_link

STUDIO_MARK = 'feedback-studio'
REPORT_TOKENS = ('--text', '--panel')
CSS_NON_CODE = re.compile('(?s)/\\*.*?\\*/|"(?:\\\\.|[^"\\\\])*"|\'(?:\\\\.|[^\'\\\\])*\'')
REMOTE_CSS = re.compile(r'''(?i)(?:@import\s*|url\(\s*)["']?\s*((?:https?:|//)[^\s"')]*)''')


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.h1 = 0
        self.toc = 0
        self.report_bar = 0
        self.report_tools = 0
        self.ids = set()
        self.errors = []
        self.inert = 0
        self.studio = 0
        self.download = 0
        self.export = 0
        self.component_sheets = []
        self.component_css = None
        self.built_report = False
        self.report_sheets = []
        self.report_css = None
        self.style_css = None

    def check_remote(self, value):
        url = urlsplit(value)
        if url.netloc or url.scheme in ('http', 'https'):
            self.errors.append('automatic remote resource: ' + value)

    def check_css(self, css):
        css = CSS_NON_CODE.sub(lambda match: ' ' if match[0].startswith('/*') else match[0], css)
        css = re.sub(r'(?i)@namespace\b[^;{}]*;', ' ', css)  # a name, never fetched
        for value in REMOTE_CSS.findall(css):
            self.errors.append('automatic remote resource: ' + value)

    def handle_comment(self, data):
        if not self.inert and data.strip() == STUDIO_MARK:
            self.studio += 1

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'template':
            if 'data-ht-export' in attrs and not self.inert:
                self.export += 1
            self.inert += 1
        if self.inert:
            return
        if external_link(tag, attrs) and not safe_link(attrs):
            self.errors.append(f'line {self.getpos()[0]}: external link requires target="_blank" and rel="noopener noreferrer"')
        if tag == 'html' and 'data-tk-report' in attrs:
            self.built_report = True
        self.check_css(attrs.get('style') or '')
        if tag == 'style':
            self.style_css = []
            if 'data-tk-components' in attrs:
                self.component_css = []
            elif self.built_report:
                self.report_css = []
        if 'data-ht-download' in attrs:
            self.download += 1
        if tag == 'h1':
            self.h1 += 1
        if tag == 'nav' and 'toc' in attrs.get('class', '').split():
            self.toc += 1
        if tag == 'div' and 'rp-bar' in attrs.get('class', '').split():
            self.report_bar += 1
        if tag == 'div' and 'rp-tools' in attrs.get('class', '').split():
            self.report_tools += 1
        if attrs.get('id'):
            if attrs['id'] in self.ids:
                self.errors.append('duplicate id: ' + attrs['id'])
            self.ids.add(attrs['id'])
        if tag in ('img', 'script', 'iframe', 'video', 'audio', 'source', 'link'):
            value = attrs.get('src') or (attrs.get('href') if tag == 'link' else '')
            self.check_remote(value or '')
        self.check_remote(attrs.get('poster') or '')
        # srcset candidates: a URL runs to whitespace, so commas inside data: URLs stay with it.
        for value in re.findall(r'[\s,]*(\S*[^\s,])(?:\s+[^,]*)?', attrs.get('srcset') or ''):
            self.check_remote(value)

    def handle_endtag(self, tag):
        if tag == 'template' and self.inert:
            self.inert -= 1
        if tag == 'style' and self.style_css is not None:
            self.check_css(''.join(self.style_css))
            self.style_css = None
        if tag == 'style' and self.component_css is not None:
            self.component_sheets.append(''.join(self.component_css))
            self.component_css = None
        if tag == 'style' and self.report_css is not None:
            self.report_sheets.append(''.join(self.report_css))
            self.report_css = None

    def handle_data(self, data):
        if self.style_css is not None:
            self.style_css.append(data)
        if self.component_css is not None:
            self.component_css.append(data)
        if self.report_css is not None:
            self.report_css.append(data)


def static_check(text, profile='report', require_studio=False):
    doc = Document()
    doc.feed(text)
    if doc.h1 != 1:
        doc.errors.append(f'expected one h1, found {doc.h1}')
    if profile == 'report':
        if doc.report_bar != 1 or doc.report_tools != 1:
            doc.errors.append('report profile expects build_page.py output (report shell missing; rebuild with build_page.py instead of adding a TOC by hand)')
        elif doc.toc != 1:
            doc.errors.append(f'report profile expects build_page.py output (one shell TOC); rebuild with build_page.py instead of adding a TOC by hand (found {doc.toc})')
    if doc.built_report:
        css = CSS_NON_CODE.sub(' ', '\n'.join(doc.report_sheets))
        document_rules = [
            declarations for selectors, declarations in re.findall(r'(?:^|(?<=[{}]))([^{}]+)\{([^{}]*)\}', css)
            if any(selector.strip() in {':root', 'html', 'body', 'html[data-tk-report]', ':root[data-tk-report]'} for selector in selectors.split(','))
        ]
        for token in REPORT_TOKENS:
            if not any(re.search(r'(?:^|;)\s*' + re.escape(token) + r'\s*:\s*[^\s;}]+', rule)
                       for rule in document_rules):
                doc.errors.append(f'report stylesheet is missing {token}; keep page.css or define it on :root, html or body')
    if profile == 'report' and doc.download and not doc.export:
        doc.errors.append('download button without embedded export; run package_html.py')
    if require_studio and doc.studio != 1:
        doc.errors.append(f'expected one real feedback-studio comment, found {doc.studio}')
    if require_studio:
        expected = component_assets().removeprefix('<style data-tk-components>').removesuffix('</style>\n')
        if doc.component_sheets != [expected]:
            doc.errors.append('delivery needs one current shared canvas stylesheet; rebuild through the delivery shell')
    return doc.errors


READING_SCROLLER = r'''() => document.documentElement.classList.contains('fs-reading-scroll')
  ? document.body : document.scrollingElement'''

SCROLL_RUNTIME = '(ratio) => { const scroller = (' + READING_SCROLLER + r''')();
  scroller.scrollTo({top: (scroller.scrollHeight - scroller.clientHeight) * ratio, behavior: 'instant'});
}'''

RUNTIME = '() => { const scroller = (' + READING_SCROLLER + r''')();
  const visible = element => element.checkVisibility({checkOpacity: true, checkVisibilityCSS: true});
  const errors = [], warnings = [];
  for (const link of document.querySelectorAll('a[href],area[href]')) {
    const href = link.getAttribute('href').trim();
    if (link.hasAttribute('download') || !href || /^[#?]/.test(href) ||
        (/^[a-z][a-z0-9+.-]*:/i.test(href) && !/^https?:/i.test(href))) continue;
    const rel = (link.getAttribute('rel') || '').toLowerCase().split(/\s+/);
    if (link.getAttribute('target') !== '_blank' || rel.includes('opener') ||
        !rel.includes('noopener') || !rel.includes('noreferrer')) errors.push('external link can replace the current page');
  }
  if (scroller.scrollWidth > innerWidth + 1)
    errors.push('horizontal overflow');
  if (document.documentElement.hasAttribute("data-tk-report") ||
      document.body.querySelector(":scope > [data-tk-delivery-shell]")) {
    const probe = document.createElement("span");
    probe.style.backgroundColor = "var(--tk-canvas)";
    probe.hidden = true;
    document.body.append(probe);
    const canvas = getComputedStyle(probe).backgroundColor;
    probe.remove();
    if ([document.documentElement, document.body].some(node => {
      const style = getComputedStyle(node);
      return style.backgroundColor !== canvas || style.backgroundImage !== "none";
    })) errors.push("document canvas differs from the shared TigerKit surface");
  }
  const headingLeaks = new Set();
  const textNodes = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node; (node = textNodes.nextNode());) {
    const match = node.data.match(/(?:^|\n)[ \t]*(#{1,}[ \t]+[^\n]+|#{1,}[ \t]*(?=\n|$))/);
    if (!match || node.parentElement.closest('code,pre,script,style,textarea')) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    if (visible(node.parentElement) && range.getBoundingClientRect().width)
      headingLeaks.add(match[1].trim());
  }
  errors.push(...[...headingLeaks].map(heading => 'visible Markdown heading: ' + heading));
  if (innerWidth === 400) {
    for (const table of document.querySelectorAll('table')) {
      if (!visible(table)) continue;
      const title = table.caption?.textContent.trim() || table.querySelector('th')?.textContent.trim() || '(untitled)';
      const columns = [...table.rows].reduce((maximum, row) => Math.max(maximum,
        [...row.cells].reduce((count, cell) => count + cell.colSpan, 0)), 0);
      if (columns > 6) warnings.push('table exceeds six columns at 400px: ' + title + ' (' + columns + ')');
      let boundary = table.parentElement;
      while (boundary && !['auto', 'scroll'].includes(getComputedStyle(boundary).overflowX))
        boundary = boundary.parentElement;
      const box = (boundary || table).getBoundingClientRect();
      if (box.left < -1 || box.right > innerWidth + 1)
        warnings.push('table lacks a contained horizontal scroll area at 400px: ' + title);
    }
    for (const label of document.querySelectorAll('svg :is(text,tspan,textPath)')) {
      const text = [...label.childNodes].filter(node => node.nodeType === Node.TEXT_NODE)
        .map(node => node.textContent).join('').trim();
      if (!text || !visible(label)) continue;
      const matrix = label.getScreenCTM();
      const size = matrix && parseFloat(getComputedStyle(label).fontSize) * Math.hypot(matrix.c, matrix.d);
      if (size > 0 && size < 11)
        warnings.push('SVG label below 11px at 400px: ' + text + ' (' + size.toFixed(1) + 'px)');
    }
  }
  const elements = [...document.querySelectorAll('button,input:not([type=hidden]),select,textarea,summary,a[href]')];
  const selector = element => {
    if (!element) return '(none)';
    if (element.id) return '#' + CSS.escape(element.id);
    const tag = element.localName + [...element.classList].map(name => '.' + CSS.escape(name)).join('');
    const attribute = ['data-sort', 'aria-label', 'name'].find(name => element.hasAttribute(name));
    return attribute ? tag + '[' + attribute + '="' + CSS.escape(element.getAttribute(attribute)) + '"]' : tag;
  };
  let checked = 0;
  for (const el of elements) {
    if (el.disabled || el.closest('[hidden],[inert]')) continue;
    let target = el;
    // A visually hidden native radio is operated through its visible label.
    if (el.matches('input[type=radio],input[type=checkbox]') && el.closest('label')) target = el.closest('label');
    const closed = target.closest('details:not([open])');
    if (closed && !closed.querySelector('summary')?.contains(target)) continue;
    const s = getComputedStyle(target);
    const bottom = scroller === document.body && !target.closest('.fs-root')
      ? scroller.getBoundingClientRect().bottom : innerHeight;
    const r = [...target.getClientRects()].find(box => box.width && box.height &&
      box.top >= 0 && box.bottom <= bottom && box.left >= 0 && box.right <= innerWidth);
    if (!r || s.visibility !== 'visible' || s.display === 'none') continue;
    const y = r.top + r.height / 2;
    const hit = document.elementFromPoint(r.left+r.width/2,y);
    if (!hit || !(target === hit || target.contains(hit))) {
      const label = (el.textContent || el.getAttribute('aria-label') || el.tagName).trim().slice(0,80);
      const covering = hit?.closest('.rp-tools,.rp-bar,.toc,.fs-reading-controls,button,a') || hit;
      const column = el.closest('[data-sort]');
      const control = column && column !== el ? selector(column) + ' ' + selector(el) : selector(el);
      const detail = label + ' [' + control + '] hit ' + selector(hit) + ' via ' + selector(covering)
        + ' (scrollY=' + Math.round(scroller.scrollTop) + ')';
      // Floating or sticky controls can cover scrolling content beneath them.
      // Scroll that control into an unobscured viewport before deciding.
      if (hit && hit.closest('.rp-tools,.rp-bar,.toc') && !target.closest('.rp-bar')) {
        warnings.push('control underneath sticky chrome: ' + detail);
      } else errors.push('covered control: ' + detail);
    }
    checked++;
  }
  // Check the rendered text, including the label background inherited from its toolbar.
  const reportTools = document.querySelector('.rp-tools');
  const dockTheme = document.querySelector('.fs-reading-controls .fs-theme, [data-tk-report-controls] .fs-theme');
  const themeLabels = [...(reportTools || document).querySelectorAll('[data-ht-theme-control] .ht-theme-option > span')]
    .filter(label => label.offsetWidth && label.offsetHeight && getComputedStyle(label).visibility === 'visible');
  if (document.querySelector('[data-tk-delivery-shell]')) {
    const tools = '.fs-reading-controls';
    if (document.querySelector('[data-tk-topbar], .fs-topbar')) errors.push('duplicate title bar');
    const dock = document.querySelector(tools);
    const scrollArea = document.querySelector('[data-tk-scroll-root]') ||
      (document.documentElement.classList.contains('fs-reading-scroll') ? document.body : null);
    if (scrollArea && Math.abs(scrollArea.getBoundingClientRect().height - innerHeight) > 1)
      errors.push('reader viewport must use the full window height');
    if (!dock || getComputedStyle(dock).position !== 'fixed') errors.push('reader tools must float');
    if (!dockTheme || themeLabels.length) errors.push('delivery must use a single reader theme button');
    for (const selector of ['.fs-theme', '[aria-label="새로고침"]', '[data-ht-download]:not([hidden])']) {
      const buttons = [...document.querySelectorAll(selector)];
      if (selector.startsWith('[data-ht-download]') && !buttons.length) continue;
      const owned = buttons.filter(button => button.closest(tools));
      if (owned.length !== 1 || !owned[0].hasAttribute('data-tk-floating'))
        errors.push('missing or misplaced reader control: ' + selector);
    }
  }
  if (dockTheme) {
    const box = dockTheme.getBoundingClientRect();
    if (box.width < 44 || box.height < 44 || !dockTheme.getAttribute('aria-label'))
      errors.push('reader theme button needs a label and a 44px target');
  } else if (reportTools && themeLabels.length !== 3)
    errors.push('report theme toolbar must show system, light, and dark labels');
  if (themeLabels.length) {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 1;
    const pixel = canvas.getContext('2d', {willReadFrequently:true});
    const luminance = () => {
      const channels = [...pixel.getImageData(0,0,1,1).data].slice(0,3).map(value => {
        const c = value / 255;
        return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4;
      });
      return .2126 * channels[0] + .7152 * channels[1] + .0722 * channels[2];
    };
    for (const label of themeLabels) {
      const layers = [];
      for (let node = label; node; node = node.parentElement) {
        const style = getComputedStyle(node);
        if (style.backgroundImage !== 'none') break;
        layers.push(style.backgroundColor);
      }
      // Image backgrounds and a transparent document canvas require visual inspection.
      pixel.clearRect(0,0,1,1);
      for (const color of layers.reverse()) {
        pixel.fillStyle = color;
        pixel.fillRect(0,0,1,1);
      }
      if (pixel.getImageData(0,0,1,1).data[3] !== 255) {
        warnings.push('theme label background needs visual inspection: ' + label.textContent.trim());
        continue;
      }
      const background = luminance();
      pixel.fillStyle = getComputedStyle(label).color;
      pixel.fillRect(0,0,1,1);
      const text = luminance();
      const ratio = (Math.max(background,text)+.05)/(Math.min(background,text)+.05);
      if (ratio < 4.5)
        errors.push('theme label contrast below 4.5:1: ' + label.textContent.trim() + ' (' + ratio.toFixed(2) + ':1)');
    }
  }
  // Only validate the export icon after payload preparation has made it visible.
  for (const button of document.querySelectorAll('[data-ht-download]:not([hidden])')) {
    if (getComputedStyle(button).display === 'none') continue;
    const svg = button.querySelector('svg');
    if (!svg) { errors.push('visible download button has no SVG icon'); continue; }
    const rect = svg.getBoundingClientRect(), style = getComputedStyle(svg);
    if (rect.width <= 0 || rect.height <= 0 || style.visibility === 'hidden' || style.stroke === 'none' || style.strokeWidth === '0px')
      errors.push('visible download SVG has no rendered size or stroke');
  }
  for (const tag of document.querySelectorAll('[data-tk-ui~="button"][aria-pressed="true"] [data-tk-ui~="pill"]')) {
    if (!tag.getClientRects().length || getComputedStyle(tag).visibility !== 'visible') continue;
    const row = tag.closest('[data-tk-ui~="button"][aria-pressed="true"]');
    const fill = getComputedStyle(tag).backgroundColor;
    if (fill === 'rgba(0, 0, 0, 0)' || fill === getComputedStyle(row).backgroundColor)
      errors.push('selected row and tag need distinct backgrounds: ' + tag.textContent.trim());
  }
  if (document.documentElement.hasAttribute('data-tk-report')) {
    const collapsed = [...document.querySelectorAll('main :is(.rp-details, .rp-fold):not([open])')];
    // Include folded evidence while preserving the page state inspected by the other checks.
    try {
      for (const details of collapsed) details.open = true;
      for (const container of document.querySelectorAll(
        'main > section, main :is(.rp-details, .rp-fold, .decision, .callout, .note)'
      )) {
        let previous;
        for (const child of container.children) {
          if (!visible(child) || ['absolute', 'fixed'].includes(getComputedStyle(child).position)) continue;
          const rect = child.getBoundingClientRect();
          if (!rect.height || !rect.width) continue;
          if (previous && rect.top - previous.bottom > 40) {
            const label = container.closest('section')?.id || container.tagName.toLowerCase();
            warnings.push('report block gap exceeds 40px: ' + label + ' (' + Math.round(rect.top - previous.bottom) + 'px)');
          }
          previous = rect;
        }
      }
    } finally {
      for (const details of collapsed) details.open = false;
    }
  }
  const title = document.querySelector('h1');
  if (scroller.scrollTop === 0 && title && title.getBoundingClientRect().top < 8) warnings.push('title top padding needs visual inspection');
  return {errors,warnings,checked,scrollY:scroller.scrollTop,width:innerWidth,height:innerHeight,background:getComputedStyle(document.body).backgroundColor};
}'''


def snapshot_resources(path):
    """Serve only this exact HTML and its declared automatic local assets."""
    root = path.parent.resolve(strict=True)
    resources = {'/entry.html': (path.read_bytes(), 'text/html; charset=utf-8')}
    class Resources(HTMLParser):
        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            value = attrs.get('src') or (attrs.get('href') if tag == 'link' else None)
            if not value:
                return
            url = urlsplit(value)
            if url.scheme or url.netloc or not url.path:
                return
            lexical = root / unquote(url.path)
            current = root
            for part in Path(unquote(url.path)).parts:
                current = current / part
                if current.is_symlink():
                    raise ValueError('browser assets must not use symlinks')
            target = lexical.resolve(strict=True)
            target.relative_to(root)
            key = '/' + target.relative_to(root).as_posix()
            resources[key] = (target.read_bytes(), mimetypes.guess_type(target.name)[0] or 'application/octet-stream')
    Resources().feed(path.read_text(encoding='utf-8'))
    return resources


def serve_snapshot(resources):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            key = posixpath.normpath(unquote(urlsplit(self.path).path))
            if key not in resources:
                self.send_error(404)
                return
            data, mime = resources[key]
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(data)
        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f'http://127.0.0.1:{server.server_port}'



def chrome_fallback(path, evidence, widths, dom_only=False, runtime=RUNTIME):
    """Use the installed Chrome pipe with no dependency installation."""
    import shutil
    import subprocess
    import tempfile
    if dom_only:
        raise RuntimeError('--dom-only requires Python Playwright; Chrome fallback navigates a local file')
    node = shutil.which('node')
    if not node:
        raise RuntimeError('Python Playwright and Node Chrome pipe unavailable; browser check not run')
    evidence.mkdir(parents=True, exist_ok=True)
    script = Path(__file__).with_name('check-page-chrome.mjs')
    with tempfile.TemporaryDirectory(prefix='tk-page-runtime-') as temp:
        runtime_file = Path(temp) / 'runtime.js'
        runtime_file.write_text(json.dumps({'inspect': runtime, 'scroll': SCROLL_RUNTIME}), encoding='utf-8')
        proc = subprocess.run(
            [node, str(script), str(path.resolve()), str(evidence.resolve()),
             json.dumps(widths), str(runtime_file)],
            capture_output=True, text=True, timeout=180)
        if proc.returncode:
            raise RuntimeError('Chrome pipe browser check failed: ' + proc.stderr[-2000:])
        try:
            return json.loads(proc.stdout)
        except json.JSONDecodeError as error:
            raise RuntimeError('Chrome pipe returned invalid browser results') from error


def browser_check(path, evidence, executable, widths, dom_only=False, runtime=RUNTIME):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return chrome_fallback(path, evidence, widths, dom_only, runtime)
    evidence.mkdir(parents=True, exist_ok=True)
    results, network = [], []
    resources = snapshot_resources(path)
    if dom_only and len(resources) != 1:
        raise ValueError('--dom-only requires self-contained HTML; external local assets need a real page load')
    server, thread, origin = (None, None, None) if dom_only else serve_snapshot(resources)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, executable_path=executable)
            try:
                for width in widths:
                    context = browser.new_context(viewport={'width':width,'height':900}, reduced_motion='reduce')
                    page = context.new_page()
                    page_errors = []
                    page.on('pageerror', lambda e: page_errors.append(str(e)))
                    def intercept(route):
                        url = route.request.url
                        if url.startswith(('http:', 'https:')) and (origin is None or not url.startswith(origin + '/')):
                            network.append(url)
                            route.abort()
                        else:
                            route.continue_()
                    page.route('**/*', intercept)
                    if dom_only:
                        page.set_content(path.read_text(encoding='utf-8'))
                    else:
                        page.goto(origin + '/entry.html')
                    for theme in ('light','dark'):
                        control = page.locator(f'[data-ht-theme-control] input[value="{theme}"]')
                        dock = page.locator('.fs-reading-controls .fs-theme, [data-tk-report-controls] .fs-theme')
                        # Reports must exercise their actual UI; galleries support OS theme.
                        if dock.count():
                            action = '밝게 전환' if theme == 'light' else '어둡게 전환'
                            if dock.get_attribute('aria-label') == action:
                                dock.click()
                                if page.locator('html').get_attribute('data-theme') != theme:
                                    raise RuntimeError('reader theme button did not change data-theme')
                            else:
                                page.emulate_media(color_scheme=theme)
                        elif control.count():
                            control.locator('..').click()
                            if page.locator('html').get_attribute('data-theme') != theme:
                                raise RuntimeError('theme control did not change data-theme')
                        else:
                            page.emulate_media(color_scheme=theme)
                        page.wait_for_timeout(60)
                        for ratio in (0, .25, .5, .75, 1):
                            page.evaluate(SCROLL_RUNTIME, ratio)
                            page.wait_for_timeout(60)
                            row = page.evaluate(runtime)
                            row.update({'theme':theme,'ratio':ratio,'page_errors':page_errors.copy()})
                            results.append(row)
                            if ratio in (0,.5,1) and width in (375,1440):
                                name = f'{path.stem}-{width}-{theme}-{ratio:g}.png'
                                page.screenshot(path=str(evidence/name), full_page=False)
                                row['screenshot'] = name
                    context.close()
            finally:
                browser.close()
    except Exception as error:
        raise RuntimeError('browser verification failed: ' + str(error)) from error
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
    return {'views':results,'blocked_network':sorted(set(network)),
            'visual_inspection':'not performed by this script',
            'delivery_transport':('DOM-only set_content; navigation and origin storage unverified' if dom_only else 'fixed-byte loopback snapshot; file:// policy was not tested')}


def save_details(path, payload):
    """Create a private report without following symlinks or replacing a path."""
    path = path.absolute()
    if '..' in path.parts:
        raise ValueError('--details requires a path without parent traversal')
    if os.open not in os.supports_dir_fd or not hasattr(os, 'O_NOFOLLOW'):
        raise ValueError('--details requires safe directory-relative file creation')
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open(path.anchor, flags)
    try:
        for name in path.parent.parts[1:]:
            child = os.open(name, flags, dir_fd=directory)
            os.close(directory)
            directory = child
        temporary = '.details-' + secrets.token_hex(16)
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                     0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as output:
                output.write(payload)
            os.link(temporary, path.name, src_dir_fd=directory, dst_dir_fd=directory,
                    follow_symlinks=False)
        finally:
            try:
                os.unlink(temporary, dir_fd=directory)
            except OSError as error:
                if sys.stderr is not None:
                    try:
                        print(f'warning: cannot remove {temporary}: errno {error.errno}', file=sys.stderr)
                    except (OSError, ValueError):
                        pass
    finally:
        os.close(directory)
    return str(path)


def browser_summary(browser):
    views = browser['views']
    locations = ('width', 'theme', 'ratio')
    checks = ('errors', 'page_errors', 'warnings')
    diagnostics = [
        {key: row[key] for key in (*locations, *checks) if key in locations or row[key]}
        for row in views if any(row[key] for key in checks)
    ]
    return {
        **{key: value for key, value in browser.items() if key != 'views'},
        'view_count': len(views),
        'diagnostics': diagnostics,
    }


def static_result(path, raw, profile, require_studio):
    """Check exactly the bytes identified by this receipt."""
    return {'path': str(path.resolve()), 'sha256': hashlib.sha256(raw).hexdigest(),
            'static_errors': static_check(raw.decode('utf-8'), profile, require_studio),
            'browser': 'not run', 'studio_behavior': 'not verified by marker check'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('html', type=Path)
    parser.add_argument('--profile', choices=('report','gallery'), default='report')
    studio = parser.add_mutually_exclusive_group()
    studio.add_argument('--require-feedback-studio', action='store_true')
    studio.add_argument('--allow-no-feedback-studio', action='store_true', help='explicitly approved studio omission or documented delivery fallback')
    parser.add_argument('--comparison-spec', type=Path, metavar='PATH',
                        help='check comparison tables against JSON column values and ranking directions')
    parser.add_argument('--browser', action='store_true')
    parser.add_argument('--dom-only', action='store_true', help='render known self-contained bytes without URL navigation; does not test origin storage or file delivery')
    parser.add_argument('--chromium', default='/usr/bin/chromium', help='existing Chromium executable')
    parser.add_argument('--evidence', type=Path)
    parser.add_argument('--details', type=Path, metavar='NEW_JSON',
                        help='with --browser, save full JSON to a new file and print a summary')
    parser.add_argument('--widths', nargs='+', type=int, default=[375,400,1056,1100,1206,1216,1440])
    args = parser.parse_args()
    if args.details is not None and not args.browser:
        parser.error('--details requires --browser')
    try:
        if args.details is not None and os.path.lexists(args.details):
            raise ValueError(f'--details destination already exists: {args.details}')
        raw = args.html.read_bytes()
        paths = (args.html.absolute(), args.html.resolve())
        explanation_root = (Path.home() / '.tigerkit' / 'artifacts' / 'explanations').resolve()
        explanation = any(
            path.is_relative_to(explanation_root)
            or ('.tigerkit', 'explanations') in zip(path.parts, path.parts[1:])
            or ('.tigerkit', 'artifacts', 'explanations') in zip(path.parts, path.parts[1:], path.parts[2:])
            for path in paths
        )
        require_studio = args.require_feedback_studio or (explanation and not args.allow_no_feedback_studio)
        result = static_result(args.html, raw, args.profile, require_studio)
        runtime = RUNTIME
        if args.comparison_spec:
            from check_comparison import load_spec, static_errors, browser_runtime
            expected = load_spec(args.comparison_spec)
            result['static_errors'].extend(static_errors(raw.decode('utf-8'), expected))
            runtime = browser_runtime(RUNTIME, expected)
        if args.browser:
            if args.evidence is None or any(w < 200 for w in args.widths):
                raise ValueError('--browser requires --evidence and widths >= 200')
            result['browser'] = browser_check(args.html, args.evidence, args.chromium, args.widths, args.dom_only, runtime)
            if args.comparison_spec:
                views = result['browser']['views']
                checked = {(v['width'], v['theme']) for v in views if v.get('comparison_theme') == v['theme']}
                if any((w, t) not in checked for w in args.widths for t in ('light', 'dark')):
                    raise RuntimeError('comparison colors could not be verified in both themes at every width')
        failure = bool(result['static_errors'])
        if isinstance(result['browser'], dict):
            failure |= bool(result['browser']['blocked_network']) or any(v['errors'] or v['page_errors'] for v in result['browser']['views'])
        payload = json.dumps(result, ensure_ascii=False, indent=2)
        if args.details is None:
            print(payload)
        else:
            details = save_details(args.details, payload + '\n')
            summary = {**result, 'browser': browser_summary(result['browser']), 'details': details}
            print(json.dumps(summary, ensure_ascii=False))
        return 1 if failure else 0
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(2,str(error)+'\n')


if __name__ == '__main__':
    raise SystemExit(main())
