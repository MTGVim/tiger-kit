(() => {
  const script = document.currentScript;
  const root = script.parentElement;
  const {sorts, ranks} = JSON.parse(script.previousElementSibling.textContent);
  const tools = root.querySelector('.tk-oc-tools');
  const sortButtons = Array.from(tools.querySelectorAll('[data-sort]'));
  const filter = tools.querySelector('[data-ranked-only]');
  const containers = [root.querySelector('tbody'), root.querySelector('.tk-oc-grid')];
  const original = containers.map(container =>
    new Map(Array.from(container.children, node => [node.dataset.candidate, node]))
  );
  const ranked = new Set(ranks);
  let activeSort = '';
  let rankedOnly = false;

  tools.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    const sorting = button.hasAttribute('data-sort');
    if (sorting) {
      activeSort = button.dataset.sort;
      sortButtons.forEach(option => option.setAttribute('aria-pressed', String(option === button)));
    } else {
      rankedOnly = !rankedOnly;
      filter.setAttribute('aria-pressed', String(rankedOnly));
    }
    const sorted = activeSort === '' ? [] : sorts[Number(activeSort)];
    const order = new Set([...sorted, ...original[0].keys()]);
    for (const [index, container] of containers.entries()) {
      for (const id of order) {
        const node = original[index].get(id);
        const hide = rankedOnly && !ranked.has(id);
        if (hide && !node.hidden) node.querySelectorAll('audio, video').forEach(media => media.pause());
        node.hidden = hide;
        if (sorting) {
          if (container.moveBefore) container.moveBefore(node, null);
          else container.append(node);
        }
      }
    }
  });
})();
