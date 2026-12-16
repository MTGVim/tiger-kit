  // Keep long authored excerpts responsive without mounting off-screen lines.
  const deferred = new WeakMap();
  function mountBatch(block) {
    pendingLines.unobserve(block);
    const batch = deferred.get(block);
    if (!batch) return;
    deferred.delete(block);
    if (!block.isConnected) return;
    block.replaceChildren(...batch.draw());
    block.style.removeProperty('--lines');
  }
  function restoreLines(body, startId, endId) {
    if (!body || !startId) return;
    const batches = [...body.querySelectorAll('.batch')];
    const index = id => batches.findIndex(b => b.contains(document.getElementById(id)) ||
      deferred.get(b)?.includes(id));
    const first = index(startId), last = index(endId);
    if (first < 0 && last < 0) return;
    for (let i=Math.max(0,first); i<=Math.max(first,last); i++) mountBatch(batches[i]);
  }
  const pendingLines = new IntersectionObserver(entries => {
    for (const entry of entries) {
      const block = entry.target;
      if (!block.isConnected || entry.isIntersecting) {
        if (!deferred.has(block)) continue;
        mountBatch(block);
        if (block.isConnected) document.dispatchEvent(new Event('tk-feedback-view'));
      }
    }
  },{rootMargin:'600px 0px'});

  function renderCode(target, file, ref, mode) {
    const split = mode === 'split';
    function lineId([a,b],side) {
      return target.id + (!b || (split && side === 'old') ? '-old-' + a : '-new-' + b);
    }
    function focused(pair) {
      if (!pair) return false;
      const old = ref.side === 'old';
      const row = split ? pair[old || pair.length === 1 ? 0 : 1] : pair;
      const n = row?.[old ? 0 : 1];
      return n >= ref.start && n <= ref.end;
    }
    function cell(row, side) {
      if (!row) return el('div','','emptyCell');
      const [a,b,html] = row;
      const kind = (split || mode === 'diff') && (!a || !b) ? a ? 'drop' : 'add' : '';
      const line = el('div','','snippetLine ' + kind);
      const gutter = el('span','','num');
      if (mode === 'diff' || side === 'old') gutter.append(el('span',a || ''));
      if (mode === 'diff' || side === 'new') gutter.append(el('span',b || ''));
      gutter.append(el('i',kind ? (a ? '−' : '+') : '',kind ? (a ? 'del' : 'ins') : ''));
      const code = el('code');
      // A Git line keeps the same quote anchor across both layouts and repeated excerpts.
      code.id = lineId(row,side);
      // Only the engine's escaped, tokenized Git text enters this sink.
      code.innerHTML = row[3] != null && (split ? side : ref.side) === 'old' ? row[3] : html;
      line.append(gutter,code);
      return line;
    }
    const result = document.createDocumentFragment();
    function gap() {
      const bar = el('div','⋯','gap');
      bar.ariaLabel = '코드 생략';
      result.append(bar);
    }
    for (const block of target.querySelectorAll('.batch')) pendingLines.unobserve(block);
    for (const [start,stop] of ref.windows) {
      if (start) gap();
      const output = [];
      // A context row is shared. A replacement has separate old and new cells.
      // Unified diffs group all removals before additions in a run.
      for (let i=start; i<stop;) {
        const pair = file.rows[i];
        if (split) output.push(pair);
        else if (mode !== 'diff') output.push(pair[0] || pair[1]);
        else if (pair.length === 1) output.push(pair[0]);
        else {
          let end = i+1;
          while (end < stop && file.rows[end].length === 2) end++;
          for (const side of [0,1]) {
            for (let j=i; j<end; j++) if (file.rows[j][side]) output.push(file.rows[j][side]);
          }
          i = end;
          continue;
        }
        i++;
      }
      // Boundaries follow displayed neighbors, including absent cells on the selected side.
      // A lazy batch boundary is not a gap.
      function line(pair, index) {
        const node = split ? el('div','','splitLine') : cell(pair,mode === 'old' ? 'old' : 'new');
        if (split) node.append(cell(pair[0],'old'),cell(pair.length === 1 ? pair[0] : pair[1],'new'));
        if (focused(pair)) {
          const selected = split ? node.children[ref.side === 'old' ? 0 : 1] : node;
          selected.classList.add('focus');
          if (!focused(output[index-1])) selected.classList.add('focusStart');
          if (!focused(output[index+1])) selected.classList.add('focusEnd');
        }
        return node;
      }
      for (let k=0; k<output.length; k+=64) {
        const batch = output.slice(k,k+64);
        const draw = () => batch.map((pair,j) => line(pair,k+j));
        if (output.length <= 300 || k === 0) result.append(...draw());
        else {
          const block = el('div','','batch');
          block.style.setProperty('--lines',batch.length);
          deferred.set(block,{
            draw,
            includes: id => batch.some(pair => {
              if (!split) return lineId(pair) === id;
              const right = pair.length === 1 ? pair[0] : pair[1];
              return (pair[0] && lineId(pair[0],'old') === id) || (right && lineId(right,'new') === id);
            }),
          });
          pendingLines.observe(block);
          result.append(block);
        }
      }
    }
    if (ref.windows.at(-1)[1] < file.bandCount) gap();
    target.classList.toggle('splitView',split);
    target.replaceChildren(result);
  }
