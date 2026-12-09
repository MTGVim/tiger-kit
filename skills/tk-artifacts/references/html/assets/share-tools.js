(() => {
  function start() {
    const shell = document.querySelector('[data-tk-delivery-shell="share"]');
    const tools = document.querySelector('[data-tk-report-controls]') || shell;
    const refresh = document.createElement('button');
    refresh.type = 'button';
    refresh.dataset.tkUi = 'button';
    refresh.dataset.tkVariant = 'icon';
    refresh.title = '새로고침';
    refresh.setAttribute('aria-label', '새로고침');
    refresh.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 4v5h-5M20 9a8 8 0 1 0 .1 6"/></svg>';
    refresh.addEventListener('click', () => location.reload());
    tools.prepend(refresh);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once: true});
  else start();
})();
