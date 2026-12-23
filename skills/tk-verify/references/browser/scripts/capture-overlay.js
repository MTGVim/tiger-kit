// Inject only for selected tutorial capture. Remove before assertion screenshots.
(() => {
  if (window.__tigerkitCapture) return;
  const host = document.createElement('div');
  host.setAttribute('aria-hidden', 'true');
  host.style.cssText = 'all:initial;display:block;position:fixed;inset:0;pointer-events:none;z-index:2147483647';
  const root = host.attachShadow({ mode: 'closed' });
  document.documentElement.append(host);
  // PR 비교 틀(pr-motion.mjs)의 iframe 안이면 클릭 수와 키 표시는 바깥 틀이 그립니다.
  let stage = null;
  try { if (window.parent !== window) stage = window.parent.__tigerkitStage; } catch { /* 다른 출처의 부모는 읽을 수 없습니다. */ }
  const sheet = new CSSStyleSheet(); // 페이지 CSP의 style-src에 막히지 않습니다.
  sheet.replaceSync(`
    :host,*{pointer-events:none!important;box-sizing:border-box}
    .cursor,.ring,.dock,.highlight,.pulse{position:fixed}
    .cursor{width:28px;height:28px;left:-40px;top:-40px;transform:translate(-4px,-2px)}
    .cursor svg{display:block;transform-origin:17% 8%;filter:drop-shadow(0 2px 2px #0006)}
    .ring{border-radius:50%;opacity:0;animation:tk-ring .62s cubic-bezier(.1,.7,.3,1) forwards}
    .ring.dot{width:40px;height:40px;background:#ff6a0099}
    .ring.near{width:66px;height:66px;border:4px solid #ff6a00}
    .ring.far{width:96px;height:96px;border:2px solid #ff6a00;animation-delay:.11s}
    .pulse{border-radius:8px;animation:tk-pulse .32s ease-out forwards}
    .dock{display:flex;flex-direction:column;gap:6px;max-width:calc(100vw - 16px)}
    .keys{display:flex;gap:5px;padding:6px 8px;border-radius:12px;background:#111a;
      overflow:hidden;animation:tk-key 1.8s ease-out forwards}
    .cap{display:inline-flex;align-items:center;justify-content:center;min-width:36px;
      height:38px;padding:0 10px;flex-shrink:0;font:600 19px/1 sans-serif;color:#1f2330;
      background:linear-gradient(#fff,#e9ebf0);border:1px solid #b9bdc8;
      border-bottom-width:4px;border-radius:8px;box-shadow:0 3px 8px #0004}
    .count{align-self:center;color:white;font:700 18px/1 sans-serif}
    .highlight{border:3px solid #ff2488;border-radius:10px;box-shadow:0 0 0 4px #ff248830}
    @keyframes tk-ring{from{transform:translate(-50%,-50%) scale(.2);opacity:1}
      to{transform:translate(-50%,-50%) scale(1);opacity:0}}
    @keyframes tk-pulse{from{box-shadow:0 0 0 6px #ff6a00aa}to{box-shadow:0 0 0 2px #ff6a0000}}
    @keyframes tk-key{0%{opacity:0;transform:translateY(8px)}12%,75%{opacity:1}
      100%{opacity:0;transform:translateY(-24px)}}`);
  root.adoptedStyleSheets = [sheet];
  const make = (className, parent = root) => {
    const el = document.createElement('div'); el.className = className; parent.append(el); return el;
  };
  const cursor = make('cursor');
  cursor.innerHTML = '<svg width="28" height="28" viewBox="0 0 24 24"><path d="M4 2l15 11-6.5 1 3.8 7.2-2.6 1.4-3.8-7.3L5 20z" fill="#111" stroke="white" stroke-width="1.5"/></svg>';
  const dock = make('dock');
  const events = new AbortController(), timers = new Set(), highlights = new Set();
  let x = innerWidth / 2, y = innerHeight / 2, last = null;
  const later = (fn, ms) => {
    const id = setTimeout(() => { timers.delete(id); fn(); }, ms); timers.add(id); return id;
  };
  const position = () => {
    const w = dock.offsetWidth, h = dock.offsetHeight;
    dock.style.left = Math.max(8, Math.min(innerWidth - w - 8, x + 28 + w > innerWidth - 8 ? x - w - 16 : x + 28)) + 'px';
    dock.style.top = Math.max(8, Math.min(innerHeight - h - 8, y + 24 + h > innerHeight - 8 ? y - h - 16 : y + 24)) + 'px';
  };
  const secret = target => Boolean(target?.tagName?.includes('-') || target?.closest?.(
    'input[type="password"],[autocomplete~="current-password"],[autocomplete~="new-password"],'
    + '[autocomplete~="one-time-code"],[autocomplete~="cc-number"],[autocomplete~="cc-csc"],[data-tigerkit-sensitive]'));
  // iframe이나 shadow root처럼 실제 입력칸을 확인할 수 없으면 null을 돌려주고 글자를 가립니다.
  const field = () => {
    const el = document.activeElement;
    return el?.matches('input,textarea') || el?.isContentEditable ? el : null;
  };
  const names = { ArrowRight: '→', ArrowLeft: '←', ArrowUp: '↑', ArrowDown: '↓',
    Enter: 'Enter', Escape: 'Esc', Tab: 'Tab', Backspace: '⌫', ' ': 'Space' };
  const show = (text, target, character) => {
    // Mask before constructing DOM, grouping state or labels; retain no secret key value.
    const label = !target || secret(target) ? '●' : text;
    if (target?.getBoundingClientRect && target !== document.body && target !== document.documentElement) {
      const r = target.getBoundingClientRect(), pulse = make('pulse');
      Object.assign(pulse.style, { left: r.left + 'px', top: r.top + 'px', width: r.width + 'px', height: r.height + 'px' });
      later(() => pulse.remove(), 340);
    }
    if (stage) return stage.key(label);
    const now = performance.now();
    const grouped = last && now - last.at < 900 && last.target === target;
    if (!(grouped && ((character && last.character) || (!character && !last.character && last.label === label)))) {
      const row = make('keys', dock);
      last = { row, target, character, label, count: 1, at: now };
      while (dock.children.length > 3) dock.firstElementChild.remove();
    } else if (!character) {
      last.count++;
    }
    if (character || last.count === 1) {
      const cap = make('cap', last.row); cap.textContent = label;
      // Bound long input displays without retaining an unlimited transcription.
      while (last.row.children.length > 12) last.row.firstElementChild.remove();
    } else {
      if (!last.badge) last.badge = make('count', last.row);
      last.badge.textContent = '×' + last.count;
    }
    last.row.style.animation = 'none'; void last.row.offsetWidth;
    last.row.style.animation = 'tk-key 1.8s ease-out forwards';
    clearTimeout(last.timer); timers.delete(last.timer);
    const current = last;
    current.timer = later(() => { current.row.remove(); if (last === current) last = null; }, 1850);
    last.at = now; position();
  };
  const on = (name, fn) => document.addEventListener(name, fn, { capture: true, signal: events.signal });
  on('mousemove', e => { x = e.clientX; y = e.clientY; cursor.style.transition = 'none'; cursor.style.left = x + 'px'; cursor.style.top = y + 'px'; position(); });
  // 앱이 pointerdown을 막거나 버튼이 비활성화되면 mousedown은 오지 않습니다.
  on('pointerdown', e => {
    for (const kind of ['dot', 'near', 'far']) {
      const ring = make('ring ' + kind); ring.style.left = e.clientX + 'px'; ring.style.top = e.clientY + 'px';
      later(() => ring.remove(), 800);
    }
    cursor.firstElementChild.animate([{ transform: 'scale(1)' }, { transform: 'scale(.72)' }, { transform: 'scale(1)' }], 260);
    stage?.click();
  });
  on('keydown', e => {
    if (e.isComposing || e.key === 'Process' || e.key === 'Dead') return;
    show(names[e.key] || e.key, e.composedPath?.()[0] || e.target,
      Array.from(e.key).length === 1 && !names[e.key]);
  });
  const clear = () => { for (const el of highlights) el.remove(); highlights.clear(); };
  window.__tigerkitCapture = {
    // Call only with an approved public literal for insertText/IME; do not read input values.
    text: (text, target = field()) => show(String(text), target, true),
    highlight: element => {
      const r = element.getBoundingClientRect(), el = make('highlight');
      Object.assign(el.style, { left: r.left - 6 + 'px', top: r.top - 6 + 'px',
        width: r.width + 12 + 'px', height: r.height + 12 + 'px' }); highlights.add(el);
    },
    // 카메라가 움직이는 동안 커서만 미리 옮깁니다. 실제 입력은 제공자의 mouse API로 보냅니다.
    point: (left, top) => {
      cursor.style.transition = 'left .45s cubic-bezier(.4,0,.2,1),top .45s cubic-bezier(.4,0,.2,1)';
      cursor.style.left = left + 'px'; cursor.style.top = top + 'px';
    },
    // 화면이 바뀌면 이전 화면에서 누른 자리의 커서와 물결을 치웁니다.
    hide: () => {
      cursor.style.transition = 'none'; cursor.style.left = cursor.style.top = '-40px';
      for (const ring of root.querySelectorAll('.ring')) ring.remove();
    },
    clear,
    remove: () => {
      events.abort(); for (const id of timers) clearTimeout(id); timers.clear(); clear();
      host.remove(); delete window.__tigerkitCapture;
    },
  };
})();
