  const articles = [], snippets = [];
  let layout = meta.base && !narrow.matches ? 'split' : 'diff';
  function prose(value,cls) {
    const p = el('p','',cls);
    p.append(...value.split('`').map((s,j) => j%2 ? el('code',s) : s));
    return p;
  }
  function reading() {
    const top = $('readerTools').getBoundingClientRect().bottom + 40;
    return articles.findLastIndex(a => a.getBoundingClientRect().top <= top);
  }
  function readAt(i,j) {
    if (!articles[i]) return;
    dialog.close();
    if ($('overview').hidden) {
      displayOverview(true);
      route();
      inventory();
    }
    const a = articles[i];
    a.open = true;
    const block = a.querySelectorAll('.sourceBlock')[j];
    if (block) block.querySelector('details').open = true;
    const target = block || a;
    target.scrollIntoView({block:'start'});
    target.focus({preventScroll:true});
    remember('#' + target.dataset.feedbackLocation);
    document.dispatchEvent(new Event('tk-feedback-view'));
  }
  function readBox(id,label,action) {
    const wrap = el('label');
    const box = el('input');
    box.type = 'checkbox';
    box.dataset.check = id;
    box.checked = checked.has(id);
    box.onchange = () => {
      toggle(id,box.checked);
      route();
      inventory();
      action?.(box.checked);
    };
    wrap.append(box,label);
    return wrap;
  }
  function drawSnippet(s) {
    const mode = s.f.status === '=' ? 'new' : layout;
    if (s.mode === mode) return;
    renderCode(s.body,s.f,s.ref,mode,true);
    s.mode = mode;
  }
  function setLayout(next) {
    const first = snippets.find(s => {
      const bounds = s.block.getBoundingClientRect();
      return bounds.bottom > $('readerTools').getBoundingClientRect().bottom && bounds.height;
    });
    const before = first?.block.getBoundingClientRect().top;
    layout = next;
    $('unified').setAttribute('aria-pressed',layout === 'diff');
    $('split').setAttribute('aria-pressed',layout === 'split');
    for (const s of snippets) if (s.mode) drawSnippet(s);
    if (first && before < $('overview').clientHeight) $('overview').scrollTop += first.block.getBoundingClientRect().top-before;
    document.dispatchEvent(new Event('tk-feedback-view'));
  }
  $('styleSwitch').hidden = !meta.base;
  $('unified').onclick = () => setLayout('diff');
  $('split').onclick = () => setLayout('split');
  $('up').onclick = () => $('home').click();
  $('contents').onclick = () => {
    $('directory').open = true;
    $('directory').scrollIntoView();
    $('directory').querySelector('summary').focus({preventScroll:true});
  };
  $('find').onclick = () => $('browse').click();
  // A search leaves the same document mounted, including folded chapters.
  let returnTo, selectedBlock;
  $('backRead').onclick = () => {
    if (returnTo) remember(returnTo.hash);
    else readAt(current,selectedBlock);
  };
  function restoreReadingPosition() {
    dialog.close();
    displayOverview(true);
    route();
    inventory();
    $('overview').scrollTop = returnTo.top;
    $('find').focus({preventScroll:true});
    returnTo = null;
    document.dispatchEvent(new Event('tk-feedback-view'));
  }
  function foldLabel() {
    $('foldAll').textContent = articles.some(a => a.open) ? '모두 접기' : '모두 펼치기';
  }
  $('foldAll').onclick = () => {
    const expand = !articles.some(a => a.open);
    articles.forEach(a => a.open = expand);
    foldLabel();
  };
  const waiting = new WeakMap();
  const mounts = new IntersectionObserver(entries => {
    for (const e of entries) if (e.isIntersecting) {
      drawSnippet(waiting.get(e.target));
      mounts.unobserve(e.target);
    }
  },{root:$('overview'),rootMargin:'850px 0px'});
  function snippet(ref,i,j) {
    const f = byPath.get(ref.path);
    const block = el('section','','sourceBlock');
    block.tabIndex = -1;
    block.dataset.feedbackLocation = 'read-' + (i+1) + '-' + (j+1);
    block.dataset.feedbackAnchor = (i+1) + '장 · ' + ref.path + ' · ' + range(ref);
    const note = ref.note || (steps[i].refs.length === 1 ? steps[i].text : '');
    if (note) block.append(prose(note,'blockNote'));
    const frame = el('details','','sourceFrame');
    frame.open = true;
    const cap = el('summary');
    const path = el('span','','snippetPath');
    path.append(el('span',ref.path.slice(0,-name(ref.path).length)),el('b',name(ref.path)));
    cap.append(el('small',pad(j+1)),path,el('span',range(ref),'loc'),stats(f));
    const body = el('div','','snippetCode wrap');
    const item = {block,body,f,ref,i};
    snippets.push(item);
    const bar = el('div','','sourceHead');
    const jump = button(meta.base && f.status !== '=' ? '파일 변경 보기 ↗' : '위치 보기 ↗',() => visitPoint(i,ref,f.status === '=' ? 'new' : layout));
    jump.title = ref.path + ' · ' + range(ref);
    bar.append(readBox(fileKey(f),'파일 전체 확인'),jump);
    frame.append(cap,body);
    block.append(frame,bar);
    if (refs < 40 && ref.end-ref.start < 120) drawSnippet(item);
    else {
      body.style.setProperty('--estimate',Math.min(126,ref.end-ref.start+7)*21 + 'px');
      waiting.set(body,item);
      mounts.observe(body);
    }
    return block;
  }
  for (const [i,step] of steps.entries()) {
    const a = el('details','','walk');
    articles.push(a);
    a.open = !isDone(i);
    a.tabIndex = -1;
    a.dataset.feedbackLocation = 'read-' + (i+1);
    a.dataset.feedbackAnchor = (i+1) + '장 · ' + step.title;
    const heading = el('summary');
    heading.append(el('span',pad(i+1)),el('b',step.title));
    const grid = el('div','','walkGrid');
    const lead = el('div','','walkText');
    const stack = el('div','','stack');
    const title = button(step.title,() => {
      a.open = false;
      a.scrollIntoView({block:'start'});
      heading.focus({preventScroll:true});
    },'walkTitle');
    title.title = '장 접기';
    const controls = el('div','','walkControls');
    controls.append(el('span',pad(i+1) + ' / ' + pad(steps.length)));
    controls.append(readBox(stageKey(i),meta.base ? '리뷰 완료' : '확인 완료',done => {
      if (done) {
        a.open = false;
        a.scrollIntoView({block:'start'});
        heading.focus({preventScroll:true});
      }
    }));
    lead.append(title,controls);
    if (step.refs[0].note || step.refs.length>1) lead.append(prose(step.text,'summaryText'));
    if (step.check) lead.append(prose(step.check,'prompt'));
    {
      const chart = el('details','','walkChart');
      chart.open = !narrow.matches;
      chart.append(el('summary',step.figure?.title || '코드를 읽는 순서'),diagram(i));
      lead.append(chart);
    }
    const list = el('div','','shortcuts');
    step.refs.forEach((ref,j) => {
      const f = byPath.get(ref.path);
      const link = button('',() => readAt(i,j));
      link.title = ref.path + ' · ' + range(ref);
      link.append(el('small',pad(j+1)),el('b',name(ref.path)),el('span',range(ref)),stats(f));
      list.append(link);
      stack.append(snippet(ref,i,j));
      snippets[snippets.length-1].link = link;
    });
    lead.append(list);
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
    if ($('overview').hidden) return;
    const edge = $('readerTools').getBoundingClientRect().bottom + 90;
    const s = snippets.find(item => {
      const b = item.block.getBoundingClientRect();
      return b.height && b.bottom > edge && b.top < $('overview').getBoundingClientRect().bottom;
    });
    if (active === s) return;
    active?.link.removeAttribute('aria-current');
    active = s;
    if (s) s.link.setAttribute('aria-current','location');
    $('readingTitle').textContent = s ? pad(s.i+1) + '  /  ' + steps[s.i].title : '';
  }
  $('overview').addEventListener('scroll',() => {
    if (!scheduled) requestAnimationFrame(followScroll);
    scheduled = true;
  });
  setLayout(layout);
  foldLabel();
