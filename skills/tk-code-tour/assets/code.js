  // Align replacements once, before slicing. The two columns always use Git line numbers.
  const layouts = new WeakMap();
  function bands(f) {
    if (layouts.has(f)) return layouts.get(f);
    const rows = f.rows, out = [];
    let i = 0;
    while (i < rows.length) {
      if (f.status === '=' || rows[i][0] && rows[i][1]) {
        const row = rows[i++];
        out.push({left:row,right:row});
        continue;
      }
      const from = i;
      while (i < rows.length && !rows[i][1]) i++;
      const middle = i;
      while (i < rows.length && !rows[i][0]) i++;
      for (let j=0; j<Math.max(middle-from,i-middle); j++) {
        out.push({left:from+j<middle ? rows[from+j] : null,
          right:middle+j<i ? rows[middle+j] : null,changed:true});
      }
    }
    layouts.set(f,out);
    return out;
  }

  // A newly added file can be a single enormous change. Mount its rows as they approach.
  const deferred = new WeakMap();
  const pendingLines = new IntersectionObserver(entries => {
    for (const entry of entries) {
      const block = entry.target;
      if (!block.isConnected || entry.isIntersecting) {
        pendingLines.unobserve(block);
        if (block.isConnected) {
          block.replaceChildren(...deferred.get(block)());
          block.style.removeProperty('height');
          document.dispatchEvent(new Event('tk-feedback-view'));
        }
        deferred.delete(block);
      }
    }
  },{rootMargin:'600px 0px'});

  // Omitted context never enters the DOM. Both modes slice the same aligned rows.
  function renderCode(target, f, ref, mode, excerpt) {
    const split = mode === 'split', compare = split || mode === 'diff';
    const all = bands(f);
    const rows = compare ? all : all.filter(b => mode === 'old' ? b.left : b.right);
    function matches(row) {
      const n = row?.[ref.side === 'old' ? 0 : 1];
      return n >= ref.start && n <= ref.end;
    }
    const selected = b => matches(ref.side === 'old' ? b.left : b.right);
    let first = rows.findIndex(selected), adjacent = first < 0 && rows.length > 0;
    if (adjacent) {
      const near = rows.findIndex(b => (ref.side === 'old' ? b.left?.[0] : b.right?.[1]) > ref.end);
      first = near < 0 ? rows.length-1 : near;
    }
    if (!compare && first >= 0 && !matches(mode === 'old' ? rows[first].left : rows[first].right)) adjacent = true;
    const changes = [];
    const visible = new Uint8Array(rows.length);
    const show = (a,b) => visible.fill(1,Math.max(0,a),Math.min(rows.length,b));
    rows.forEach((b,i) => {
      if ((!excerpt && compare && b.changed) || selected(b) || i === first) show(i-3,i+4);
    });
    let anchor;
    function cell(row, side, index) {
      if (!row) return el('div','','emptyCell');
      const [a,b,html] = row;
      const kind = compare && (!a || !b) ? a ? 'drop' : 'add' : '';
      const line = el('div','',(excerpt ? 'snippetLine' : 'row') + ' ' + kind);
      const active = matches(row) && (!split || side === ref.side);
      if (active) line.classList.add('focus');
      if (active || adjacent && index === first) anchor ||= line;
      if (!excerpt) {
        const n = side === 'old' ? a : b;
        line.id = line.dataset.feedbackLocation = locationId(side,n,n);
        line.dataset.feedbackAnchor = (current+1) + '장 · ' +
          (side === 'old' ? f.oldPath + ':old:' : f.path + ':') + n;
      }
      const gutter = el('span','','num');
      if (mode === 'diff' || side === 'old') gutter.append(el('span',a || ''));
      if (mode === 'diff' || side === 'new') gutter.append(el('span',b || ''));
      gutter.append(el('i',kind ? (a ? '−' : '+') : '',kind ? (a ? 'del' : 'ins') : ''));
      const code = el('code');
      // Only the engine's escaped, tokenized Git text enters this sink.
      code.innerHTML = html;
      line.append(gutter,code);
      return line;
    }
    const result = document.createDocumentFragment();
    function draw(from,to) {
      const output = [];
      function line(i,side) {
        const band = rows[i];
        if (side === 'split') {
          const pair = el('div','','splitLine');
          pair.append(cell(band.left,'old',i),cell(band.right,'new',i));
          return pair;
        }
        return cell(side === 'old' ? band.left : band.right,side,i);
      }
      for (let i=from; i<to;) {
        const {left,right,changed} = rows[i];
        if (mode === 'diff' && changed) {
          let end = i+1;
          while (end<to && rows[end].changed) end++;
          for (let j=i;j<end;j++) if (rows[j].left) output.push([j,'old']);
          for (let j=i;j<end;j++) if (rows[j].right) output.push([j,'new']);
          i = end;
        } else {
          output.push([i,split ? 'split' : mode === 'old' ? 'old' : 'new']);
          i++;
        }
      }
      for (let k=0;k<output.length;) {
        const [i,side] = output[k];
        const change = compare && !excerpt && rows[i].changed && (!k || !rows[output[k-1][0]].changed);
        if (output.length > 300 && !change && i !== first) {
          let end = k+1;
          while (end < Math.min(k+64,output.length)) {
            const j = output[end][0];
            if (j === first || (rows[j].changed && !rows[output[end-1][0]].changed)) break;
            end++;
          }
          const batch = output.slice(k,end);
          const block = el('div','','batch');
          block.style.height = batch.length * 1.75 + 'em';
          deferred.set(block,() => batch.map(pair => line(...pair)));
          pendingLines.observe(block);
          result.append(block);
          k = end;
        } else {
          const node = line(i,side);
          if (change) changes.push(node);
          result.append(node);
          k++;
        }
      }
    }
    for (const block of target.querySelectorAll('.batch')) pendingLines.unobserve(block);
    for (let i=0; i<rows.length;) {
      const from = i, on = visible[i];
      while (i<rows.length && visible[i]===on) i++;
      if (on) draw(from,i);
      else {
        const bar = el('div','⋯','gap');
        bar.ariaLabel = '코드 생략';
        result.append(bar);
      }
    }
    target.classList.toggle('splitView',split);
    target.replaceChildren(result);
    if (!rows.length) target.textContent = f.reason || '빈 파일입니다.';
    return {anchor,adjacent,changes};
  }

  function paint() {
    const scroll = $('scroll'), lines = $('lines'), map = $('map');
    $('wrap').setAttribute('aria-pressed',wrap);
    lines.classList.toggle('wrap',wrap);
    const {anchor,adjacent,changes} = renderCode(lines,file,focus,view,false);
    map.replaceChildren();
    const pins = [...changes,anchor].filter(Boolean);
    for (const pin of pins) {
      const m = el('i','',pin === anchor ? 'here' : pin.classList.contains('drop') ? 'del' : 'ins');
      m.style.top = 100 * (pin.getBoundingClientRect().top-lines.getBoundingClientRect().top) / Math.max(1,lines.offsetHeight) + '%';
      map.append(m);
    }
    if (adjacent && !$('where').textContent.includes('인접')) $('where').textContent += ' · 해당 줄이 없어 인접 위치를 표시합니다.';
    const center = line => {
      if (line) scroll.scrollTop += line.getBoundingClientRect().top - scroll.getBoundingClientRect().top - Math.min(132,scroll.clientHeight*.25);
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
