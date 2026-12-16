(async () => {
  'use strict';
  const $ = id => document.getElementById(id);
  const bytes = Uint8Array.from(atob($('bundle').textContent), c => c.charCodeAt(0));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  const {meta, steps, files, notices} = await new Response(stream).json();
  const labels = {M:'수정', R:'이동', A:'추가', D:'삭제', T:'유형 변경', '=':'맥락'};
  const name = path => path.split('/').pop();
  const pad = n => String(n).padStart(2,'0');
  const range = r => (r.side === 'old' ? '이전 ' : '') + 'L' + r.start + (r.end === r.start ? '' : '–' + r.end);
  const el = (tag, text = '', cls = '') => {
    const node = document.createElement(tag);
    node.className = cls;
    node.textContent = text;
    return node;
  };
  function button(label, action, cls) {
    const b = el('button', label, cls);
    b.onclick = action;
    return b;
  }
  function stats(file) {
    const box = el('span', '', 'stats');
    if (file.plus != null) box.append(el('span','+' + file.plus,'ins'), '  ', el('span','−' + file.minus,'del'));
    return box;
  }
  const narrow = matchMedia('(max-width:800px)');
  const dialog = $('panel'), results = $('results'), query = $('query');
  let current, file, focus, view, wrap = narrow.matches;
  const hit = ([a,b]) => {
    const n = focus.side === 'old' ? a : b;
    return n >= focus.start && n <= focus.end;
  };
  const key = ref => JSON.stringify([ref.path, ref.side, ref.start, ref.end]);
  const version = [meta.base, meta.head].filter(Boolean).map(s => s.slice(0,8)).join(' → ');
  const project = meta.project + (meta.number ? ' #' + meta.number : '');
  const filesChanged = files.filter(f => f.status !== '=');
  const metric = k => filesChanged.reduce((n,f) => n + (f[k] || 0), 0);
  $('about').textContent = (meta.base ? 'DIFF' : 'EXPLORE') + '  /  ' + project + '  ⓘ';
  $('browse').textContent = '파일 ' + files.length + '개 ▾';
  $('tour').hidden = false;
  $('fallback').hidden = true;
  const header = document.querySelector('[data-tk-topbar]');
  new ResizeObserver(() => $('tour').style.setProperty('--bar', header.offsetHeight + 'px')).observe(header);

  function outline(target) {
    target.replaceChildren();
    steps.forEach((step,i) => {
      if (step.chapter && step.chapter !== steps[i-1]?.chapter)
        target.append(el('div',step.chapter,'tour-group'));
      const b = button(step.title, () => go(i), 'step');
      b.prepend(el('span',pad(i+1)));
      if (i === current) b.setAttribute('aria-current','step');
      target.append(b);
    });
  }
  function go(i) {
    if (!steps[i]) return;
    dialog.close();
    current = i;
    const step = steps[i];
    $('fill').style.width = (i+1)/steps.length*100 + '%';
    $('kicker').textContent = pad(i+1) + '  /  ' + (step.chapter || '코드 투어');
    $('heading').textContent = step.title;
    $('guide').dataset.feedbackLocation = $('heading').dataset.feedbackLocation = 'step-' + (i+1);
    $('guide').dataset.feedbackAnchor = (i+1) + '단계 · ' + step.title;
    $('explain').replaceChildren(...step.text.split('`').map((s,j) => j%2 ? el('code',s) : s));
    $('guide').scrollTop = 0;
    $('position').textContent = (i+1) + ' / ' + steps.length + '  ☰';
    $('prev').disabled = !i;
    $('next').textContent = i === steps.length-1 ? '처음으로 ↺' : '다음 →';
    const outlineFocused = $('outline').contains(document.activeElement);
    outline($('outline'));
    const item = $('outline').querySelector('[aria-current]');
    if (outlineFocused) item.focus({preventScroll:true});
    const nav = $('outline');
    nav.scrollTop += item.getBoundingClientRect().top - nav.getBoundingClientRect().top - nav.clientHeight/2 + item.offsetHeight/2;
    $('refs').replaceChildren(...step.refs.map(ref => {
      const b = button('', () => {
        select(ref);
        if (narrow.matches) $('editor').scrollIntoView({block:'start'});
      }, 'ref');
      b.title = ref.path + ' · ' + range(ref);
      b.append(el('span',name(ref.path)),el('span',range(ref)));
      return b;
    }));
    select(step.refs[0]);
    $('tour').scrollTop = 0;
    window.scrollTo(0,0);
    const hash = '#step-' + (i+1);
    if (location.hash !== hash) {
      if (!location.hash) location.replace(hash);
      else location.hash = hash;
    }
  }
  function locationId(side, start, end) {
    return ['code', current+1, files.indexOf(file), view, side, start, end].join('-');
  }
  document.addEventListener('tk-feedback-jump', event => {
    const id = event.detail.id;
    const guide = /^step-(\d+)$/.exec(id);
    if (guide && steps[guide[1]-1]) {
      go(guide[1]-1);
      event.preventDefault();
      return;
    }
    const spot = /^code-(\d+)-(\d+)-(old|new|diff)-(old|new)-(\d+)-(\d+)$/.exec(id);
    if (!spot) return;
    const [,step,index,mode,side,from,to] = spot;
    const start = Number(from), end = Number(to), target = files[index];
    if (!steps[step-1] || !target?.rows || !start || start > end ||
        !target.rows.some(row => row[side === 'old' ? 0 : 1] === end)) return;
    go(step-1);
    select({path:target.path,side,start,end},mode);
    if (narrow.matches) $('editor').scrollIntoView({block:'start'});
    event.preventDefault();
  });
  function select(ref, mode) {
    focus = ref;
    file = files.find(f => f.path === ref.path);
    view = mode || (file.status === '=' ? 'new' : 'diff');
    dialog.close();
    const filename = view === 'old' ? file.oldPath : file.path;
    $('path').replaceChildren(filename.slice(0, -name(filename).length),el('b',name(filename)));
    $('path').title = file.oldPath === file.path ? filename : file.oldPath + ' → ' + file.path;
    $('editor').dataset.feedbackLocation = locationId(ref.side, ref.start, ref.end);
    $('editor').dataset.feedbackAnchor = (current+1) + '단계 · ' + filename + ' · ' + range(ref)
      + ' · ' + ({old:'이전',new:'원본',diff:'변경'})[view];
    $('counts').dataset.type = file.status;
    $('counts').replaceChildren(labels[file.status] + '  ', stats(file));
    const modeFocused = $('modes').contains(document.activeElement);
    $('modes').replaceChildren();
    if (file.status !== '=') {
      for (const [id,label] of [['diff','변경'],['old','이전'],['new','이후']]) {
        const b = button(label, () => select(focus, id));
        b.disabled = (id === 'old' && file.status === 'A') || (id === 'new' && file.status === 'D');
        b.setAttribute('aria-pressed', view === id);
        $('modes').append(b);
        if (modeFocused && view === id) b.focus({preventScroll:true});
      }
    }
    const step = steps[current];
    [...$('refs').children].forEach((b,i) => b.setAttribute('aria-pressed',key(step.refs[i]) === key(ref)));
    $('jump').textContent = key(step.refs[0]) === key(ref) ? '◎ ' + range(ref) : '↩ 안내 위치';
    $('where').textContent = view === 'diff' ? version + '  ·  이전 / 이후 줄 번호' :
      meta[view === 'old' ? 'base' : 'head'].slice(0,8) + '  ·  원본';
    paint();
  }
  function paint() {
    const scroll = $('scroll'), lines = $('lines'), map = $('map');
    $('wrap').setAttribute('aria-pressed',wrap);
    lines.classList.toggle('wrap',wrap);
    const rows = file.rows || [];
    const group = document.createDocumentFragment();
    map.replaceChildren();
    let anchor, counterpart, inChange = false;
    const changes = [];
    function mark(i, cls) {
      const m = el('i','',cls);
      m.style.top = (100*i/rows.length) + '%';
      map.append(m);
    }
    rows.forEach((row,i) => {
      const [a,b,html] = row;
      const delta = file.status !== '=' && (!a || !b);
      if (view === 'old' && !a || view === 'new' && !b) {
        if (hit(row) && counterpart == null) counterpart = group.childElementCount;
        return;
      }
      const kind = view === 'diff' && delta ? (a ? 'drop' : 'add') : '';
      const line = el('div','','row ' + kind);
      if (hit(row)) {
        line.classList.add('focus');
        if (!anchor) mark(i,'here');
        anchor ||= line;
      }
      if (kind && !inChange) {
        changes.push(line);
        mark(i,a ? 'del' : 'ins');
      }
      inChange = !!kind;
      const prior = view === 'old' || !b;
      line.id = line.dataset.feedbackLocation = locationId(prior ? 'old' : 'new', prior ? a : b, prior ? a : b);
      line.dataset.feedbackAnchor = (current+1) + '단계 · ' +
        (view === 'old' || !b ? file.oldPath + ':old:' + a : file.path + ':' + b);
      const gutter = el('span','','num');
      if (view !== 'new') gutter.append(el('span',a || ''));
      if (view !== 'old') gutter.append(el('span',b || ''));
      gutter.append(el('i',kind ? (a ? '−' : '+') : '',kind ? (a ? 'del' : 'ins') : ''));
      const code = el('code');
      // Only the engine's escaped, tokenized Git text enters this sink.
      code.innerHTML = html;
      line.append(gutter,code);
      group.append(line);
    });
    lines.replaceChildren(group);
    if (!lines.childElementCount) lines.textContent = file.reason || '빈 파일입니다.';
    if (!anchor && counterpart != null) {
      anchor = lines.children[Math.min(counterpart,lines.children.length-1)];
      $('where').textContent += ' · 해당 줄이 없어 인접 위치를 표시합니다.';
    }
    const center = line => {
      if (!line) return;
      scroll.scrollTop += line.getBoundingClientRect().top - scroll.getBoundingClientRect().top - Math.min(132,scroll.clientHeight*.25);
    };
    scroll.scrollTo(0,0);
    center(anchor);
    $('change').hidden = !changes.length;
    let cursor = -1, landedAt;
    $('change').onclick = () => {
      const top = scroll.getBoundingClientRect().top + Math.min(132,scroll.clientHeight*.25);
      const index = changes.findIndex(line => line.getBoundingClientRect().top > top+2);
      if (cursor >= 0) changes[cursor].classList.remove('landed');
      cursor = scroll.scrollTop === landedAt ? (cursor+1) % changes.length : Math.max(0,index);
      changes[cursor].classList.add('landed');
      center(changes[cursor]);
      landedAt = scroll.scrollTop;
    };
    document.dispatchEvent(new Event('tk-feedback-view'));
  }
  function open(title, search = false) {
    $('panelTitle').textContent = title;
    query.hidden = !search;
    query.value = '';
    results.replaceChildren();
    dialog.showModal();
    if (search) query.focus();
  }
  function visit(f, row) {
    const [a,b] = row || [null,1];
    select({path:f.path,side:b ? 'new' : 'old',start:b || a,end:b || a});
    if (narrow.matches) $('editor').scrollIntoView({block:'start'});
  }
  function search() {
    const q = query.value.trim().toLowerCase();
    results.replaceChildren();
    const folders = new Map();
    for (const f of files) {
      if (!f.path.toLowerCase().includes(q) && !f.oldPath.toLowerCase().includes(q)) continue;
      let parent = results, prefix = '';
      if (!q) for (const part of f.path.split('/').slice(0,-1)) {
        prefix += part + '/';
        if (!folders.has(prefix)) {
          const folder = el('details');
          folder.open = true;
          folder.append(el('summary',part));
          parent.append(folder);
          folders.set(prefix,folder);
        }
        parent = folders.get(prefix);
      }
      const b = button('', () => visit(f,f.rows.find(([a,b]) => !a || !b) || f.rows[0]), 'item');
      b.append(el('span',labels[f.status],({A:'ins',D:'del',M:'mod',R:'mod'})[f.status]),
        el('span',(q ? f.path : name(f.path)) + (f.reason ? ' · ' + f.reason : '')),stats(f));
      b.disabled = !!f.reason;
      b.title = f.oldPath !== f.path ? f.oldPath + ' → ' + f.path : f.path;
      parent.append(b);
    }
    if (!q) return;
    let hits = 0;
    for (const f of files) {
      if (!f.rows) continue;

      for (const row of f.rows) {
        const [a,b,html] = row;
        const source = html.replace(/<[^>]*>/g, '').replaceAll('&lt;', '<')
          .replaceAll('&gt;', '>').replaceAll('&amp;', '&');
        if (!source.toLowerCase().includes(q)) continue;
        if (!hits++) results.append(el('div','코드 검색 결과','tour-group'));
        results.append(button(name(f.path) + (b ? ':' : ':old:') + (b || a) + '  ' + source.trim().slice(0,140),
          () => visit(f,row),'item'));
        if (hits === 60) {
          results.append('처음 60건을 표시합니다. 검색어를 더 입력해 범위를 좁히세요.');
          return;
        }
      }
    }
    if (!results.childElementCount) results.append('일치하는 파일이나 코드가 없습니다.');
  }
  $('toGuide').onclick = () => {
    $('tour').scrollTop = 0;
    $('heading').focus({preventScroll:true});
  };
  $('about').onclick = $('origin').onclick = () => {
    open('출처와 라이선스');
    results.append(el('strong',project),el('p',meta.subject || document.title),
      el('pre',[meta.pr,meta.base,meta.head].filter(Boolean).join('\n')),el('pre',notices || '저장소의 라이선스를 확인하세요.'));
  };
  $('browse').onclick = () => {
    open(meta.base ? '변경 파일 ' + filesChanged.length + '개  +' + metric('plus') + ' −' + metric('minus') : '투어에 담은 파일',true);
    search();
  };
  query.oninput = search;
  $('close').onclick = () => dialog.close();
  $('jump').onclick = () => select(steps[current].refs[0]);
  $('wrap').onclick = () => {wrap = !wrap; paint();};
  $('prev').onclick = () => go(current-1);
  $('next').onclick = () => go((current+1)%steps.length);
  $('position').onclick = () => {open('투어 순서'); outline(results);};
  document.addEventListener('keydown', e => {
    if (e.defaultPrevented || document.querySelector('dialog[open]') || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey ||
        e.target.closest('input,textarea,select,[contenteditable],[role=dialog],[data-tk-delivery-shell],#scroll') ||
        !getSelection().isCollapsed) return;
    if (e.key === '/') {e.preventDefault(); $('browse').click();}
    if (e.key === 'ArrowRight') go(current+1);
    if (e.key === 'ArrowLeft') go(current-1);
  });
  function restore() {
    const n = Number(location.hash.match(/^#step-(\d+)$/)?.[1])-1;
    const i = steps[n] ? n : 0;
    if (i !== current) go(i);
  }
  window.addEventListener('hashchange',restore);
  restore();
})().catch(error => {
  document.getElementById('fallback').hidden = false;
  console.error(error);
});
