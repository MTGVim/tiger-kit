// All delivery variants use the same document controls, scroll owner and media behavior.
(() => {
  'use strict';
  const PAGE_TITLE = (document.querySelector('h1')?.textContent || document.title || '').trim(); // h1 first: archify titles carry a " · Archify" suffix
  const isArchify = () => !!(document.querySelector('section.panel .panel-head') && document.querySelector('dialog.ask-dialog footer') && document.querySelector('dialog.ask-dialog textarea') && document.querySelector('dialog.ask-dialog .ask-where'));
  const report = document.querySelector('body > .page > .rp-bar > .rp-tools');
  const deliveryShell = document.querySelector('[data-tk-delivery-shell]');
  const reportLayout = !!report;
  const readerLayout = !document.querySelector('[data-tk-gallery]') &&
    (reportLayout || document.documentElement.dataset.archifyArtifact === 'explainer' ||
     !!document.getElementById('explainer-manifest'));
  const readingPage = !!deliveryShell || readerLayout;
  const readingScroller = () => document.querySelector('[data-tk-scroll-root]') ||
    (document.documentElement.classList.contains('fs-reading-scroll') ? document.body : document.scrollingElement);
  const root = deliveryShell || document.createElement('div');
  if (!deliveryShell) { root.className = 'fs-root interactive'; document.body.append(root); }
  const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const controls = root.querySelector('.fs-controls') || el('div', 'fs-controls');
  function dockButton(label, path) {
    const button = el('button');
    button.type = 'button';
    button.dataset.tkUi = 'button';
    button.dataset.tkVariant = 'icon';
    button.title = label;
    button.setAttribute('aria-label', label);
    button.innerHTML = dockIcon(path);
    return button;
  }
  function dockIcon(path) {
    return `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
  }
  let updateTop = () => {};

  function wireReadingControls() {
    const html = document.documentElement;
    html.classList.add('fs-reading-page');
    html.classList.toggle('fs-delivery-flow', !readerLayout);
    if (reportLayout) {
      html.classList.add('fs-report-controls');
    }
    controls.classList.add('fs-reading-controls');
    const theme = controls.querySelector('.fs-theme') || dockButton('테마 전환', '');
    theme.className = 'fs-theme';
    theme.dataset.tkUi = 'button';
    theme.dataset.tkVariant = 'icon';
    theme.innerHTML = dockIcon('');
    theme.hidden = false;
    const systemDark = matchMedia('(prefers-color-scheme: dark)');
    const isDark = () => html.dataset.theme === 'dark' ||
      (html.dataset.theme !== 'light' && systemDark.matches);
    const updateTheme = () => {
      const dark = isDark();
      theme.title = dark ? '밝게 전환' : '어둡게 전환';
      theme.setAttribute('aria-label', theme.title);
      theme.querySelector('path').setAttribute('d', dark
        ? 'M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5'
        : 'M20.8 15.2A9 9 0 0 1 8.8 3.2a9 9 0 1 0 12 12Z');
    };
    const previousTheme = document.querySelector('[data-ht-theme-control], .theme-controls:has([data-theme-choice])');
    previousTheme?.classList.add('fs-reader-theme-source');
    theme.addEventListener('click', () => {
      const value = isDark() ? 'light' : 'dark';
      const radio = previousTheme?.querySelector(`input[value="${value}"]`);
      if (radio) radio.click();
      else window.__tigerkitTheme?.apply(value);
    });
    new MutationObserver(updateTheme).observe(html, {attributes: true, attributeFilter: ['data-theme']});
    systemDark.addEventListener('change', updateTheme);
    updateTheme();
    const refresh = dockButton('새로고침', 'M20 4v5h-5M20 9a8 8 0 1 0 .1 6');
    refresh.addEventListener('click', () => location.reload());
    controls.prepend(refresh, theme);
    const toc = report?.querySelector('.toc');
    if (toc) {
      toc.querySelector('summary').dataset.tkFloating = '';
      theme.after(toc);
    }
    const media = document.querySelector('[data-tk-floating-download]');
    if (media) {
      media.dataset.tkUi = 'button';
      media.dataset.tkVariant = 'icon';
      media.dataset.tkFloating = '';
      theme.after(media);
    }

    // tk-dock-download:start
    const download = document.querySelector('[data-ht-download]');
    if (download) {
      const exportStatus = document.querySelector('[data-ht-export-status]');
      // Open Artifacts renders local documents inside a per-page *.localhost frame.
      const loopback = ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname) ||
        location.hostname.endsWith('.localhost');
      if (reportLayout || location.protocol === 'file:' || loopback) {
        theme.after(download);
        download.dataset.tkUi = 'button';
        download.dataset.tkVariant = 'icon';
        download.dataset.tkFloating = '';
        if (exportStatus) controls.append(exportStatus);
      } else {
        download.remove();
        exportStatus?.remove();
      }
    }
    // tk-dock-download:end
    const top = dockButton('맨 위로', 'M6 14l6-6 6 6M6 4h12');
    top.className = 'fs-top';
    top.inert = true;
    controls.append(top);
    for (const button of controls.querySelectorAll(':scope > button')) button.dataset.tkFloating = '';
    updateTop = () => {
      const scroller = readingScroller();
      top.inert = !scroller.clientHeight || scroller.scrollTop < scroller.clientHeight || !!root.querySelector('dialog[open]');
    };
    top.addEventListener('click', () => {
      if (!document.dispatchEvent(new Event('tk-reader-home', {cancelable: true}))) return;
      const heading = document.querySelector('h1');
      if (heading && !heading.hasAttribute('tabindex')) {
        heading.tabIndex = -1;
        heading.addEventListener('blur', () => heading.removeAttribute('tabindex'), {once: true});
      }
      heading?.focus({preventScroll: true});
      readingScroller().scrollTo({top: 0, behavior: 'instant'});
      updateTop();
    });
    addEventListener('scroll', updateTop, {capture: true, passive: true});
    addEventListener('resize', updateTop);
    const scrollRoot = document.querySelector('[data-tk-scroll-root]');
    if (scrollRoot) new ResizeObserver(updateTop).observe(scrollRoot);
    if (scrollRoot || readerLayout) wirePageKeys(scrollRoot);
    if (!readerLayout || scrollRoot) { updateTop(); positionDock(); return; }
    // Wide figures can extend into the right margin of the report's text column.
    const reserveDock = matchMedia(report ? 'screen' : 'screen and (max-width: 1728px)');
    const hasBodyTabStop = document.body.hasAttribute('tabindex');
    const syncScroller = () => {
      const previous = readingScroller();
      const offset = previous.scrollTop;
      html.classList.toggle('fs-reading-scroll', reserveDock.matches);
      if (!hasBodyTabStop) {
        if (reserveDock.matches) document.body.tabIndex = 0;
        else document.body.removeAttribute('tabindex');
      }
      const scroller = readingScroller();
      if (scroller !== previous) scroller.scrollTo({top: offset, behavior: 'instant'});
      updateTop();
      positionDock();
    };
    reserveDock.addEventListener('change', syncScroller);
    syncScroller();
  }

  function wirePageKeys(scrollRoot) {
    const html = document.documentElement;
    // Archify reflows after its fonts load and can reposition the scroll area.
    const firstLayout = report || scrollRoot ? Promise.resolve() : Promise.resolve(document.fonts?.ready).then(() =>
      new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    document.addEventListener('keydown', async event => {
      const scroller = readingScroller();
      const dockButton = event.target instanceof HTMLButtonElement && event.target.parentElement === controls;
      if (scroller !== (scrollRoot || document.body) || event.defaultPrevented || event.isComposing ||
          event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
          (event.target !== document.body && event.target !== html && !dockButton)) return;
      if (!['PageDown', 'PageUp', 'End', 'Home'].includes(event.key) || document.querySelector('dialog:modal')) return;
      event.preventDefault();
      await firstLayout;
      if (readingScroller() !== scroller || document.querySelector('dialog:modal')) return;
      const page = Math.max(1, scroller.clientHeight - 40);
      let offset;
      switch (event.key) {
        case 'PageDown': offset = scroller.scrollTop + page; break;
        case 'PageUp': offset = scroller.scrollTop - page; break;
        case 'End': offset = scroller.scrollHeight; break;
        case 'Home': offset = 0; break;
      }
      scroller.scrollTo({top: offset, behavior: 'instant'});
    });
  }

  function positionDock() {
    controls.style.bottom = '';
    const shell = document.querySelector('.ht-doc-controls');
    const bounds = shell?.getBoundingClientRect();
    if (bounds && bounds.width > 0 && bounds.height > 0 && bounds.top < innerHeight && bounds.bottom > 0 && getComputedStyle(shell).visibility !== 'hidden') {
      const bottom = Math.max(innerHeight - controls.getBoundingClientRect().bottom, innerHeight - bounds.top + 8);
      controls.style.bottom = `${bottom}px`;
    }
  }
  // === VIDEO: each video sits right before the image it replaces; that image is its poster and its fallback ===
  function wireVideo() {
    if (window.__feedbackPlayer) return; // the video feedback player owns playbackRate; one owner keeps the speed stable
    const RATES = [0.75, 1, 1.25, 1.5, 2], RATE_KEY = 'page-feedback:rate';
    let saved = 1;
    try { const r = Number(localStorage.getItem(RATE_KEY)); if (RATES.includes(r)) saved = r; } catch (e) { /* default 1x */ }
    document.querySelectorAll('[data-fs-video]').forEach((box) => {
      box.hidden = false;
      const v = box.querySelector('video'), btns = [...box.querySelectorAll('[data-rate]')], img = box.nextElementSibling;
      if (img && img.tagName === 'IMG') { v.poster = img.currentSrc || img.src; if (img.alt) v.setAttribute('aria-label', img.alt); }
      const show = () => btns.forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.rate) === v.playbackRate)));
      const set = (r) => {
        document.querySelectorAll('[data-fs-video] video').forEach((x) => { x.playbackRate = r; x.defaultPlaybackRate = r; });
        try { localStorage.setItem(RATE_KEY, String(r)); } catch (e) { /* page-only */ }
      };
      const missing = () => { box.dataset.missing = 'true'; box.querySelector('.fs-video-missing').hidden = false; };
      btns.forEach((b) => b.addEventListener('click', () => set(Number(b.dataset.rate))));
      v.addEventListener('ratechange', show);
      v.addEventListener('inline-media-error', missing);
      v.addEventListener('inline-media-ready', () => {
        delete box.dataset.missing;
        box.querySelector('.fs-video-missing').hidden = true;
      });
      v.playbackRate = saved; v.defaultPlaybackRate = saved;
      show();
    });
  }


  function start() {
    wireVideo();
    wireReadingControls();
    document.documentElement.removeAttribute('data-tk-report-pending');
    addEventListener('resize', positionDock);
    window.visualViewport?.addEventListener('resize', positionDock);
    const toolbar = document.querySelector('.ht-doc-controls');
    if (toolbar && typeof ResizeObserver !== 'undefined') new ResizeObserver(positionDock).observe(toolbar);
  }
  window.__tkReader = {PAGE_TITLE, root, controls, el, isArchify, readingPage, readingScroller,
                       dockButton, dockIcon, updateTop: () => updateTop()};
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once: true});
  else start();
})();
