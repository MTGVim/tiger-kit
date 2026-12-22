(() => {
  if (window.bindMediaPlayback) return;
  const style = document.createElement('style');
  style.textContent = `
    .tk-media-load { display:flex; flex-wrap:wrap; align-items:center; gap:.5rem; margin:.5rem 0; }
    .tk-media-load[hidden] { display:none; }
    .tk-media-load button { font:inherit; padding:.4em .75em; cursor:pointer; }
    .tk-media-load button[aria-disabled="true"] { cursor:progress; }
    .tk-media-load button:not([aria-disabled="true"])::before {
      content:"";display:inline-block;width:1em;height:1em;vertical-align:-.12em;margin-inline-end:.35em;
    }
    .tk-media-load button:not([aria-disabled="true"]):not(.tk-media-retry)::before {
      background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20'%3E%3Ccircle cx='10' cy='10' r='10' fill='%23000'/%3E%3Cpath d='M7 4.8 L16 10 L7 15.2 Z' fill='%23fff'/%3E%3C/svg%3E") center/contain no-repeat;
    }
    .tk-media-load button.tk-media-retry:not([aria-disabled="true"])::before {
      background:currentColor;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Cpath d='M31 18 L85 50 L31 82 Z'/%3E%3C/svg%3E") center/contain no-repeat;
    }
    .tk-media-load button[aria-disabled="true"]::before {
      content:""; display:inline-block; width:.8em; height:.8em; margin-inline-end:.4em;
      border:.12em solid currentColor; border-inline-end-color:transparent; border-radius:50%;
      animation:tk-media-spin .8s linear infinite;
    }
    @keyframes tk-media-spin { to { transform:rotate(1turn); } }
    @media (prefers-reduced-motion: reduce) {
      .tk-media-load button[aria-disabled="true"]::before { animation:none; }
    }
    .tk-media-load + audio:not([controls]) { display:none; }
    .tk-audio-player { display:grid;grid-template-columns:auto minmax(0,1fr);align-items:center;gap:8px 14px;
      padding:clamp(14px,4vw,26px);margin:0 auto;max-width:56rem;border:1px solid #526579;border-radius:18px;
      color:#f3f9ff;background:radial-gradient(ellipse at 100% 0%,#26505a,#182633 65%); }
    .tk-audio-player button { display:grid;place-items:center;width:48px;height:48px;padding:0;border-radius:50%;
      border:0;background:#b8f0d8;color:#123725;cursor:pointer;grid-column:1;grid-row:1 / span 2; }
    .tk-audio-player button:focus-visible,.tk-audio-player input:focus-visible { outline:2px solid #b8f0d8;outline-offset:4px; }
    .tk-audio-player svg { width:21px;height:21px;fill:currentColor; }
    .tk-audio-player input { accent-color:#b8f0d8;width:100%;height:32px;margin:0; }
    .tk-audio-player output,.tk-audio-player [role=status] { font:13px/1.4 system-ui;font-variant-numeric:tabular-nums; }
    .tk-audio-player [role=status]:empty { display:none; }
    .tk-audio-player [role=status] { grid-column:2; }
    .tk-media-frame { position:relative; width:100%; border-radius:8px; background:#171b22; }
    .tk-media-frame > video { display:block; width:100%; height:auto; aspect-ratio:16/9; object-fit:contain; border-radius:inherit; }
    .tk-media-frame .tk-media-load:not([hidden]) {
      position:absolute; inset:0; display:grid; align-content:safe center; justify-items:center; gap:3px;
      box-sizing:border-box; overflow:auto; margin:0; padding:4px; border-radius:inherit;
      background:rgb(23 27 34 / .78); color:#f7f8fa; text-align:center;
    }
    .tk-media-frame:has(>video[poster]) .tk-media-load:not([hidden]) { background:rgb(23 27 34 / .32); }
    .tk-media-frame .tk-media-load button { color:#f7f8fa; background:#343e4d; border:1px solid #64748b; }
    .tk-media-frame .tk-media-load button:focus-visible { outline:2px solid #b5d4ff; outline-offset:3px; }
    .tk-media-frame .tk-media-load button:is(.tk-media-start,[aria-disabled="true"]) {
      position:relative; box-sizing:border-box; width:48px; height:48px; min-height:48px;
      padding:0; border-radius:50%; font-size:0;
    }
    .tk-media-frame .tk-media-load button.tk-media-start::before {
      position:absolute; inset:0; width:13px; height:15px; margin:auto; translate:1px 0; background:currentColor;
      clip-path:polygon(0 0,100% 50%,0 100%);
    }
    .tk-media-frame .tk-media-load button[aria-disabled="true"]::before {
      position:absolute; inset:0; box-sizing:border-box; width:18px; height:18px; margin:auto; border-width:2px;
    }
    .tk-media-frame .tk-media-load:has(.tk-media-start,button[aria-disabled="true"])::after {
      content:""; position:absolute; inset:auto 10px 9px; height:2px;
      border-radius:3px; background:#404957; pointer-events:none;
    }
    .tk-media-frame .tk-media-load [role="status"] { font-size:12px; line-height:1.25; overflow-wrap:anywhere; }
    .tk-media-frame .tk-media-load [role="status"]:empty { position:absolute; }
    .tk-media-frame .tk-media-load:has(button[aria-disabled="true"]) [role="status"] {
      position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap;
    }
  `;
  document.head.append(style);

  const embeddedMediaPattern = /^data:(?:video\/(?:mp4|webm)|audio\/[a-z0-9.+-]+);base64,/i;
  let offlineData;
  let offlineSources;
  function readOfflineSource(source) {
    if (!offlineData) return undefined;
    offlineSources ??= JSON.parse(offlineData.textContent);
    return offlineSources[source];
  }

  function embeddedMediaBlob(dataURL) {
    const payload = dataURL.slice(dataURL.indexOf(',') + 1);
    const type = dataURL.slice(5, dataURL.indexOf(';'));
    if (Uint8Array.fromBase64) return new Blob([Uint8Array.fromBase64(payload)], {type});

    const decoded = atob(payload);
    const bytes = new Uint8Array(decoded.length);
    for (let index = 0; index < decoded.length; index++) bytes[index] = decoded.charCodeAt(index);
    return new Blob([bytes], {type});
  }

  async function openSegmentedVideo(video, source, signal) {
    if (!window.MediaSource || !AbortSignal.any || !source.pathname.toLowerCase().endsWith('.mp4')) return null;
    const base = new URL(source.href);
    base.pathname += '.segments/';
    base.search = '';
    base.hash = '';
    const controller = new AbortController();
    const lifetime = AbortSignal.any([signal, controller.signal]);
    async function read(file) {
      const response = await fetch(new URL(file, base), {
        mode:'same-origin', redirect:'error', signal:lifetime,
      });
      if (!response.ok) throw new Error('Video segment unavailable');
      return response;
    }

    let index;
    try { index = await (await read('index.json')).json(); }
    catch { lifetime.throwIfAborted(); return null; }
    if (!/^(avc1\.[\da-f]{6})(, mp4a\.40\.2)?$/i.test(index?.codecs)
        || !Array.isArray(index.parts) || !index.parts.length) return null;
    const type = `video/mp4; codecs="${index.codecs}"`;
    if (!MediaSource.isTypeSupported(type)) return null;

    let end = 0;
    for (const part of index.parts) {
      if (!part || !/^part-\d{3,}\.m4s$/.test(part.file) ||
          !Number.isFinite(part.seconds) || part.seconds <= 0) return null;
      part.start = end;
      end += part.seconds;
      part.end = end;
    }
    if (!Number.isFinite(end)) return null;

    const media = new MediaSource();
    const url = URL.createObjectURL(media);
    let pending = Promise.resolve();
    const waitForOpen = new Promise((resolve,reject) => {
      media.addEventListener('sourceopen', resolve, {once:true,signal:lifetime});
      lifetime.addEventListener('abort', () => reject(lifetime.reason), {once:true});
    });
    const append = async (buffer, file) => {
      const bytes = await (await read(file)).arrayBuffer();
      lifetime.throwIfAborted();
      return new Promise((resolve,reject) => {
        const listeners = new AbortController();
        function finish(callback, result) { listeners.abort(); callback(result); }
        const options = {once:true,signal:listeners.signal};
        lifetime.addEventListener('abort', () => finish(reject,lifetime.reason), options);
        buffer.addEventListener('updateend', () => finish(resolve), options);
        buffer.addEventListener('error', () => finish(reject,new Error('Invalid video segment')), options);
        try { buffer.appendBuffer(bytes); } catch (error) { finish(reject,error); }
      });
    };
    const ready = waitForOpen.then(async () => {
      const buffer = media.addSourceBuffer(type);
      media.duration = end;
      await append(buffer,'init.mp4');
      return buffer;
    });
    ready.catch(() => {});

    function prepare(seconds = 0) {
      const part = index.parts.find(item => item.end > Math.min(seconds,end-.001));
      pending = pending.catch(() => {}).then(async () => {
        const buffer = await ready;
        lifetime.throwIfAborted();
        const middle = (part.start + part.end) / 2;
        const buffered = Array.from({length:buffer.buffered.length}, (_,i) =>
          buffer.buffered.start(i) <= middle && buffer.buffered.end(i) > middle).some(Boolean);
        if (!buffered) await append(buffer,part.file);
        if (part === index.parts.at(-1) && media.readyState === 'open') media.endOfStream();
        return part;
      });
      return pending;
    }

    let filling = false, queued = false;
    async function fill() {
      if (lifetime.aborted) return;
      if (filling) {
        queued = true;
        return;
      }
      filling = true;
      try {
        do {
          queued = false;
          const part = await prepare(video.currentTime);
          if (!queued && part.end < end && part.end-video.currentTime <= 2) await prepare(part.end);
        } while (queued && !lifetime.aborted);
      } catch {
        if (!lifetime.aborted) video.dispatchEvent(new Event('segment-error'));
      } finally { filling = false; }
    }
    for (const event of ['timeupdate','waiting','seeking']) video.addEventListener(event,fill,{signal:lifetime});
    return {url, prepare, close() { controller.abort(); URL.revokeObjectURL(url); }};
  }

  async function supportsByteRanges(url, signal) {
    const response = await fetch(url, {
      mode:'same-origin', redirect:'error', cache:'no-store', signal, headers:{Range:'bytes=0-0'},
    });
    const partial = response.status === 206 && /^bytes 0-0\/\d+$/.test(response.headers.get('Content-Range') || '');
    await response.body?.cancel();
    return partial;
  }

  function bindMediaPlayback(media, source) {
    const video = media.tagName === 'VIDEO';
    const url = new URL(source, document.baseURI);
    const dataURL = embeddedMediaPattern.test(source) ? source : undefined;
    const local = location.protocol === 'file:' && url.protocol === 'file:';
    const panel = document.createElement('div');
    panel.className = 'tk-media-load';
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = '재생';
    const label = media.getAttribute('aria-label');
    const status = document.createElement('span');
    status.setAttribute('role', 'status');
    panel.append(button, status);
    if (video) {
      button.classList.add('tk-media-start');
      if (label) button.setAttribute('aria-description', label);
      const frame = document.createElement('div');
      frame.className = 'tk-media-frame';
      media.before(frame);
      frame.append(media, panel);
    } else {
      if (label) button.setAttribute('title', label);
      status.textContent = '재생을 누르면 파일 전체를 불러옵니다.';
      if (dataURL || source.startsWith('#') || (local && offlineData)) status.textContent = '재생을 누르면 이 HTML에 포함된 미디어를 엽니다.';
      else if (local) status.textContent = '재생을 누르면 함께 받은 미디어 파일을 엽니다.';
      media.before(panel);
    }

    const audioPlayer = !video && media.matches('[data-tk-audio-player]')
      ? mountAudio(media, panel, status) : null;
    let request, objectURL, segments, ready = false, skipSegments = false;
    let seekTo, playAfterLoad;

    function reset() {
      ready = false;
      segments?.close();
      segments = undefined;
      media.controls = false;
      media.removeAttribute('src');
      media.load();
      if (objectURL) URL.revokeObjectURL(objectURL);
      objectURL = undefined;
    }

    function failed() {
      reset();
      panel.hidden = !!audioPlayer;
      button.classList.add('tk-media-retry');
      button.textContent = '다시 시도';
      status.textContent = '파일을 불러오지 못했습니다. 다시 시도해 주세요.';
      media.dispatchEvent(new Event('inline-media-error'));
    }

    async function start({seconds, play = true, file} = {}) {
      if (file) {
        request?.abort();
        playAfterLoad = false;
      } else {
        seekTo = seconds;
        playAfterLoad = play;
      }
      if (ready && !file) {
        if (seconds !== undefined) {
          const active = segments;
          try {
            await active?.prepare(seconds);
            if (active !== segments || seekTo !== seconds || !ready) return;
            media.currentTime = seconds;
          } catch {
            if (active !== segments || seekTo !== seconds || !ready) return;
            skipSegments = true;
            reset();
            return start({seconds,play});
          }
        }
        if (play) media.play().catch(() => {});
        return;
      }
      if (request && !file) return;
      reset();
      const controller = new AbortController();
      request = controller;
      button.classList.remove('tk-media-start');
      button.setAttribute('aria-disabled', 'true');
      button.textContent = '불러오는 중';
      status.textContent = video ? '영상을 불러오는 중입니다.' :
        local || file ? '로컬 파일을 열고 있습니다.' : '파일 전체를 불러오고 있습니다.';
      try {
        let playbackURL = url.href;
        // Browsers block fetch for adjacent file: URLs. Native controls support local seeking.
        const embedded = dataURL ?? readOfflineSource(source);
        let direct = local;
        if (!file && !embedded && !local && video) {
          const candidate = skipSegments ? null : await openSegmentedVideo(media,url,controller.signal);
          if (controller.signal.aborted) {
            candidate?.close();
            return;
          }
          segments = candidate;
          direct = segments || await supportsByteRanges(url,controller.signal);
          if (segments) playbackURL = segments.url;
        }
        if (file || embedded || !direct) {
          let blob = file;
          if (!blob && embedded) blob = embeddedMediaBlob(embedded);
          if (!blob) {
            const response = await fetch(url, {
              mode: 'same-origin', redirect: 'error', cache: 'no-store', signal: controller.signal,
            });
            if (response.status !== 200) throw new Error('Expected a complete media response');
            blob = await response.blob();
          }
          if (!blob.size) throw new Error('Empty media file');
          controller.signal.throwIfAborted();
          objectURL = URL.createObjectURL(blob);
          playbackURL = objectURL;
        }
        const listeners = new AbortController();
        try {
          const metadata = new Promise((resolve, reject) => {
            const options = {signal:listeners.signal,once:true};
            media.addEventListener('loadedmetadata', resolve, options);
            media.addEventListener('error', () => reject(media.error), options);
            controller.signal.addEventListener('abort', () => reject(controller.signal.reason), options);
            media.preload = 'metadata';
            media.src = playbackURL;
            media.load();
          });
          await Promise.all([metadata, segments?.prepare(seekTo ?? 0)]);
        } finally {
          listeners.abort();
        }
        controller.signal.throwIfAborted();
        if (seekTo !== undefined) {
          let target;
          do {
            target = seekTo;
            await segments?.prepare(target);
          } while (target !== seekTo);
          controller.signal.throwIfAborted();
          if (target !== undefined) media.currentTime = target;
        }
        const restoreFocus = document.activeElement === button;
        media.controls = !audioPlayer;
        ready = true;
        panel.hidden = true;
        status.textContent = '';
        media.dispatchEvent(new Event('inline-media-ready'));
        if (restoreFocus) media.focus();
        if (playAfterLoad && (audioPlayer || media.getClientRects().length)) {
          try {
            await media.play();
          } catch (error) {
            if (error.name !== 'NotAllowedError' && error.name !== 'AbortError') throw error;
          }
        }
      } catch {
        if (!controller.signal.aborted) {
          if (segments) {
            skipSegments = true;
            request = undefined;
            return start({seconds:seekTo,play:playAfterLoad});
          }
          failed();
        }
      } finally {
        if (request === controller) {
          request = undefined;
          button.removeAttribute('aria-disabled');
        }
      }
    }

    button.addEventListener('click', () => {
      if (!request) start({seconds: seekTo, play: playAfterLoad ?? true});
    });
    audioPlayer?.addEventListener('click', () => {
      if (request) return;
      if (!ready) start();
      else if (media.paused) media.play().catch(failed);
      else media.pause();
    });
    function handlePlaybackError() {
      if (!ready || request) return;
      if (segments) {
        const {currentTime, paused} = media;
        skipSegments = true;
        reset();
        void start({seconds:currentTime,play:!paused});
      } else failed();
    }
    media.addEventListener('error', handlePlaybackError);
    media.addEventListener('segment-error', handlePlaybackError);
    addEventListener('pagehide', event => {
      if (event.persisted) return;
      request?.abort();
      segments?.close();
      if (objectURL) URL.revokeObjectURL(objectURL);
    });
    return start;
  }

  function mountAudio(media, panel, status) {
    const player = document.createElement('div');
    player.className = 'tk-audio-player';
    const button = document.createElement('button');
    button.type = 'button';
    const slider = document.createElement('input');
    slider.type = 'range';
    slider.min = 0;
    slider.step = 'any';
    slider.setAttribute('aria-label', '재생 위치');
    const clock = document.createElement('output');
    const time = seconds => [Math.floor(seconds / 60), Math.floor(seconds % 60)]
      .map(value => String(value).padStart(2, '0')).join(':');
    function sync() {
      const duration = Number.isFinite(media.duration) ? media.duration : 0;
      slider.max = duration;
      slider.value = media.currentTime;
      slider.disabled = !duration;
      slider.setAttribute('aria-valuetext', time(media.currentTime));
      clock.textContent = `${time(media.currentTime)} / ${time(duration)}`;
      button.setAttribute('aria-label', media.paused ? '음원 재생' : '일시정지');
      button.innerHTML = media.paused
        ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4v16l14-8z"/></svg>'
        : '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zm6 0h4v14h-4z"/></svg>';
    }
    player.append(button, slider, clock, status);
    panel.before(player);
    panel.hidden = true;
    status.textContent = '';
    media.hidden = true;
    slider.addEventListener('input', () => { media.currentTime = Number(slider.value); });
    for (const event of ['play','pause','ended','timeupdate','loadedmetadata','emptied']) media.addEventListener(event, sync);
    sync();
    return button;
  }

  window.bindMediaPlayback = bindMediaPlayback;
  function wireMedia() {
    offlineData = document.getElementById('tk-offline-media');
    document.querySelectorAll('video[data-media-src], audio[data-media-src]').forEach(media => {
      bindMediaPlayback(media, media.dataset.mediaSrc);
    });
    // Delegated, so links that page scripts add later also get their media.
    document.addEventListener('click', click => {
      const link = click.target.closest?.('a[data-media-download]');
      if (!link) return;
      const source = link.getAttribute('href');
      const embedded = embeddedMediaPattern.test(source) ? source : readOfflineSource(source);
      if (!embeddedMediaPattern.test(embedded)) return;
      let url;
      try {
        url = URL.createObjectURL(embeddedMediaBlob(embedded));
      } catch {
        return; // Keep the original link when it is not a decodable media payload.
      }
      link.href = url;
      addEventListener('pagehide', event => {
        if (!event.persisted) URL.revokeObjectURL(url);
      });
    }, true);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', wireMedia);
  else wireMedia();
})();
