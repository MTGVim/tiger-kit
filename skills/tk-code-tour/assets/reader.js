  const articles = [], snippets = [];
  let layout = meta.base && !narrow.matches ? 'split' : 'diff';
  function prose(value,cls) {
    const p = el('p','',cls);
    p.append(...value.split('`').map((s,j) => j%2 ? el('code',s) : s));
    return p;
  }
  function readAt(i,j,quote) {
    if (!articles[i]) return;
    dialog.close();
    const a = articles[i];
    a.open = true;
    const block = a.querySelectorAll('.sourceBlock')[j];
    if (block) {
      if (block.hidden) showTests();
      if (quote && !quote.view && $('hideNotes').checked) {
        $('hideNotes').checked = false;
        $('tour').classList.remove('hideNotes');
      }
      block.closest('.sourceFrame').open = true;
      const fold = block.closest('.patternBlock');
      if (fold) fold.open = true;
      const body = block.querySelector('.snippetCode');
      const item = waiting.get(body);
      if (item) drawSnippet(item);
      if (quote) restoreLines(body,quote.startId,quote.endId);
    }
    const target = block || a;
    const start = block?.previousElementSibling?.tagName === 'SUMMARY' ? block.parentElement : target;
    start.scrollIntoView({block:'start'});
    (block || a.querySelector('.walkTitle')).focus({preventScroll:true});
    const hash = '#' + target.dataset.feedbackLocation;
    if (location.hash !== hash) {
      try { history.pushState(null,'',hash); } catch { location.hash = hash; }
    }
    document.dispatchEvent(new Event('tk-feedback-view'));
  }
  function readBox(id,label,onComplete) {
    const wrap = el('label');
    const box = el('input');
    box.type = 'checkbox';
    box.dataset.check = id;
    box.checked = checked.has(id);
    box.onchange = () => {
      toggle(id,box.checked);
      if (box.checked) onComplete();
    };
    wrap.append(box,label);
    return wrap;
  }
  function drawSnippet(s) {
    const compact = $('ignoreSpace').checked && s.ref.compact;
    const ref = compact ? {...s.ref,...compact} : s.ref;
    const mode = ref.plain ? ref.side : layout;
    const view = ($('ignoreSpace').checked ? 'compact-' : '') + mode;
    if (s.mode === view || s.block.hidden) return;
    s.body.dataset.feedbackView = view;
    renderCode(s.body,compact ? s.f.compact : s.f,ref,mode);
    s.mode = view;
  }
  function setLayout(next) {
    const first = snippets.find(s => {
      const bounds = s.block.getBoundingClientRect();
      return bounds.bottom > $('overview').getBoundingClientRect().top && bounds.height;
    });
    const before = first?.block.getBoundingClientRect().top;
    layout = next;
    $('unified').setAttribute('aria-pressed',layout === 'diff');
    $('split').setAttribute('aria-pressed',layout === 'split');
    for (const s of snippets) if (s.mode) drawSnippet(s);
    if (first && before < $('overview').clientHeight) $('overview').scrollTop += first.block.getBoundingClientRect().top-before;
    document.dispatchEvent(new Event('tk-feedback-view'));
  }
  $('ignoreSpace').parentElement.hidden = !meta.base;
  $('unified').onclick = () => setLayout('diff');
  $('split').onclick = () => setLayout('split');
  function foldLabel() {
    $('foldAll').textContent = articles.some(a => !a.hidden && a.open) ? '모두 접기' : '모두 펼치기';
  }
  $('foldAll').onclick = () => {
    const expand = !articles.some(a => !a.hidden && a.open);
    for (const a of articles) if (!a.hidden) a.open = expand;
    foldLabel();
  };
  const waiting = new WeakMap();
  const mounts = new IntersectionObserver(entries => {
    for (const e of entries) if (e.isIntersecting) {
      drawSnippet(waiting.get(e.target));
      mounts.unobserve(e.target);
    }
  },{root:$('overview'),rootMargin:'850px 0px'});
  const changes = {
    A: ['추가','M6.5 11h7M10 7.5v7'],
    M: ['수정','M7.5 9h5M10 6.5v5M7.5 14.5h5'],
    D: ['삭제','M6.5 11h7'],
    R: ['이동','M5.5 11h9m-3.5-3.5 3.5 3.5-3.5 3.5'],
    T: ['유형 변경','M6 8.5h8M6 12.5h8']
  };
  function fileIcon(f) {
    const icon = changes[f.status];
    if (!icon) return [];
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns,'svg');
    svg.setAttribute('viewBox','0 0 20 20');
    svg.setAttribute('class','fileChange change-' + f.status);
    svg.setAttribute('role','img');
    const title = document.createElementNS(ns,'title');
    title.textContent = f.status === 'R' ? '이동 · ' + f.oldPath + ' → ' + f.path : '파일 ' + icon[0];
    svg.setAttribute('aria-label',title.textContent);
    const shape = document.createElementNS(ns,'path');
    shape.setAttribute('d','M4 1.8h8l4 4v12.4H4z M12 2v4h4 ' + icon[1]);
    svg.append(title,shape);
    return [svg];
  }
  function filePath(f) {
    const path = el('span','','snippetPath');
    if (f.status === 'R') path.append(el('span','이동 · ' + f.oldPath + ' → '));
    path.append(el('span',f.path.slice(0,-name(f.path).length)),el('b',name(f.path)));
    return path;
  }
  function blockLink(i,j,label) {
    const link = button(label,() => readAt(i,j),'evidenceLink');
    link.setAttribute('aria-label',label + ' · ' + pad(j+1) + '번 블록으로 이동');
    return link;
  }
  function exampleTable(i,examples) {
    const table = el('table','','exampleTable');
    table.append(el('caption','입력별 결과'));
    const headings = table.createTHead().insertRow();
    for (const label of ['입력','변경 전','변경 후']) {
      const th = el('th',label);
      th.scope = 'col';
      headings.append(th);
    }
    const body = table.createTBody();
    for (const {input,before,after} of examples) {
      const row = body.insertRow();
      const th = el('th');
      th.scope = 'row';
      th.append(prose(input));
      row.append(th);
      for (const point of [before,after]) {
        const label = prose(point.label);
        const link = blockLink(i,point.index,label.textContent);
        link.replaceChildren(...label.childNodes,el('small',pad(point.index+1),'blockNumber'));
        row.insertCell().append(link);
      }
    }
    return table;
  }
  function evidenceTree(i,nodes) {
    const list = el('ul','','evidenceTree');
    for (const node of nodes) {
      const item = el('li');
      if (node.index === undefined) item.append(node.label);
      else {
        const link = blockLink(i,node.index,node.label);
        const changed = meta.base && !steps[i].refs[node.index].background;
        link.append(el('small',(changed ? '변경 · ' : '') + pad(node.index+1),'blockNumber'));
        item.append(link);
      }
      if (node.children) item.append(evidenceTree(i,node.children));
      list.append(item);
    }
    return list;
  }
  function patternSummary(step,summary) {
    const visible = step.refs.filter(ref => !ref.background &&
      (!$('ignoreTests').checked || !byPath.get(ref.path).test));
    const core = new Set(visible.filter(ref => ref.pattern === undefined).map(ref => ref.path));
    const count = new Set(visible.filter(ref => ref.pattern !== undefined && !core.has(ref.path)).map(ref => ref.path));
    const visibleRefs = new Set(visible);
    const patterns = el('ul');
    for (const pattern of step.patterns) {
      const refs = pattern.indices.map(index => step.refs[index]).filter(ref => visibleRefs.has(ref));
      if (refs.length) {
        const files = new Set(refs.map(ref => ref.path));
        const item = el('li');
        item.append(el('b',pattern.label + ' · ' + files.size + '개 파일 · ' + refs.length + '개 블록'),
          prose(pattern.example));
        patterns.append(item);
      }
    }
    summary.hidden = !patterns.childElementCount;
    summary.replaceChildren(el('b','변경 파일 ' + (core.size + count.size) + '개 · 핵심 ' + core.size +
      '개 · 반복 변경만 ' + count.size + '개'),patterns);
  }
  function snippet(ref,i,j,frame,link) {
    const f = byPath.get(ref.path);
    const block = el('section','','sourceBlock');
    block.tabIndex = -1;
    block.dataset.feedbackLocation = ref.id || 'read-' + (i+1) + '-' + (j+1);
    block.dataset.feedbackAnchor = (i+1) + '장 · ' + ref.path + ' · ' + range(ref);
    const note = ref.note || (steps[i].refs.length === 1 ? steps[i].text : '');
    const [first,...detail] = note.split(/\n\s*\n/);
    const heading = el('div','','blockHeading');
    heading.append(el('span',pad(j+1),'blockNumber'));
    if (first) heading.append(prose(first,'blockSummary'));
    if (meta.base && ref.background) heading.append(el('small','배경 코드','backgroundLabel'));
    if (ref.sourceUrl) {
      const source = el('a','','sourceLink');
      source.href = ref.sourceUrl;
      source.target = '_blank';
      source.rel = 'noopener noreferrer';
      const path = ref.side === 'old' ? f.oldPath : f.path;
      source.setAttribute('aria-label', `GitHub 원문에서 ${path} ${range(ref)} 보기`);
      heading.append(source);
    }
    block.append(heading);
    if (detail.length) block.append(prose(detail.join('\n\n'),'blockNote'));
    const body = el('div','','snippetCode');
    body.id = 'snippet-' + block.dataset.feedbackLocation;
    const item = {block,body,f,ref,i,j,frame,link};
    block.hidden = f.test;
    snippets.push(item);
    block.append(body);
    if (ref.pattern === undefined) frame.append(block);
    else {
      const fold = el('details','','patternBlock');
      const cap = el('summary');
      cap.append(el('span',pad(j+1),'blockNumber'),steps[i].patterns[ref.pattern].label);
      fold.append(cap,block);
      frame.append(fold);
    }
    if (refs < 40 && ref.end-ref.start < 120) drawSnippet(item);
    else {
      body.style.setProperty('--estimate',Math.min(126,ref.end-ref.start+7)*21 + 'px');
      waiting.set(body,item);
      mounts.observe(body);
    }
  }
  for (const [i,step] of steps.entries()) {
    const a = el('details','','walk');
    articles.push(a);
    a.open = !isDone(i);
    a.dataset.feedbackLocation = 'read-' + (i+1);
    a.dataset.feedbackAnchor = (i+1) + '장 · ' + step.title;
    function chapterLabel(container) {
      container.append(el('span',pad(i+1),'chapterNumber'));
      if (step.cue) container.append(el('span',step.cue,'cueBadge'));
      container.append(el('b',step.title));
    }
    const heading = el('summary');
    chapterLabel(heading);
    const grid = el('div','','walkGrid');
    const lead = el('div','','walkText');
    const stack = el('div','','stack');
    function collapse() {
      const top = lead.getBoundingClientRect().top;
      a.open = false;
      const id = location.hash.slice(1).replace(/^step-/, 'read-');
      if (id && (id === a.dataset.feedbackLocation ||
        snippets.some(s => s.i === i && s.block.dataset.feedbackLocation === id))) {
        try { history.replaceState(null,'',location.href.split('#')[0]); } catch { /* sandboxed viewer */ }
      }
      // Keep the folded header where the sticky title was, even in a long chapter.
      $('overview').scrollTop += a.getBoundingClientRect().top - top;
      heading.focus({preventScroll:true});
    }
    const title = button('',collapse,'walkTitle');
    chapterLabel(title);
    title.title = '장 접기';
    const controls = el('div','','walkControls');
    controls.append(readBox(stageKey(i),meta.base ? '리뷰 완료' : '확인 완료',collapse));
    lead.append(title,controls);
    if (step.refs[0].note || step.refs.length>1) lead.append(prose(step.text,'summaryText'));
    if (step.check && !/[?？]/.test(step.check)) lead.append(prose(step.check,'prompt'));
    if (step.figure) {
      const chart = el('div','','walkChart');
      chart.append(el('b',step.figure.title),diagram(step.figure));
      lead.append(chart);
    }
    if (step.examples?.length) lead.append(exampleTable(i,step.examples));
    if (step.tree?.length) lead.append(evidenceTree(i,step.tree));
    if (step.patterns?.length) lead.append(el('div','','patternSummary'));
    const list = el('div','','shortcuts');
    list.id = 'chapter-files-' + (i+1);
    const openFiles = button('파일로 이동', () => {
      openFiles.setAttribute('aria-expanded', openFiles.getAttribute('aria-expanded') !== 'true');
      followScroll();
      document.dispatchEvent(new Event('tk-feedback-view'));
    }, 'fileDisclosure');
    openFiles.dataset.tkUi = 'button';
    openFiles.setAttribute('aria-expanded', 'false');
    openFiles.setAttribute('aria-controls', list.id);
    // The index lists each path once. The body follows the author's order,
    // including a return to a file after a dependency in another file.
    const links = new Map(), numbersByPath = new Map();
    step.refs.forEach((ref,j) => {
      if (!numbersByPath.has(ref.path)) numbersByPath.set(ref.path,[]);
      numbersByPath.get(ref.path).push(pad(j+1));
    });
    let frame;
    step.refs.forEach((ref,j) => {
      const f = byPath.get(ref.path);
      const first = !links.has(ref.path);
      if (first) {
        const link = button('',() => {
          if (narrow.matches) openFiles.setAttribute('aria-expanded', 'false');
          readAt(i,j);
        });
        link.title = ref.path;
        link.append(el('span',numbersByPath.get(ref.path).join(' · '),'blockNumber'),...fileIcon(f),filePath(f),stats(f));
        list.append(link);
        links.set(ref.path,link);
      }
      if (step.refs[j-1]?.path !== ref.path) {
        frame = el('details','','sourceFrame');
        frame.open = true;
        const cap = el('summary');
        cap.append(...fileIcon(f),filePath(f));
        if (first) cap.append(stats(f));
        frame.append(cap);
        stack.append(frame);
      }
      snippet(ref,i,j,frame,links.get(ref.path));
    });
    lead.append(openFiles,list);
    grid.append(lead,stack);
    a.append(heading,grid);
    a.ontoggle = () => {
      foldLabel();
      followScroll();
      document.dispatchEvent(new Event('tk-feedback-view'));
    };
    if (step.chapter && step.chapter !== steps[i-1]?.chapter) $('reader').append(el('h3',step.chapter,'storyChapter'));
    $('reader').append(a);
  }
  // Track the visible block, even when the reader never uses the shortcuts.
  let active, scheduled = false;
  function followScroll() {
    scheduled = false;
    const edge = $('overview').getBoundingClientRect().top + 90;
    const s = snippets.find(item => {
      const b = item.block.getBoundingClientRect();
      return b.height && b.bottom > edge && b.top < $('overview').getBoundingClientRect().bottom;
    });
    if (active === s) return;
    active?.link.removeAttribute('aria-current');
    active = s;
    if (s) s.link.setAttribute('aria-current','location');
  }
  $('overview').addEventListener('scroll',() => {
    if (!scheduled) requestAnimationFrame(followScroll);
    scheduled = true;
  });
  function filterTests() {
    for (const item of snippets) {
      item.frame.hidden = item.block.hidden = item.link.hidden = $('ignoreTests').checked && item.f.test;
      if (!item.block.hidden && (item.mode || !waiting.has(item.body))) drawSnippet(item);
    }
    for (const [i,a] of articles.entries()) {
      a.hidden = !visibleStep(i);
      if (a.previousElementSibling?.classList.contains('storyChapter')) a.previousElementSibling.hidden = a.hidden;
      if (steps[i].patterns?.length) patternSummary(steps[i],a.querySelector('.patternSummary'));
    }
    drawOverviewFigures();
    $('emptyFilter').hidden = articles.some(a => !a.hidden);
    $('styleSwitch').hidden = !snippets.some(s => !s.block.hidden && !s.ref.plain);
    $('foldAll').hidden = !$('emptyFilter').hidden;
    foldLabel();
    updateProgress();
    followScroll();
    document.dispatchEvent(new Event('tk-feedback-view'));
  }
  function showTests() {
    $('ignoreTests').checked = false;
    filterTests();
  }
  $('ignoreTests').onchange = filterTests;
  $('ignoreSpace').onchange = () => setLayout(layout);
  for (const [id,cls] of [['wrapCode','noWrap'],['compactLines','compactLines'],['hideNotes','hideNotes']]) {
    $(id).onchange = () => {
      $('tour').classList.toggle(cls,id === 'wrapCode' ? !$(id).checked : $(id).checked);
      document.dispatchEvent(new Event('tk-feedback-view'));
    };
  }
  const settings = $('options');
  document.addEventListener('click',e => {
    if (!settings.contains(e.target)) settings.open = false;
  });
  settings.onkeydown = e => {
    if (e.key === 'Escape') {
      settings.open = false;
      settings.querySelector('summary').focus();
    }
  };
  filterTests();
  setLayout(layout);
