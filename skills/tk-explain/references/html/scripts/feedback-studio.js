// Optional annotation UI. The reader owns navigation, theme, downloads and media.
(() => {
  'use strict';
  if (window.__feedbackStudio) return; // injected twice

  // === CONFIG ===
  const {PAGE_TITLE, root, controls, el, isArchify, readingPage, readingScroller,
         dockButton, dockIcon, updateTop} = window.__tkReader;
  const LIST_LABEL = document.getElementById('qa-data') ? '시트 자체에 대한 피드백' : '모은 피드백';
  const CONTEXT = __FS_CONTEXT__;
  const FILE = location.protocol === 'file:' ? decodeURIComponent(location.pathname) : location.href.split('#')[0];
  const VERSION = '__FS_PAGE_VERSION__';
  const STORE_KEY = 'page-feedback:' + JSON.stringify([FILE, VERSION]);
  try {
    for (let i = localStorage.length - 1; i >= 0; i--) {
      const key = localStorage.key(i);
      if (key === STORE_KEY) continue;
      if (key === 'page-feedback:' + FILE) { localStorage.removeItem(key); continue; }
      if (!key?.startsWith('page-feedback:[')) continue;
      try { const parts = JSON.parse(key.slice('page-feedback:'.length));
        if (Array.isArray(parts) && parts.length === 2 && parts[0] === FILE) localStorage.removeItem(key);
      } catch {}
    }
  } catch {}
  const MAC = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);

  // === STORE: localStorage may be blocked; the page keeps working for the current visit ===
  let items = [];
  try { items = JSON.parse(localStorage.getItem(STORE_KEY) || '[]'); } catch (e) { items = []; }
  if (!Array.isArray(items)) items = [];
  items = items.filter(x => x && typeof x.id_ === 'string' && typeof x.id === 'string' && typeof x.label === 'string' && typeof x.text === 'string');
  function persist() {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(items)); }
    catch (e) {
      if (!root.querySelector('.fs-storage-warning')) {
        const warning = el('p', 'fs-storage-warning');
        warning.textContent = '브라우저 저장소를 쓸 수 없어 새로고침하면 사라집니다. 먼저 복사해 두세요.';
        warning.setAttribute('role', 'status'); drawer.append(warning);
      }
    }
  }

  // === STYLE: own tokens; follows html[data-theme] (archify, TigerKit pages) and falls back to the OS preference ===
  const css = `
  .fs-root button:where(:not([data-tk-ui])){font:inherit;cursor:pointer;border-radius:8px;border:1px solid var(--fs-line-strong);background:var(--fs-bg);color:var(--fs-ink);padding:5px 10px}
  .fs-root button:where(:not([data-tk-ui])):hover{background:var(--fs-accent-bg);border-color:var(--fs-accent)}
  .fs-root button:focus-visible,.fs-root textarea:focus-visible{outline:2px solid var(--fs-accent);outline-offset:2px}
  .fs-root button.fs-primary:where(:not([data-tk-ui])){background:var(--fs-accent);border-color:var(--fs-accent);color:var(--fs-on-accent)}
  .fs-root button.fs-danger{color:var(--fs-danger)}
  .fs-drawer{position:fixed;right:var(--fs-right);bottom:64px;z-index:2147483000;box-sizing:border-box;width:min(440px,calc(100vw - var(--fs-left) - var(--fs-right)));max-height:min(70vh,640px);display:flex;flex-direction:column;overflow:auto;
    background:var(--fs-bg);border:1px solid var(--fs-line-strong);border-radius:12px;box-shadow:var(--fs-shadow)}
  .fs-drawer header,.fs-drawer footer{display:flex;gap:8px;align-items:center;padding:10px 12px;flex-wrap:wrap}
  .fs-drawer header{border-bottom:1px solid var(--fs-line)} .fs-drawer footer{border-top:1px solid var(--fs-line)}
  .fs-root :is(.fs-drawer,.fs-dialog) h2{font-size:14px;line-height:1.4;color:var(--fs-ink);margin:0;padding:0;border:0}
  .fs-drawer h2{flex:1}
  .fs-list{list-style:none;margin:0;padding:4px 12px;overflow:auto}
  .fs-item{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:8px;padding:8px 0;border-top:1px solid var(--fs-line)}
  .fs-item:first-child{border-top:0}
  .fs-item:focus{outline:2px solid var(--fs-accent);outline-offset:-2px;border-radius:4px;background:var(--fs-accent-bg)}
  .fs-item>input,.fs-item>button{align-self:start}
  .fs-root .fs-where{font-size:12px;color:var(--fs-accent);background:none;border:0;padding:0;text-align:left;text-decoration:underline;text-underline-offset:2px;overflow-wrap:anywhere}
  .fs-quote{font-size:12px;color:var(--fs-ink2);border-left:2px solid var(--fs-line-strong);padding-left:6px;margin:2px 0;overflow-wrap:anywhere}
  .fs-text{white-space:pre-wrap;word-break:break-word}
  .fs-empty{color:var(--fs-ink2);padding:12px 0}
  .fs-hint{font-size:12px;color:var(--fs-ink2)}
  .fs-storage-warning{font-size:12px;color:var(--fs-danger);margin:0;padding:8px 12px;border-top:1px solid var(--fs-line)}
  .fs-root :is(.fs-float,.fs-marker){position:fixed;box-shadow:var(--fs-shadow)}
  .fs-root .fs-float{z-index:2147483000;font-size:12px}
  .fs-root .fs-marker{display:grid;place-items:center;z-index:9;width:36px;height:36px;padding:0;color:var(--fs-accent);opacity:.5}
  .fs-root .fs-marker:is(:hover,:focus-visible,[data-pointer-near]){opacity:1}
  .fs-marker span{position:relative;width:16px;height:12px;border:1.5px solid currentColor;border-radius:4px}
  .fs-marker span::after{content:"";position:absolute;bottom:-4px;left:3px;width:5px;height:5px;border:solid currentColor;border-width:0 0 1.5px 1.5px;background:inherit;transform:skewY(-38deg);background-color:var(--fs-bg)}
  .fs-marker:hover span::after{background-color:var(--fs-accent-bg)}
  .fs-dialog{width:min(520px,calc(100vw - 32px));max-height:calc(100dvh - 32px);padding:0;border-radius:12px;border:1px solid var(--fs-line-strong);background:var(--fs-bg);color:var(--fs-ink);box-shadow:var(--fs-shadow)}
  .fs-dialog form{display:flex;flex-direction:column;gap:10px;padding:14px}
  .fs-dialog .fs-where-line{font-size:12px;color:var(--fs-ink2);margin:2px 0 0}
  .fs-dialog textarea{font:inherit;color:var(--fs-ink);background:var(--fs-bg);border:1px solid var(--fs-line);border-radius:8px;padding:8px;min-height:90px;resize:vertical}
  .fs-dialog footer{display:flex;gap:8px;justify-content:flex-end;align-items:center;flex-wrap:wrap}
  .fs-toast{position:fixed;left:50%;bottom:max(12px,env(safe-area-inset-bottom,0px));z-index:2147483001;box-sizing:border-box;display:flex;align-items:center;gap:8px;width:max-content;max-width:min(420px,calc(100vw - 2 * max(var(--fs-left),var(--fs-right))));background:var(--fs-bg);color:var(--fs-ink);padding:8px 14px;border:1px solid var(--fs-line-strong);border-radius:8px;box-shadow:var(--fs-shadow);opacity:0;translate:-50% 4px;transition:opacity 120ms,translate 120ms,filter 120ms;pointer-events:none}
  .fs-toast.fs-show{opacity:1;translate:-50% 0;transition-duration:150ms}
  .fs-toast.fs-show[data-pointer-near]{opacity:.35;filter:blur(1.5px)}
  .fs-toast-icon{display:grid;place-items:center;flex:none}
  .fs-toast[data-kind="success"] .fs-toast-icon{color:light-dark(#157344,#74d994)}
  .fs-toast[data-kind="warning"] .fs-toast-icon{color:light-dark(#875700,#f3bc53)}
  .fs-toast[data-kind="error"] .fs-toast-icon{color:var(--fs-danger)}
  .fs-actions{display:flex;flex-direction:column;gap:4px;align-self:start}
  .fs-chips{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}.fs-chip[aria-pressed="true"]{outline:2px solid var(--fs-accent)}
  .fs-count{position:absolute;right:-3px;top:-5px;display:inline-grid;place-items:center;box-sizing:border-box;min-width:18px;height:18px;padding:0 4px;background:#d92d20;color:#fff;border:1px solid var(--fs-bg);border-radius:12px;font-size:10px;font-weight:600;line-height:1;font-variant-numeric:tabular-nums}
  .fs-root .fs-reading-drawer{inset:auto var(--fs-right) 64px auto;margin:0;max-width:none;padding:0;color:var(--fs-ink)}
  /* Make room for centered toasts where they can share the drawer’s horizontal space. */
  @media screen and (max-width:1324px){.fs-reading-drawer{--fs-toast-lane:64px}}
  .fs-reading-drawer > header{display:grid;grid-template-columns:minmax(0,1fr) auto}
  .fs-reading-drawer .fs-close{min-width:44px;min-height:44px;justify-self:end}
  .fs-reading-drawer .fs-add-btn{justify-self:start}
  .fs-reading-drawer > header .fs-hint{white-space:nowrap}
  .fs-reading-drawer .fs-list{overscroll-behavior:contain}
  @media print{.fs-dialog::backdrop,.fs-sec-btn,.fs-toast{display:none!important}}
  @media (prefers-reduced-motion: reduce){.fs-toast,.fs-toast.fs-show{transition:none;translate:-50% 0}}`;
  const style = document.createElement('style'); style.textContent = css; document.head.append(style);
  const status = el('div', 'fs-toast');
  status.setAttribute('role', 'status');
  status.setAttribute('aria-atomic', 'true');
  root.append(status);
  const toastIcons = {
    success: 'M20 6 9 17l-5-5',
    warning: 'M12 3 2 21h20L12 3ZM12 9v5m0 3h.01',
    error: 'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM9 9l6 6m0-6-6 6',
  };
  let toastTimer, toastClearTimer;
  function toast(msg, kind = 'success') {
    const modal = document.activeElement?.closest('dialog:modal');
    const feedbackModal = modal && (root.contains(modal) || (modal.matches('dialog.ask-dialog') && isArchify()));
    if (feedbackModal && status.parentElement !== modal) {
      modal.append(status);
      modal.addEventListener('close', () => {
        if (status.parentElement === modal) root.prepend(status);
        schedulePosition();
      }, { once: true });
    }
    const icon = el('span', 'fs-toast-icon');
    icon.innerHTML = dockIcon(toastIcons[kind]);
    status.dataset.kind = kind;
    status.replaceChildren(icon, el('span', '', msg));
    status.classList.add('fs-show');
    schedulePosition();
    clearTimeout(toastTimer);
    clearTimeout(toastClearTimer);
    toastTimer = setTimeout(() => {
      status.classList.remove('fs-show');
      toastClearTimer = setTimeout(() => status.replaceChildren(), 120);
    }, 2200);
  }

  // === ANCHORS: where a feedback item points. archify: its panels. generic: nearest ancestor with an id ===
  const headText = (h) => { if (!h) return ''; const c = h.cloneNode(true); c.querySelectorAll('.fs-sec-btn,.ask-button').forEach((b) => b.remove()); return c.textContent.trim(); };
  function describe(node) {
    const start = node && node.nodeType === 1 ? node : node?.parentElement;
    if (!start) return { id: '', label: '페이지 전체' };
    const panel = start.closest('section.panel');
    if (panel) {
      if (panel.id === 'answer') return { id: 'answer', label: '결론' };
      const number = panel.querySelector('.panel-id')?.textContent.trim() || '';
      const title = panel.dataset.title || headText(panel.querySelector('h2')) || panel.id;
      return { id: panel.id, label: number ? `패널 ${number} 「${title}」` : `「${title}」` };
    }
    const anchor = start.closest('[data-feedback-anchor],section[id],article[id],figure[id],[id]:is(h1,h2,h3,h4)');
    if (!anchor) return { id: '', label: '페이지 전체' };
    const heading = anchor.matches('h1,h2,h3,h4') ? anchor : anchor.querySelector('h1,h2,h3,h4');
    const title = anchor.dataset.feedbackAnchor || headText(heading) || anchor.id;
    return { id: anchor.dataset.feedbackLocation || anchor.id || '', label: `「${title}」` };
  }

  const quoteText = text => (text || '').replace(/\s+/g, ' ').trim().slice(0, 400);
  function boundary(node, offset) {
    const element = node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement;
    const scope = element.closest('[id]') || document.body;
    const path = [];
    for (let current = node; current !== scope; current = current.parentNode) {
      path.unshift(Array.prototype.indexOf.call(current.parentNode.childNodes, current));
    }
    return { id: scope.id, path, offset };
  }
  function selectedRange() {
    const selection = getSelection();
    if (!selection?.rangeCount || selection.isCollapsed) return null;
    const range = selection.getRangeAt(0);
    if (!document.body.contains(range.commonAncestorContainer) || root.contains(range.startContainer) || root.contains(range.endContainer)) return null;
    const element = range.commonAncestorContainer.nodeType === Node.ELEMENT_NODE
      ? range.commonAncestorContainer : range.commonAncestorContainer.parentElement;
    if (element?.closest('[data-tk-own-quote]')) return null;
    return range;
  }
  function quoteAnchor(range) {
    return {
      view: range.startContainer.parentElement?.closest('[data-feedback-view]')?.dataset.feedbackView,
      start: boundary(range.startContainer, range.startOffset),
      end: boundary(range.endContainer, range.endOffset),
      sample: quoteText(range.toString()),
    };
  }
  function resolveQuote({ anchor }) {
    if (!anchor?.sample) return null;
    function resolve(point) {
      if (!Array.isArray(point?.path) || !Number.isInteger(point.offset) || point.offset < 0) return null;
      let node = point.id ? document.getElementById(point.id) : document.body;
      for (const index of point.path) {
        if (!Number.isInteger(index) || index < 0) return null;
        node = node?.childNodes[index];
      }
      if (!node || root.contains(node) || point.offset > (node.nodeType === Node.TEXT_NODE ? node.length : node.childNodes.length)) return null;
      return node;
    }
    const start = resolve(anchor.start), end = resolve(anchor.end);
    if (!start || !end) return null;
    const range = document.createRange();
    range.setStart(start, anchor.start.offset);
    range.setEnd(end, anchor.end.offset);
    return !range.collapsed && quoteText(range.toString()) === anchor.sample ? range : null;
  }

  // === FORMAT: one message for N items, ordered as collected ===
  function asMessage(sel) {
    const lines = [`페이지: 「${PAGE_TITLE}」`, `파일: ${FILE}`, `피드백 ${sel.length}건`];
    const procedure = isArchify() ? 'archify 원고 patch explainer → 재생성·검사' : '원고 수정 → 재생성·검사';
    lines.push(CONTEXT.owner ? `처리: ${CONTEXT.owner}의 feedback-studio 절차(${procedure})를 먼저 읽고 적용해 주세요.`
      : `처리: 원본 산출물의 담당 스킬을 먼저 확인하고 ${procedure} 절차를 따르세요.`);
    if (CONTEXT.source) lines.push(`원고: ${CONTEXT.source}`);
    lines.push('이미 등록한 아티팩트라면 같은 ID와 열람 링크를 유지해 기존 항목을 갱신해 주세요.');
    lines.push('생성된 HTML을 직접 편집하지 말고, 원고가 확인되지 않으면 먼저 해당 원고를 찾아 주세요.', '');
    sel.forEach((it, i) => {
      lines.push(`${i + 1}. 위치: ${it.label}${it.id ? ` (ID: ${it.id})` : ''}`);
      if (it.quote) lines.push(`   인용: 「${it.quote}」`);
      lines.push(`   피드백: ${it.text.replace(/\s*\n\s*/g, ' / ')}`);
    });
    lines.push('');
    lines.push(isArchify()
      ? '각 패널을 Archify 패널 교체(patch explainer)로 고치고, 패널 ID는 유지해 주세요. 지적한 표현이 다른 패널에도 있으면 함께 고쳐 주세요.'
      : '각 위치의 ID와 구조는 유지하고 지적한 부분을 고쳐 주세요. 같은 표현이 다른 곳에도 있으면 함께 고쳐 주세요.');
    return lines.join('\n');
  }
  async function copyText(s) {
    try { await navigator.clipboard.writeText(s); return true; }
    catch (e) {
      const selectionHost = readingPage && drawer.open ? drawer : root;
      const focused = document.activeElement;
      const t = document.createElement('textarea'); t.value = s;
      if (selectionHost === drawer) t.style.cssText = 'position:fixed;opacity:0';
      selectionHost.append(t); t.select();
      let ok = false; try { ok = document.execCommand('copy'); } catch (_) { ok = false; }
      t.remove();
      if (selectionHost === drawer) focused?.focus({preventScroll: true});
      return ok;
    }
  }

  // === TRAY: floating counter + drawer with select / jump / delete / copy / clear ===
  const trayBtn = controls.querySelector('.fs-tray-btn') || el('button', 'fs-tray-btn fs-primary'); trayBtn.type = 'button'; trayBtn.setAttribute('aria-expanded', 'false');
  trayBtn.hidden = true;
  const drawer = el(readingPage ? 'dialog' : 'section', 'fs-drawer'); drawer.hidden = true; drawer.setAttribute('aria-label', LIST_LABEL);
  drawer.innerHTML = '<header><h2></h2><label class="fs-hint"><input type="checkbox" class="fs-all" checked> 전체 선택</label></header><ul class="fs-list"></ul><footer><button type="button" class="fs-danger fs-clear">모두 지우기</button><span style="flex:1"></span><button type="button" class="fs-primary fs-copy">선택한 피드백 복사</button></footer><p class="fs-hint" style="margin:0;padding:0 12px 10px">페이지에서 모은 피드백을 한 번에 복사해 에이전트에게 붙여 넣으세요. 이 목록은 이 브라우저에만 저장됩니다. 보내려면 복사해서 전달해 주세요.</p>';
  const list = drawer.querySelector('.fs-list');
  const markers = el('div', 'fs-markers');
  controls.append(trayBtn); root.append(markers, drawer, controls);
  const closeButton = dockButton('닫기', 'M18 6 6 18M6 6l12 12');
  closeButton.classList.add('fs-close');
  let drawerOpener = trayBtn;
  function closeDrawer() {
    setDrawer(false);
    (drawerOpener.isConnected ? drawerOpener : trayBtn).focus({ preventScroll: true });
  }
  const badge = el('span', 'fs-count');
  function pageFeedbackButton(open) {
    const button = el('button', 'fs-add-btn', '전역 피드백 추가');
    button.type = 'button';
    button.dataset.tkUi = 'button';
    button.addEventListener('click', () => {
      if (readingPage) button.focus({preventScroll: true});
      open({ id: '', label: '페이지 전체' });
    });
    return button;
  }
  function wireFeedbackControls(open) {
    drawer.classList.add('fs-reading-drawer');
    drawer.id = 'fs-feedback-drawer';
    trayBtn.setAttribute('aria-controls', drawer.id);
    trayBtn.setAttribute('aria-haspopup', 'dialog');
    trayBtn.title = '피드백';
    trayBtn.dataset.tkUi = 'button';
    trayBtn.dataset.tkVariant = 'icon primary';
    trayBtn.dataset.tkFloating = '';
    badge.setAttribute('aria-hidden', 'true');
    trayBtn.innerHTML = dockIcon('M21 11.5a8.4 8.4 0 0 1-9 8.5 10 10 0 0 1-3.3-.5L4 21l1.6-4A8 8 0 0 1 3 11.5 8.4 8.4 0 0 1 12 3a8.4 8.4 0 0 1 9 8.5Z');
    trayBtn.append(badge);
    closeButton.type = 'button';
    closeButton.setAttribute('autofocus', '');
    closeButton.addEventListener('click', closeDrawer);
    drawer.addEventListener('cancel', event => { event.preventDefault(); closeDrawer(); });
    trayBtn.addEventListener('click', () => {
      trayBtn.focus({preventScroll: true});
      if (drawer.open) {
        setDrawer(false);
        trayBtn.focus({ preventScroll: true });
      } else if (items.length) setDrawer(true);
      else open({ id: '', label: '페이지 전체' });
    });
    drawer.querySelector('h2').after(closeButton, pageFeedbackButton(open));
  }
  function positionControls() {
    const dockClearance = innerHeight - controls.getBoundingClientRect().top + 8;
    const toastLane = parseInt(getComputedStyle(drawer).getPropertyValue('--fs-toast-lane'), 10) || 0;
    const drawerBottom = dockClearance + toastLane;
    drawer.style.bottom = `${drawerBottom}px`;
    drawer.style.maxHeight = `min(70vh,640px,${Math.max(0, innerHeight - drawerBottom - 64)}px)`;
    const modalTop = status.parentElement.matches('dialog:modal') ? status.parentElement.getBoundingClientRect().top : 0;
    const toastBottom = modalTop > status.offsetHeight + 20 ? innerHeight - modalTop + 8 : dockClearance;
    status.style.bottom = toastBottom + 'px';
  }
  let positionFrame;
  function schedulePosition() {
    cancelAnimationFrame(positionFrame);
    positionFrame = requestAnimationFrame(() => { positionControls(); positionQuotes(); });
  }
  addEventListener('resize', schedulePosition);
  addEventListener('scroll', scheduleQuotes, true);
  document.addEventListener('toggle', event => {
    if (event.target instanceof HTMLDetailsElement) scheduleQuotes();
  }, true);
  addEventListener('load', scheduleQuotes, true);
  window.visualViewport?.addEventListener('resize', schedulePosition);
  if (typeof ResizeObserver !== 'undefined') {
    const observer = new ResizeObserver(schedulePosition);
    observer.observe(controls);
    const shell = document.querySelector('.ht-doc-controls');
    if (shell) observer.observe(shell);
    new ResizeObserver(scheduleQuotes).observe(document.body);
  }
  document.fonts?.ready.then(scheduleQuotes);
  function setDrawer(open, opener = trayBtn) {
    if (readingPage && !open && drawer.open) drawer.close();
    drawer.hidden = !open;
    trayBtn.setAttribute('aria-expanded', String(open));
    if (open) {
      drawerOpener = opener;
      if (readingPage && !drawer.open) drawer.show();
    }
    updateTop();
    schedulePosition();
  }
  if (!readingPage) trayBtn.addEventListener('click', () => setDrawer(drawer.hidden));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !e.isComposing && e.keyCode !== 229 && !drawer.hidden && !document.querySelector('dialog:modal')) {
      closeDrawer();
    }
  });

  const itemRows = new Map();
  const pinnedQuotes = [];
  let floatingQuote;
  let pointer;
  let proximityFrame;
  function updateProximity() {
    function near(element, distance) {
      if (!pointer) return false;
      const box = element.getBoundingClientRect();
      const dx = Math.max(box.left - pointer.clientX, pointer.clientX - box.right, 0);
      const dy = Math.max(box.top - pointer.clientY, pointer.clientY - box.bottom, 0);
      return dx * dx + dy * dy <= distance * distance;
    }
    status.toggleAttribute('data-pointer-near', status.classList.contains('fs-show') && near(status, 24));
    for (const { button } of pinnedQuotes) {
      button.toggleAttribute('data-pointer-near', button.style.visibility !== 'hidden' && near(button, 40));
    }
  }
  function scheduleProximity(event) {
    pointer = event.type === 'pointermove' && event.pointerType === 'mouse' ? event : null;
    cancelAnimationFrame(proximityFrame);
    proximityFrame = requestAnimationFrame(updateProximity);
  }
  document.addEventListener('pointermove', scheduleProximity, { passive: true });
  document.documentElement.addEventListener('pointerleave', scheduleProximity, { passive: true });
  addEventListener('blur', scheduleProximity);
  let quoteFrame;
  function scheduleQuotes() {
    cancelAnimationFrame(quoteFrame);
    quoteFrame = requestAnimationFrame(positionQuotes);
  }
  function positionQuotes() {
    if (!floatingQuote && !pinnedQuotes.length) { updateProximity(); return; }
    const bounds = [];
    if (floatingQuote && !floatingQuote.button.hidden) {
      placeQuote(floatingQuote.button, floatingQuote.range, bounds, true);
    }
    for (const { button, range } of pinnedQuotes) placeQuote(button, range, bounds);
    updateProximity();
  }
  function* quoteFragments(range) {
    const walker = document.createTreeWalker(range.commonAncestorContainer, NodeFilter.SHOW_TEXT);
    const fragment = document.createRange();
    let node = range.startContainer.nodeType === Node.TEXT_NODE ? range.startContainer : walker.nextNode();
    for (; node; node = walker.nextNode()) {
      walker.currentNode = node;
      if (range.comparePoint(node, 0) > 0) break;
      if (!range.intersectsNode(node)) continue;
      fragment.setStart(node, node === range.startContainer ? range.startOffset : 0);
      fragment.setEnd(node, node === range.endContainer ? range.endOffset : node.length);
      if (!fragment.collapsed) yield fragment;
    }
  }
  function* overflowAncestors(node) {
    for (let parent = node.parentElement; parent && parent !== document.documentElement; parent = parent.parentElement) {
      const { display, overflowX, overflowY } = getComputedStyle(parent);
      if (display === 'inline' || display === 'contents' || (overflowX === 'visible' && overflowY === 'visible')) continue;
      if (parent === document.body && getComputedStyle(document.documentElement).overflow === 'visible') break;
      yield { parent, overflowX, overflowY };
    }
  }
  function scrollport(parent) {
    const box = parent.getBoundingClientRect();
    // The border box includes ancestor scaling, while client metrics are in layout pixels.
    // shortcut: axis-aligned positive scaling only, use transformed clip geometry if rotation or reflection is needed.
    const scaleX = parent.offsetWidth ? box.width / parent.offsetWidth : 1;
    const scaleY = parent.offsetHeight ? box.height / parent.offsetHeight : 1;
    const left = box.left + parent.clientLeft * scaleX;
    const top = box.top + parent.clientTop * scaleY;
    return { left, top, right: left + parent.clientWidth * scaleX, bottom: top + parent.clientHeight * scaleY, scaleX, scaleY };
  }
  function visibleQuoteRect(range) {
    let visible;
    for (const fragment of quoteFragments(range)) {
      // Text within one quote can belong to different scroll containers.
      let left = 0, top = 0, right = innerWidth, bottom = innerHeight;
      for (const { parent, overflowX, overflowY } of overflowAncestors(fragment.startContainer)) {
        const port = scrollport(parent);
        if (overflowX !== 'visible') {
          left = Math.max(left, port.left);
          right = Math.min(right, port.right);
        }
        if (overflowY !== 'visible') {
          top = Math.max(top, port.top);
          bottom = Math.min(bottom, port.bottom);
        }
      }
      for (const rect of fragment.getClientRects()) {
        const x = Math.max(left, rect.left), y = Math.max(top, rect.top);
        const width = Math.min(right, rect.right) - x;
        const end = Math.min(bottom, rect.bottom);
        if (width <= 0 || end <= y) continue;
        if (!visible) visible = { left: x, top: y, width, bottom: end };
        else visible.bottom = Math.max(visible.bottom, end);
      }
    }
    return visible;
  }
  function placeQuote(button, range, bounds, preferBelow = false) {
    const rect = visibleQuoteRect(range);
    const width = button.offsetWidth, height = button.offsetHeight;
    const right = innerWidth - width - 4;
    if (!rect || right < 4) { button.style.visibility = 'hidden'; return; }
    let left = Math.max(4, Math.min(right, rect.left + (rect.width - width) / 2));
    // Mobile shows its own selection menu above the text, so the selection button goes below.
    // ponytail: fixed gap for touch selection handles; measure if a platform draws taller ones.
    const below = rect.bottom + (preferBelow && matchMedia('(pointer: coarse)').matches ? 28 : 4);
    const above = rect.top - height - 4;
    const bottom = readingPage && readingScroller() === document.body
      ? document.body.getBoundingClientRect().bottom : readingPage ? controls.getBoundingClientRect().bottom : innerHeight;
    let top = preferBelow ? (below + height <= bottom || above < 4 ? below : above) : (above < 4 ? below : above);
    const overlaps = () => bounds.some(box => left < box.right + 4 && left + width + 4 > box.left && top < box.bottom + 4 && top + height + 4 > box.top);
    while (top + height <= bottom && overlaps()) {
      left += width + 4;
      if (left > right) { left = 4; top = Math.max(below, top + height + 4); }
    }
    if (top + height > bottom) { button.style.visibility = 'hidden'; return; }
    button.style.left = `${left}px`;
    button.style.top = `${top}px`;
    button.style.visibility = '';
    bounds.push({ left, top, right: left + width, bottom: top + height });
  }
  function nearestScroll(start, end, min, max) {
    if (start < min && end > max) return 0;
    if (start < min) return Math.max(start - min, end - max);
    if (end > max) return Math.min(start - min, end - max);
    return 0;
  }
  function scrollQuote(range) {
    const firstLine = fragment => Array.from(fragment.getClientRects()).find(rect => rect.width && rect.height);
    const scrollable = overflow => overflow !== 'visible' && overflow !== 'clip';
    for (const fragment of quoteFragments(range)) {
      let rect = firstLine(fragment);
      if (!rect) continue;
      for (const { parent, overflowX, overflowY } of overflowAncestors(fragment.startContainer)) {
        const port = scrollport(parent);
        const left = scrollable(overflowX) && parent.scrollWidth > parent.clientWidth
          ? nearestScroll(rect.left, rect.right, port.left, port.right) / port.scaleX : 0;
        const top = scrollable(overflowY) && parent.scrollHeight > parent.clientHeight
          ? nearestScroll(rect.top, rect.bottom, port.top, port.bottom) / port.scaleY : 0;
        if (left || top) {
          parent.scrollBy({ left, top, behavior: 'instant' });
          rect = firstLine(fragment);
        }
      }
      const left = nearestScroll(rect.left, rect.right, 0, innerWidth);
      const top = nearestScroll(rect.top, rect.bottom, 0, innerHeight);
      if (left || top) window.scrollBy({ left, top, behavior: 'instant' });
      return true;
    }
    return false;
  }
  function jumpTo(it, range) {
    // Interactive pages may need to restore a different view before scrolling.
    if (it.id && !document.dispatchEvent(new CustomEvent('tk-feedback-jump', {
      detail: { id: it.id, view: it.anchor?.view,
        startId: it.anchor?.start?.id, endId: it.anchor?.end?.id }, cancelable: true
    }))) {
      // The owner may have replaced the original text nodes while restoring the view.
      const restored = resolveQuote(it);
      if (restored) scrollQuote(restored);
      scheduleQuotes();
      return;
    }
    const node = range?.startContainer;
    const target = node?.nodeType === Node.ELEMENT_NODE ? node : node?.parentElement || document.getElementById(it.id);
    const disclosure = target?.closest('details:not([open])');
    if (disclosure) disclosure.open = true;
    if ((!range || !scrollQuote(range)) && it.id) {
      document.getElementById(it.id)?.scrollIntoView({ behavior: 'instant', block: 'center', inline: 'nearest' });
    }
    scheduleQuotes();
  }
  function addMarker(it, range, index) {
    const button = el('button', 'fs-marker'); button.type = 'button';
    button.setAttribute('aria-label', `피드백 ${index + 1} 열기 · ${it.label} · ${it.quote}`);
    button.append(el('span'));
    button.title = '인용 피드백 열기';
    button.addEventListener('click', () => {
      jumpTo(it, range);
      setDrawer(true, readingPage ? button : trayBtn);
      const row = itemRows.get(it);
      row.focus({ preventScroll: true });
      row.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    });
    markers.append(button);
    pinnedQuotes.push({ button, range });
  }

  function refreshMarkers() {
    markers.replaceChildren();
    pinnedQuotes.length = 0;
    items.forEach((it, index) => {
      const range = resolveQuote(it);
      if (range) addMarker(it, range, index);
    });
    scheduleQuotes();
  }
  document.addEventListener('tk-feedback-view', refreshMarkers);

  let hadItems = items.length > 0;
  function render() {
    const emptied = hadItems && !items.length;
    const restoreFocus = emptied && (document.activeElement === trayBtn || drawer.contains(document.activeElement));
    if (!items.length && !readingPage) setDrawer(false);
    trayBtn.hidden = !readingPage && !items.length;
    if (restoreFocus) {
      const target = readingPage ? drawer.querySelector('.fs-add-btn') : document.querySelector('main') || document.body;
      if (!target.hasAttribute('tabindex')) {
        target.setAttribute('tabindex', '-1');
        target.addEventListener('blur', () => target.removeAttribute('tabindex'), { once: true });
      }
      target.focus({ preventScroll: true });
    }
    if (emptied) toast('피드백을 모두 지웠습니다.');
    hadItems = items.length > 0;
    if (readingPage) {
      trayBtn.setAttribute('aria-label', items.length ? `피드백 ${items.length}건` : '피드백');
      badge.textContent = items.length;
      badge.hidden = !items.length;
    } else trayBtn.textContent = items.length ? `피드백 ${items.length}건` : '피드백 0건';
    drawer.querySelector('h2').textContent = `${LIST_LABEL} ${items.length}건`;
    list.replaceChildren();
    itemRows.clear();
    refreshMarkers();
    if (!items.length) list.append(el('li', 'fs-empty', '아직 담은 피드백이 없습니다.'));
    items.forEach((it, index) => {
      const li = el('li', 'fs-item');
      li.tabIndex = -1;
      itemRows.set(it, li);
      const cb = document.createElement('input'); cb.type = 'checkbox'; cb.checked = it.checked !== false; cb.setAttribute('aria-label', it.label + ' 선택');
      cb.addEventListener('change', () => { it.checked = cb.checked; persist(); syncAll(); });
      const body = el('div');
      const where = el('button', 'fs-where', it.label + (it.id ? ` · ${it.id}` : '')); where.type = 'button'; where.title = '이 위치로 이동';
      where.addEventListener('click', () => { setDrawer(false); trayBtn.focus({ preventScroll: true }); jumpTo(it, resolveQuote(it)); });
      body.append(where);
      if (it.quote) body.append(el('div', 'fs-quote', it.quote));
      body.append(el('div', 'fs-text', it.text));
      const del = el('button', 'fs-danger', '삭제'); del.type = 'button';
      del.addEventListener('click', () => {
        items = items.filter((x) => x.id_ !== it.id_); persist(); render();
        if (readingPage && items.length) list.children[Math.min(index, items.length - 1)]?.querySelector('.fs-danger').focus({preventScroll: true});
      });
      const actions = el('div', 'fs-actions');
      const edit = el('button', 'fs-edit', '수정'); edit.type = 'button';
      edit.setAttribute('aria-label', it.label + ' 피드백 수정');
      edit.addEventListener('click', () => window.TigerKitFeedback.edit({host:body, textElement:body.querySelector('.fs-text'),
        trigger:edit, item:it, commit:() => {
          persist(); render();
          if (readingPage) itemRows.get(it)?.querySelector('.fs-edit').focus({preventScroll: true});
          toast('피드백을 수정했습니다.');
        }, notify:msg => toast(msg, 'warning')}));
      const copy = el('button', 'fs-copy-one', '복사'); copy.type = 'button';
      copy.setAttribute('aria-label', it.label + ' 피드백 복사');
      copy.addEventListener('click', () => copyFeedback([it]));
      actions.append(edit, copy, del); li.append(cb, body, actions); list.append(li);
    });
    syncAll();
    schedulePosition();
  }
  function syncAll() { drawer.querySelector('.fs-all').checked = items.length > 0 && items.every((x) => x.checked !== false); }
  drawer.querySelector('.fs-all').addEventListener('change', (e) => { items.forEach((x) => { x.checked = e.target.checked; }); persist(); render(); });
  drawer.querySelector('.fs-clear').addEventListener('click', () => {
    if (!items.length) return;
    if (!confirm(`모은 피드백 ${items.length}건을 모두 지울까요? 되돌릴 수 없습니다.`)) return;
    items = []; persist(); render();
  });
  async function copyFeedback(sel) {
    if (!sel.length) { toast('복사할 피드백을 선택하세요.', 'warning'); return; }
    if (await copyText(asMessage(sel))) toast(`피드백 ${sel.length}건을 복사했습니다.`);
    else toast('복사하지 못했습니다. 브라우저 권한을 확인하세요.', 'error');
  }
  drawer.querySelector('.fs-copy').addEventListener('click', () => copyFeedback(items.filter((x) => x.checked !== false)));
  function add(where, quote, text, anchor) {
    text = (text || '').trim();
    if (!text) { toast('피드백 내용을 입력하세요.', 'warning'); return false; }
    items.push({ id_: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), id: where.id, label: where.label,
                 quote: quoteText(quote), anchor, text, checked: true, created_at: new Date().toISOString() });
    persist(); render(); toast(`피드백을 담았습니다. 지금 ${items.length}건입니다.`);
    return true;
  }

  const bindSubmitKey = window.TigerKitFeedback.bindSubmitKey;
  const CHIPS = ['이 부분이 이해되지 않습니다', '더 자세히 설명해 주세요', '예시를 들어 주세요', '근거가 무엇인가요?'];
  function bindChip(chip, area) {
    chip.addEventListener('click', () => {
      const lines = area.value.split('\n').filter(x => x.trim()), text = chip.textContent;
      const on = !lines.includes(text);
      area.value = (on ? [...lines, text] : lines.filter(x => x !== text)).join('\n');
      chip.setAttribute('aria-pressed', String(on)); area.focus();
    });
  }

  // === DIALOG (generic mode): quote + textarea, adds to the tray ===
  function makeDialog() {
    const d = document.createElement('dialog'); d.className = 'fs-dialog';
    d.setAttribute('aria-label', '피드백 담기');
    d.innerHTML = `<form method="dialog"><div><h2>피드백 담기</h2><p class="fs-where-line"></p></div><blockquote class="fs-quote" hidden></blockquote><div class="fs-chips" role="group" aria-label="추천 피드백"></div><textarea aria-label="피드백" placeholder="무엇이 어색하거나 틀렸는지, 어떻게 바꾸면 좋을지 적어 주세요."></textarea><footer><span class="fs-hint">${MAC ? '⌘↵' : 'Ctrl+↵'} 목록에 담기</span><span style="flex:1"></span><button type="button" class="fs-cancel" data-tk-ui="button">취소</button><button type="submit" class="fs-primary" data-tk-ui="button" data-tk-variant="primary">목록에 담기</button></footer></form>`;
    root.append(d);
    let ctx = null;
    const area = d.querySelector('textarea');
    CHIPS.forEach(text => { const chip = el('button', 'fs-chip', text); chip.type = 'button';
      chip.setAttribute('aria-pressed', 'false'); bindChip(chip, area); d.querySelector('.fs-chips').append(chip); });
    const submit = () => { if (ctx && add(ctx.where, ctx.quote, area.value, ctx.anchor)) d.close(); };
    d.querySelector('form').addEventListener('submit', (e) => { e.preventDefault(); submit(); });
    d.querySelector('.fs-cancel').addEventListener('click', () => d.close());
    bindSubmitKey(area, submit);
    return (where, quote, anchor) => {
      ctx = { where, quote, anchor };
      d.querySelector('.fs-where-line').textContent = where.label + (where.id ? ` · ${where.id}` : '');
      const q = d.querySelector('.fs-quote'); q.hidden = !quote; q.textContent = quote || '';
      d.querySelectorAll('.fs-chip').forEach(x => x.setAttribute('aria-pressed', 'false'));
      area.value = ''; d.showModal(); area.focus();
    };
  }

  // === ARCHIFY: add "목록에 담기" to archify's Ask dialog and remember which panel opened it ===
  function wireArchify() {
    const dialog = document.querySelector('dialog.ask-dialog');
    const footer = dialog.querySelector('footer');
    const area = dialog.querySelector('textarea');
    let panel = null;
    let anchor;
    // capture phase: runs before archify's own click handlers open the dialog
    document.addEventListener('click', (e) => {
      const ask = e.target.closest?.('.ask-button');
      if (ask) { panel = ask.closest('section.panel'); anchor = undefined; }
      if (e.target.closest?.('.ask-floating')) {
        const range = selectedRange();
        const node = range?.commonAncestorContainer;
        const element = node?.nodeType === Node.ELEMENT_NODE ? node : node?.parentElement;
        panel = element?.closest('section.panel');
        anchor = range && quoteAnchor(range);
      }
    }, true);
    dialog.querySelectorAll('[data-chip]').forEach((chip, i) => { if (CHIPS[i]) chip.textContent = CHIPS[i]; });
    area.placeholder = '무엇이 어색하거나 틀렸는지, 어떻게 바꾸면 좋을지 적어 주세요.';
    const title = dialog.querySelector('#ask-title'); if (title) title.textContent = '피드백 담기';
    dialog.querySelectorAll('[data-ask-cancel]').forEach(button => button.setAttribute('aria-label', '취소'));
    dialog.querySelector('.ask-chips')?.setAttribute('aria-label', '추천 피드백');
    footer.querySelectorAll('[data-ask-cancel]').forEach(button => button.textContent = '취소');
    const submit = footer.querySelector('button[type="submit"]');
    const addBtn = el('button', submit?.className || 'fs-primary', '목록에 담기'); addBtn.type = 'button';
    if (submit) { submit.before(addBtn); submit.hidden = true; submit.style.display = 'none'; } else footer.append(addBtn);
    dialog.querySelector('form')?.addEventListener('submit', event => { event.preventDefault(); event.stopImmediatePropagation(); collect(); }, true);
    const collect = () => {
      const quote = dialog.querySelector('blockquote:not([hidden])')?.textContent || '';
      if (add(describe(panel || document.getElementById('answer')), quote, area.value, quote ? anchor : undefined)) dialog.close();
    };
    addBtn.addEventListener('click', collect);
    // on this page ⌘/Ctrl+Enter collects into the list instead of copying a single question
    bindSubmitKey(area, collect);
    const kbd = dialog.querySelector('button[type="submit"] kbd'); if (kbd) kbd.remove();
    const note = dialog.querySelector('.ask-note');
    if (note) note.textContent = `${MAC ? '⌘↵' : 'Ctrl+↵'}로 목록에 담고, 오른쪽 아래에서 여러 건을 한 번에 복사합니다. `;
  }

  // === GENERIC: drag-to-quote and one keyboard-accessible page feedback entry ===
  function wireGeneric(open) {
    if (!readingPage) controls.prepend(pageFeedbackButton(open));
    document.addEventListener('click', event => {
      const trigger = event.target.closest?.('button[data-tk-feedback-target]');
      if (!trigger) return;
      const target = document.getElementById(trigger.dataset.tkFeedbackTarget);
      if (target && target.matches('[data-feedback-anchor],section[id],article[id],figure[id]')) {
        open(describe(target));
      }
    });
    document.querySelectorAll('h1,h2,h3,h4').forEach((heading, index) => {
      if (root.contains(heading) || heading.closest('[data-feedback-anchor],section[id],article[id]')) return;
      if (!heading.id) {
        let id = `feedback-heading-${index + 1}`;
        while (document.getElementById(id)) id += '-next';
        heading.id = id;
      }
      heading.dataset.feedbackAnchor = headText(heading);
    });
    const floating = el('button', 'fs-float', '피드백'); floating.type = 'button'; floating.hidden = true; root.append(floating);
    let quote;
    document.addEventListener('selectionchange', () => {
      const range = selectedRange();
      quote = quoteText(getSelection()?.toString());
      floating.hidden = !range || quote.length < 2 || !!document.querySelector('dialog:modal');
      floatingQuote = floating.hidden ? null : { button: floating, range: range.cloneRange() };
      scheduleQuotes();
    });
    floating.addEventListener('mousedown', (e) => e.preventDefault()); // keep the selection
    floating.addEventListener('click', () => {
      if (!floatingQuote) return;
      const { range } = floatingQuote;
      floating.hidden = true;
      floatingQuote = null;
      const start = range.startContainer;
      const element = start.nodeType === Node.ELEMENT_NODE ? start : start.parentElement;
      const location = element?.closest('[data-feedback-location]');
      open(describe(location || range.commonAncestorContainer), quote, quoteAnchor(range));
      scheduleQuotes();
    });
  }

  // === INIT: archify builds its Ask dialog in its own script; wait briefly for it before choosing a mode ===
  function start() {
    let tries = 0;
    const pick = () => {
      const archify = isArchify();
      if (!archify && document.querySelector('section.panel .panel-head') && tries++ < 20) { setTimeout(pick, 100); return; }
      const open = !archify || readingPage ? makeDialog() : null;
      if (readingPage) wireFeedbackControls(open);
      window.__feedbackStudio.mode = archify ? 'archify' : 'generic';
      if (archify) wireArchify();
      else wireGeneric(open);
      render();
    };
    pick();
  }
  window.__feedbackStudio = { mode: 'pending', asMessage, describe, get items() { return items; } }; // for automated checks
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
