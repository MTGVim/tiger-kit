(async () => {
  'use strict';
  const $ = id => document.getElementById(id);
  const bytes = Uint8Array.from(atob($('bundle').textContent), c => c.charCodeAt(0));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  const {meta, steps, files, notices, overview, reviewId} = await new Response(stream).json();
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
    else if (meta.base && file.status === '=') box.textContent = '변경 없음';
    else box.textContent = file.rows ? file.rows.length.toLocaleString('ko-KR') + '줄' : '집계 제외';
    return box;
  }
  const narrow = matchMedia('(max-width:800px)');
  const dialog = $('panel'), results = $('results'), query = $('query');
  let current, file, focus, view, wrap = narrow.matches;
  const key = ref => JSON.stringify([ref.path, ref.side, ref.start, ref.end]);
  const version = [meta.base, meta.head].filter(Boolean).map(s => s.slice(0,8)).join(' → ');
  const project = meta.project + (meta.number ? ' #' + meta.number : '');
  const filesChanged = files.filter(f => f.status !== '=');
  const metric = k => filesChanged.reduce((n,f) => n + (f[k] || 0), 0);
  const byPath = new Map(files.map(f => [f.path, f]));
  const links = new Map(files.map(f => [f.path, new Map()]));
  steps.forEach((step,i) => step.refs.forEach(ref => {
    const matches = links.get(ref.path);
    if (!matches.has(i)) matches.set(i,ref);
  }));
  const reviewKey = 'tk-code-tour:' + reviewId + ':';
  const stageKey = i => 'step:' + i;
  const fileKey = f => 'file:' + files.indexOf(f);
  const modes = meta.base ? ['리뷰', '변경 파일'] : ['확인', '탐색 파일'];
  const available = files.filter(f => !f.reason);
  let checked = new Set(), persistent = true;
  try {
    for (const id of [...steps.map((_,i) => stageKey(i)), ...available.map(fileKey)]) {
      if (localStorage.getItem(reviewKey + id)) checked.add(id);
    }
  } catch { persistent = false; }
  const isDone = i => checked.has(stageKey(i));
  const pending = () => steps.findIndex((_,i) => !isDone(i));
  const checkedCount = () => steps.filter((_,i) => isDone(i)).length;
  function toggle(id, value) {
    if (value) checked.add(id);
    else checked.delete(id);
    try {
      if (value) localStorage.setItem(reviewKey + id,'1');
      else localStorage.removeItem(reviewKey + id);
    } catch { persistent = false; }
    updateProgress();
  }
  window.addEventListener('storage', e => {
    if (e.key === null) checked.clear();
    else if (e.key.startsWith(reviewKey)) {
      const id = e.key.slice(reviewKey.length);
      if (e.newValue) checked.add(id);
      else checked.delete(id);
    } else return;
    route();
    inventory();
  });
  function updateProgress() {
    const count = checkedCount();
    const progress = modes[0] + ' ' + count + ' / ' + steps.length;
    $('readProgress').textContent = progress;
    $('scope').textContent = steps.length + '장 · 파일 ' + files.length + '개';
    for (const box of $('reader').querySelectorAll('input[data-check]')) box.checked = checked.has(box.dataset.check);
    $('reviewed').textContent = $('progress').textContent = progress;
    $('fill').style.width = count / steps.length * 100 + '%';
    $('fileProgress').textContent = '파일 확인 ' + available.filter(f => checked.has(fileKey(f))).length + ' / ' + available.length;
    $('nextFile').hidden = available.every(f => checked.has(fileKey(f)));
    $('localStatus').textContent = persistent ? '장과 파일 확인은 이 브라우저에 따로 저장됩니다.' : '이 창을 닫으면 확인 기록이 사라집니다.';
    $('stepCheck').checked = isDone(current);
    $('pending').hidden = !steps.some((_,i) => i !== current && !isDone(i));
    $('stepLabel').textContent = '이 장 ' + modes[0] + ' 완료';
    if (file) $('fileCheck').checked = checked.has(fileKey(file));
    for (const b of document.querySelectorAll('[data-stage]')) {
      const i = Number(b.dataset.stage);
      b.firstChild.textContent = isDone(i) && !b.classList.contains('stage') ? '✓' : pad(i+1);
      b.classList.toggle('done',isDone(i));
      b.setAttribute('aria-label',(i+1) + '장 ' + steps[i].title + (isDone(i) ? ' · 완료' : ' · 미확인'));
    }
  }
  $('stepCheck').onchange = e => toggle(stageKey(current),e.target.checked);
  $('fileCheck').onchange = e => toggle(fileKey(file),e.target.checked);
  $('pending').onclick = () => {
    for (let offset=1; offset<steps.length; offset++) {
      const i = (current + offset) % steps.length;
      if (!isDone(i)) return go(i);
    }
  };
  $('project').textContent = (meta.base ? 'DIFF' : 'EXPLORE') + '  /  ' + version;
  $('intro').textContent = document.title;
  $('summary').textContent = overview || meta.subject || steps.map(step => step.title).join(' → ');
  $('inventoryTitle').textContent = modes[1];
  const refs = steps.reduce((n,step) => n + step.refs.length,0);
  $('metrics').append(el('span',steps.length + '장'),el('span','코드 위치 ' + refs + '곳'),
    el('span',modes[1] + ' ' + (meta.base ? filesChanged : files).length + '개'));
  if (meta.base) $('metrics').append(stats({plus:metric('plus'),minus:metric('minus')}));
  if (available.length !== files.length) $('metrics').append(el('span','원문 제외 ' + (files.length-available.length) + '개'));
  // Every illustrated stop lands on one of the same validated Git references as the guide.
  function visitPoint(i, ref, mode) {
    if (i !== current || !$('overview').hidden) go(i,ref,mode);
    else select(ref,mode);
    if (narrow.matches) $('editor').scrollIntoView({block:'start'});
    $('scroll').focus({preventScroll:true});
  }
  function diagram(first) {
    const {figure, refs} = steps[first];
    const box = el('div','','diagram');
    if (figure) {
      const labels = [figure.before.label,figure.after.label];
      const factors = labels.map(s => /^(?:[0-9]+[.])?[0-9]+×$/.test(s) ? parseFloat(s) : 0);
      const scale = factors.every(n => Number.isFinite(n) && n > 0);
      const size = labels.some(s => /[0-9] *× *[0-9,]+ *px$/i.test(s));
      box.classList.add('pair',scale ? 'scale' : size ? 'dimensions' : 'outcome');
      for (const [j,point] of [figure.before,figure.after].entries()) {
        if (j) box.append(el('span','→','arrow'));
        const ref = refs[point.index];
        const b = button('', () => readAt(first,point.index),'point');
        b.title = ref.path + ' · ' + range(ref);
        const symbol = el('span','','symbol');
        symbol.ariaHidden = 'true';
        if (scale) symbol.style.setProperty('--factor',factors[j]/Math.max(...factors));
        b.append(el('small',j ? '변경 후' : '변경 전'),symbol,el('b',point.label));
        box.append(b);
      }
    } else {
      box.classList.add('sequence');
      refs.forEach((ref,j) => {
        const b = button('', () => readAt(first,j),'point');
        b.append(el('span',pad(j+1),'symbol'),el('b',ref.cue || name(ref.path)),el('small',range(ref)));
        b.title = ref.path + ' · ' + range(ref);
        box.append(b);
      });
    }
    return box;
  }
  const flow = el('div','','pathway');
  steps.forEach((step,i) => {
    if (i) flow.append(el('span','→'));
    const b = button(step.cue || step.title, () => readAt(i));
    b.title = step.title;
    flow.append(b);
    if (step.figure) {
      const part = el('figure');
      part.append(el('figcaption',step.figure.title),diagram(i));
      $('storyboard').append(part);
    }
  });
  if (!$('storyboard').childElementCount) flow.classList.add('overviewFlow');
  $('storyboard').before(flow);
  function showChapter(i) {
    $('chapter').querySelector('summary').textContent = steps[i].figure?.title || '코드를 읽는 순서';
    $('chapter').open = !narrow.matches;
    $('sketch').replaceChildren(diagram(i));
  }
  function remember(hash) {
    if (location.hash !== hash) location.hash = hash;
  }
  function displayOverview(show) {
    document.querySelector('[data-tk-slot="title"]').textContent = show ? '코드 투어  /  ' + project : document.title;
    $('overview').hidden = !show;
    $('sidebar').hidden = $('editor').hidden = show;
    $('tour').classList.toggle('atHome',show);
  }
  function related(f) {
    const group = el('span','','related');
    for (const [i,ref] of links.get(f.path)) {
      const link = button(pad(i+1), () => go(i,ref));
      link.title = link.ariaLabel = (i+1) + '장 · ' + steps[i].title + ' · ' + range(ref);
      group.append(link);
    }
    return group;
  }
  function openFile(f) {
    const first = links.get(f.path).entries().next().value;
    if (first) go(...first);
    else visit(f,firstChange(f));
    if (narrow.matches) $('editor').scrollIntoView({block:'start'});
  }
  $('nextFile').onclick = () => {
    const f = available.find(f => !checked.has(fileKey(f)));
    if (f) openFile(f);
  };
  function inventory() {
    const list = $('inventory');
    list.replaceChildren();
    for (const placed of [true,false]) {
      const subset = files.filter(f => !!links.get(f.path).size === placed);
      if (!subset.length) continue;
      const heading = placed ? '장에 연결된 파일' : '안내 밖의 변경 파일';
      list.append(el('div',heading + ' · ' + subset.length,'tour-group'));
      for (const f of subset) {
        const row = el('div','',placed ? 'fileRow' : 'fileRow unplaced');
        const path = button('', () => openFile(f),'fileLink');
        path.disabled = !!f.reason;
        path.title = f.oldPath === f.path ? f.path : f.oldPath + ' → ' + f.path;
        const dir = f.path.slice(0,-name(f.path).length);
        path.append(el('span',dir),el('b',name(f.path)));
        if (f.reason) path.append(el('small',f.reason));
        const status = el('span',!meta.base ? '' : labels[f.status],'kind');
        status.dataset.type = f.status;
        row.append(status,path,related(f),stats(f));
        if (!f.reason) {
          const box = el('input');
          box.type = 'checkbox';
          box.ariaLabel = f.path + ' 파일 전체 확인';
          box.checked = checked.has(fileKey(f));
          box.onchange = () => toggle(fileKey(f),box.checked);
          row.append(box);
        }
        list.append(row);
      }
    }
  }
  function route() {
    outline($('route'));
    updateProgress();
    const next = pending();
    $('start').textContent = next < 0 ? '처음부터 다시 보기' : checkedCount() ?
      '미확인 ' + (next+1) + '장으로 →' : '투어 시작 →';
    $('start').onclick = () => readAt(next < 0 ? 0 : next);
    $('resume').hidden = current == null || current === next;
    $('resume').textContent = current == null ? '' : (current+1) + '장으로 돌아가기';
    $('resume').onclick = () => readAt(current);
  }
  $('onlyOpen').onchange = route;
  function home() {
    dialog.close();
    displayOverview(true);
    route();
    inventory();
    $('overview').scrollTop = $('tour').scrollTop = 0;
    if (current != null) $('intro').focus({preventScroll:true});
    document.dispatchEvent(new Event('tk-feedback-view'));
  }
  $('home').onclick = () => { home(); remember('#overview'); };
  $('browse').textContent = '파일 ' + files.length + '개 ▾';
  /* code.js */
  /* reader.js */
  $('tour').hidden = false;
  $('fallback').hidden = true;
  const header = document.querySelector('[data-tk-topbar]');
  new ResizeObserver(() => $('tour').style.setProperty('--bar', header.offsetHeight + 'px')).observe(header);

  function outline(target) {
    target.replaceChildren();
    const full = target === $('route');
    let chapter = '';
    steps.forEach((step,i) => {
      if (full && $('onlyOpen').checked && isDone(i)) return;
      if (step.chapter && step.chapter !== chapter) {
        chapter = step.chapter;
        target.append(el('div',chapter,'tour-group'));
      }
      const b = button(step.title, () => full ? readAt(i) : go(i), 'step');
      b.dataset.stage = i;
      b.prepend(el('span',pad(i+1)));
      if (full) {
        b.classList.add('stage');
        b.append(el('small',new Set(step.refs.map(r => r.path)).size + '개 파일'));
        const row = el('div','','stageRow');
        const box = el('input');
        box.type = 'checkbox';
        box.checked = isDone(i);
        box.ariaLabel = (i+1) + '장 ' + modes[0] + ' 완료';
        box.onchange = () => {
          toggle(stageKey(i),box.checked);
          route();
          const next = target.querySelector('[data-stage="' + i + '"]')?.nextElementSibling;
          (next || target.querySelector('input') || $('onlyOpen')).focus({preventScroll:true});
        };
        row.append(b,box);
        target.append(row);
        return;
      }
      if (i === current) b.setAttribute('aria-current','step');
      target.append(b);
    });
    if (!target.childElementCount) target.append(el('p','모든 장을 확인했습니다.'));
  }
  function go(i, ref, mode, fromSearch = false) {
    if (!steps[i]) return;
    dialog.close();
    const fromHome = !$('overview').hidden;
    if (fromHome) returnTo = fromSearch ?
      {top:$('overview').scrollTop,hash:location.hash || '#overview'} : null;
    displayOverview(false);
    current = i;
    const step = steps[i];
    $('attention').hidden = !step.check;
    $('attention').textContent = step.check;
    $('kicker').textContent = pad(i+1) + '  /  ' + (step.chapter || '코드 투어');
    $('heading').textContent = step.title;
    showChapter(i);
    $('guide').dataset.feedbackLocation = $('heading').dataset.feedbackLocation = 'step-' + (i+1);
    $('guide').dataset.feedbackAnchor = (i+1) + '장 · ' + step.title;
    $('explain').replaceChildren(...step.text.split('`').map((s,j) => j%2 ? el('code',s) : s));
    $('guide').scrollTop = 0;
    $('position').textContent = (i+1) + ' / ' + steps.length + '  ☰';
    $('prev').disabled = !i;
    $('next').textContent = i === steps.length-1 ? '개요로 ↑' : '다음 →';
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
      b.append(el('span',name(ref.path)),stats(byPath.get(ref.path)),el('span',range(ref)));
      b.title += ' · 파일 전체';
      return b;
    }));
    select(ref || step.refs[0],mode);
    if (fromHome) $('heading').focus({preventScroll:true});
    $('tour').scrollTop = 0;
    window.scrollTo(0,0);
    remember('#step-' + (i+1));
  }
  function locationId(side, start, end) {
    const suffix = focus.block == null ? '' : '-b' + (focus.block+1);
    return ['code', current+1, files.indexOf(file), view, side, start, end].join('-') + suffix;
  }
  document.addEventListener('tk-feedback-jump', event => {
    const id = event.detail.id;
    if (id === 'overview') {
      $('home').click();
      event.preventDefault();
      return;
    }
    const block = /^read-(\d+)(?:-(\d+))?$/.exec(id);
    if (block && steps[block[1]-1]) {
      readAt(block[1]-1,block[2]-1);
      event.preventDefault();
      return;
    }
    const guide = /^step-(\d+)$/.exec(id);
    if (guide && steps[guide[1]-1]) {
      go(guide[1]-1);
      event.preventDefault();
      return;
    }
    const spot = /^code-(\d+)-(\d+)-(old|new|diff|split)-(old|new)-(\d+)-(\d+)(?:-b(\d+))?$/.exec(id);
    if (!spot) return;
    const [,step,index,mode,side,from,to,number] = spot;
    const start = Number(from), end = Number(to), target = files[index];
    if (!steps[step-1] || !target?.rows || !start || start > end ||
        !target.rows.some(row => row[side === 'old' ? 0 : 1] === end)) return;
    const ref = {path:target.path,side,start,end};
    if (number && steps[step-1].refs[number-1]?.path === target.path) ref.block = number-1;
    go(step-1,ref,mode);
    if (narrow.matches) $('editor').scrollIntoView({block:'start'});
    event.preventDefault();
  });
  function select(ref, mode) {
    const step = steps[current];
    let index = step.refs.indexOf(ref);
    if (index < 0) index = ref.block ?? step.refs.findIndex(r => key(r) === key(ref));
    selectedBlock = index;
    const source = step.refs[index];
    const repeated = source && step.refs.some((r,j) => j !== index && key(r) === key(source));
    focus = repeated ? {...ref,block:index} : ref;
    file = byPath.get(ref.path);
    view = mode || (file.status === '=' ? 'new' : 'diff');
    dialog.close();
    const filename = view === 'old' ? file.oldPath : file.path;
    $('path').replaceChildren(filename.slice(0, -name(filename).length),el('b',name(filename)));
    $('path').title = file.oldPath === file.path ? filename : file.oldPath + ' → ' + file.path;
    $('editor').dataset.feedbackLocation = locationId(ref.side, ref.start, ref.end);
    $('editor').dataset.feedbackAnchor = (current+1) + '장 · ' + filename + ' · ' + range(ref)
      + ' · ' + ({old:'이전',new:'원본',diff:'통합',split:'분할'})[view];
    $('counts').dataset.type = file.status;
    $('counts').replaceChildren(labels[file.status] + '  ', stats(file));
    const linked = links.get(file.path);
    $('relation').replaceChildren(linked.size ? '연결 장 ' : '안내 밖의 변경 파일', related(file));
    $('stepCheck').disabled = !linked.has(current);
    $('stepCheck').parentElement.title = linked.has(current) ? '' : '현재 장의 코드로 돌아가서 확인하세요.';
    updateProgress();
    const modeFocused = $('modes').contains(document.activeElement);
    $('modes').replaceChildren();
    if (file.status !== '=') {
      for (const [id,label] of [['diff','Unified'],['split','Split'],['old','이전'],['new','이후']]) {
        const b = button(label, () => select(focus, id));
        b.disabled = (id === 'old' && file.status === 'A') || (id === 'new' && file.status === 'D');
        b.setAttribute('aria-pressed', view === id);
        $('modes').append(b);
        if (modeFocused && view === id) b.focus({preventScroll:true});
      }
    }
    $('wrap').hidden = view === 'split';
    const note = source?.note;
    $('explain').replaceChildren(...prose(note || step.text).childNodes);
    [...$('refs').children].forEach((b,i) => b.setAttribute('aria-pressed',index === i));
    $('jump').textContent = index === 0 && key(step.refs[0]) === key(ref) ? '◎ ' + range(ref) : '↩ 안내 위치';
    $('where').textContent = ['diff','split'].includes(view) ? version + '  ·  이전 / 이후 줄 번호' :
      meta[view === 'old' ? 'base' : 'head'].slice(0,8) + '  ·  원본';
    paint();
  }
  function open(title, search = false) {
    $('panelTitle').textContent = title;
    query.hidden = !search;
    query.value = '';
    results.replaceChildren();
    dialog.showModal();
    if (search) query.focus();
  }
  function firstChange(f) {
    return f.rows.find(([a,b]) => !a || !b) || f.rows[0];
  }
  function visit(f, row) {
    const [a,b] = row || [null,1];
    const ref = {path:f.path,side:b ? 'new' : 'old',start:b || a,end:b || a};
    if (!$('overview').hidden) go(links.get(f.path).keys().next().value ?? current ?? 0,ref,undefined,true);
    else select(ref);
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
      const b = button('', () => visit(f,firstChange(f)), 'item');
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
  $('credits').onclick = $('origin').onclick = () => {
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
  $('next').onclick = () => current === steps.length-1 ? $('home').click() : go(current+1);
  $('position').onclick = () => {open('투어 순서'); outline(results); updateProgress();};
  document.addEventListener('keydown', e => {
    if (e.defaultPrevented || document.querySelector('dialog[open]') || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey ||
        e.target.closest('input,textarea,select,[contenteditable],[role=dialog],[data-tk-delivery-shell],#scroll') ||
        !getSelection().isCollapsed) return;
    if (e.key === '/') {e.preventDefault(); $('browse').click();}
    if (!$('overview').hidden) {
      if (e.key === 'ArrowRight') readAt(Math.min(steps.length-1,reading()+1));
      if (e.key === 'ArrowLeft') readAt(Math.max(0,reading()-1));
      return;
    }
    if (e.key === 'ArrowRight') go(current+1);
    if (e.key === 'ArrowLeft') go(current-1);
  });
  function restore(event) {
    if (event && event.newURL !== location.href) return;
    // In-page return and browser Back use the same saved reader viewport.
    if ($('overview').hidden && returnTo?.hash === (location.hash || '#overview')) {
      restoreReadingPosition();
      return;
    }
    const read = /^#read-(\d+)(?:-(\d+))?$/.exec(location.hash);
    if (read && steps[read[1]-1]) {
      readAt(read[1]-1,read[2]-1);
      return;
    }
    const n = Number(location.hash.match(/^#step-(\d+)$/)?.[1])-1;
    if (!steps[n]) {
      home();
    } else if (n !== current || !$('overview').hidden) go(n);
  }
  window.addEventListener('hashchange',restore);
  restore();
})().catch(error => {
  document.getElementById('fallback').hidden = false;
  console.error(error);
});
