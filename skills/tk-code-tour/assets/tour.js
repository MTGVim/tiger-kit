(async () => {
  'use strict';
  const $ = id => document.getElementById(id);
  const bytes = Uint8Array.from(atob($('bundle').textContent), c => c.charCodeAt(0));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  const {meta, steps, files, fileChanges, totals, notices, overview, reviewId} = await new Response(stream).json();
  const name = path => path.split('/').pop();
  const pad = n => String(n).padStart(2,'0');
  function range(r) {
    const side = !meta.base || byPath.get(r.path).status === '=' ? '' : r.side === 'old' ? '변경 전 ' : '변경 후 ';
    return (meta.base && r.background ? '배경 코드 · ' : '') + side + r.start + (r.end === r.start ? '' : '–' + r.end) + '행';
  }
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
    if (file.status === 'R' && !file.plus && !file.minus) return box;
    if (file.plus != null) box.append(el('span','+' + file.plus,'ins'), '  ', el('span','−' + file.minus,'del'));
    else if (meta.base && file.status === '=') box.textContent = '변경 없음';
    else box.textContent = file.lineCount.toLocaleString('ko-KR') + '줄';
    return box;
  }
  const narrow = matchMedia('(max-width:800px)');
  const dialog = $('panel');
  const version = [meta.base, meta.head].filter(Boolean).map(s => s.slice(0,8)).join(' → ');
  const project = meta.project + (meta.number ? ' #' + meta.number : '');
  const byPath = new Map(files.map(f => [f.path, f]));
  const reviewKey = 'tk-code-tour:' + reviewId + ':';
  const stageKey = i => 'step:' + i;
  const action = meta.base ? '리뷰' : '확인';
  let checked = new Set(), persistent = true;
  try {
    for (const id of steps.map((_,i) => stageKey(i))) {
      if (localStorage.getItem(reviewKey + id)) checked.add(id);
    }
  } catch { persistent = false; }
  const isDone = i => checked.has(stageKey(i));
  const visibleStep = i => !$('ignoreTests').checked || steps[i].refs.some(r => !byPath.get(r.path).test);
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
    else if (e.key.startsWith(reviewKey + 'step:')) {
      const id = e.key.slice(reviewKey.length);
      if (e.newValue) checked.add(id);
      else checked.delete(id);
    } else return;
    updateProgress();
  });
  function updateProgress() {
    const count = steps.filter((_,i) => visibleStep(i) && isDone(i)).length;
    const total = steps.filter((_,i) => visibleStep(i)).length;
    $('progressLabel').textContent = action + ' ' + count + ' / ' + total;
    $('readProgress').title = $('progressLabel').textContent;
    $('completed').setAttribute('stroke-dasharray',(total ? 100 * count / total : 0) + ' 100');
    for (const box of $('reader').querySelectorAll('input[data-check]')) box.checked = checked.has(box.dataset.check);
    $('localStatus').textContent = persistent ? '장별 확인 기록은 이 브라우저에 저장됩니다.' : '이 창을 닫으면 확인 기록이 사라집니다.';
  }
  $('project').textContent = (meta.base ? 'DIFF' : 'EXPLORE') + '  /  ' + meta.project + '  /  ' + version;
  if (meta.link) {
    const link = el('a',meta.pr ? 'PR #' + meta.number : '저장소');
    link.href = meta.link;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    $('project').append('  /  ',link);
  }
  $('intro').textContent = document.title;
  if (!overview) $('summary').textContent = meta.subject || steps.map(step => step.title).join(' → ');
  const refs = steps.reduce((n,step) => n + step.refs.length,0);
  $('metrics').append(el('span',steps.length + '장'),el('span','코드 위치 ' + refs + '곳'),
    el('span',(meta.base ? '변경 파일 ' : '참조 파일 ') + (meta.base ? totals.count : files.length) + '개'));
  if (meta.base) $('metrics').append(stats(totals));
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
        const b = el('div','','point');
        const symbol = el('span','','symbol');
        symbol.ariaHidden = 'true';
        if (scale) symbol.style.setProperty('--factor',factors[j]/Math.max(...factors));
        b.append(el('small',j ? '변경 후' : '변경 전'),symbol,el('b',point.label));
        box.append(b);
      }
    } else {
      box.classList.add('sequence');
      refs.forEach((ref,j) => {
        if ($('ignoreTests').checked && byPath.get(ref.path).test) return;
        const b = el('div','','point');
        b.append(el('span',pad(j+1),'symbol'),el('b',ref.cue || name(ref.path)),el('small',range(ref)));
        box.append(b);
      });
    }
    return box;
  }
  const flow = el('div','','pathway');
  function drawFlow() {
    flow.replaceChildren();
    $('storyboard').replaceChildren();
    steps.forEach((step,i) => {
      if (!visibleStep(i)) return;
      if (flow.childElementCount) flow.append(el('span','→'));
      flow.append(el('span',step.cue || step.title,'flowStep'));
      if (step.figure) {
        const part = el('figure');
        part.append(el('figcaption',step.figure.title),diagram(i));
        $('storyboard').append(part);
      }
    });
    flow.classList.toggle('overviewFlow',!$('storyboard').childElementCount);
  }
  $('storyboard').before(flow);
  document.addEventListener('tk-reader-home', event => { event.preventDefault(); home(); });
  function home() {
    dialog.close();
    $('overview').scrollTop = 0;
    $('intro').focus({preventScroll:true});
    if (location.hash) location.hash = '#overview';
  }
  /* code.js */
  /* reader.js */
  if (fileChanges.length) {
    const list = el('ul','','fileChanges');
    for (const file of fileChanges) {
      const reason = file.reason || (file.plus == null ? '바이너리 파일' : '줄 변경 없음');
      const item = el('li');
      item.append(...fileIcon(file),filePath(file),' · ' + reason);
      if (file.reason) item.append(stats(file));
      list.append(item);
    }
    $('metrics').after(list);
  }
  updateProgress();
  $('credits').onclick = () => {
    $('results').replaceChildren(el('strong',project),el('p',meta.subject || document.title),
      el('pre',[meta.pr,meta.base,meta.head].filter(Boolean).join('\n')),el('pre',notices || '저장소의 라이선스를 확인하세요.'));
    dialog.showModal();
  };
  $('close').onclick = () => dialog.close();
  function navigate(id,quote) {
    if (!id || id === 'overview') {
      home();
      return true;
    }
    const match = /^(?:read|step)-(\d+)(?:-(\d+))?$/.exec(id);
    if (!match) return false;
    if (match[2]) {
      const target = snippets.find(s => s.block.dataset.feedbackLocation === id.replace(/^step-/, 'read-'));
      if (!target) return false;
      if (target.block.hidden) showTests();
      readAt(target.i,target.j,quote);
    } else {
      if (!steps[match[1]-1]) return false;
      if (!visibleStep(match[1]-1)) showTests();
      readAt(match[1]-1,undefined,quote);
    }
    return true;
  }
  document.addEventListener('tk-feedback-jump', event => {
    const {id, view} = event.detail;
    const saved = /^(compact-)?(split|diff|old|new)$/.exec(view || '');
    if (saved) {
      $('ignoreSpace').checked = !!saved[1];
      setLayout(['split','diff'].includes(saved[2]) ? saved[2] : layout);
    }
    if (id && navigate(id,event.detail)) event.preventDefault();
  });
  window.addEventListener('hashchange', () => navigate(location.hash.slice(1)));
  // Keep the fallback out of the initial paint while the shared shell starts.
  if (document.readyState === 'loading') {
    await new Promise(resolve => document.addEventListener('DOMContentLoaded',resolve,{once:true}));
  }
  $('tour').hidden = false;
  if (location.hash) navigate(location.hash.slice(1));
  followScroll();
  $('loading').remove();
})().catch(error => {
  document.getElementById('loading')?.remove();
  document.getElementById('tour').hidden = true;
  document.getElementById('fallback').hidden = false;
  console.error(error);
});
