(() => {
  'use strict';
  const data = JSON.parse(document.getElementById('comparison-data').textContent);
  const node = id => document.getElementById(id);
  const status = node('status');
  const toolsStatus = node('versus-tools-status');
  const roster = data.items.map(item => ({id:item.id, cards:item.cards.map(({candidate,fingerprint,failed}) => ({candidate,fingerprint,failed}))}));
  const storageKey = `tigerkit-versus:${data.study}:${data.revision}`;
  // Bound untrusted replay work, not media size. The UI preserves the last valid transcript at the limit.
  const MAX_EVENTS = 100000;
  const roundName = count => {const size = 2 ** Math.ceil(Math.log2(count)); return size === 2 ? '결승' : `${size}강`;};
  const replay = (item, events) => {
    if (!Array.isArray(events) || events.length > MAX_EVENTS) throw Error('invalid events');
    let survivors = item.cards.filter(card => !card.failed).map(card => card.candidate);
    let round = 1, cursor = 0, next = [], done = false;
    const seen = new Set(), reached = new Map();
    const incomparable = survivors.length < 2;
    const canCoWin = () => !done && !incomparable && round > 1 && cursor === 0 && survivors.every(id => seen.has(id));
    for (const event of events) {
      if (done || incomparable) throw Error('finished comparison');
      if (event === 'co-winners') {
        if (!canCoWin()) throw Error('early co-winners');
        done = true; continue;
      }
      const pair = survivors.slice(cursor,cursor+2);
      if (!['left','right','both'].includes(event) || pair.length === 1 && event !== 'left') throw Error('invalid choice');
      pair.forEach(id => {seen.add(id); reached.set(id, roundName(survivors.length));});
      next.push(...(event === 'both' ? pair : [pair[event === 'left' ? 0 : 1]]));
      cursor += pair.length;
      if (cursor === survivors.length) {
        survivors = next; next = []; cursor = 0;
        if (survivors.length === 1) done = true; else round++;
      }
    }
    if (done) for (const id of survivors) reached.set(id, survivors.length > 1 ? '공동 우승' : '우승');
    return {survivors, round, cursor, done, incomparable, reached, canCoWin:canCoWin(), pair:done || incomparable ? [] : survivors.slice(cursor,cursor+2)};
  };
  const FINAL = roster.length;
  const finalEntrants = items => {
    if (items.length < 2) return null;
    const rounds = items.map(item=>replay(item,item.events));
    if (rounds.some(r=>!r.done&&!r.incomparable)) return null;
    const cards = items.flatMap((item,i)=>rounds[i].done ? item.cards.filter(c=>rounds[i].survivors.includes(c.candidate)).map(c=>({...c, candidate:item.id+':'+c.candidate, itemId:item.id, original:c.candidate})) : []);
    return cards.length>=2?cards:null;
  };
  const finalItem = cards => ({id:'grand-final',cards:cards||[]});
  const blank = () => ({schema:1, mode:'versus', study:data.study, version:data.version, revision:data.revision,
    evaluator:globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random()}`, revealed:false, active:0,
    final:{events:[],skipped:false}, items:roster.map(item => ({...item, events:[]}))});
  const validate = payload => {
    if (!payload || payload.schema !== 1 || payload.mode !== 'versus' || payload.study !== data.study || payload.version !== data.version || payload.revision !== data.revision || typeof payload.evaluator !== 'string' || !payload.evaluator.trim() || typeof payload.revealed !== 'boolean' || !Number.isInteger(payload.active) || payload.active < 0 || payload.active > roster.length || !Array.isArray(payload.items) || payload.items.length !== roster.length) throw Error('invalid comparison');
    const items = roster.map((item,index) => {
      const imported = payload.items[index];
      if (!imported || imported.id !== item.id || !Array.isArray(imported.cards) || imported.cards.length !== item.cards.length || !imported.cards.every((card,i) => card && Object.keys(card).length === 3 && card.candidate === item.cards[i].candidate && card.fingerprint === item.cards[i].fingerprint && card.failed === item.cards[i].failed)) throw Error('changed outputs');
      replay(item,imported.events);
      return {...item, events:[...imported.events]};
    });
    const entrants=finalEntrants(items), final=payload.final ?? {events:[],skipped:false};
    if (!Array.isArray(final.events)||typeof final.skipped!=='boolean'||(final.skipped&&final.events.length)||(!entrants&&(final.events.length||final.skipped||payload.active===FINAL))) throw Error('invalid final');
    if(entrants) replay(finalItem(entrants),final.events);
    return {schema:1,mode:'versus',study:data.study,version:data.version,revision:data.revision,evaluator:payload.evaluator,revealed:payload.revealed,active:payload.active,items,final:{events:[...final.events],skipped:final.skipped}};
  };
  let state = blank(), storageReadable = true, showing = false;
  let notice = '';
  const atlasExample = document.documentElement.hasAttribute('data-atlas-embedded');
  try {const raw = atlasExample ? null : localStorage.getItem(storageKey); if (raw) state = validate(JSON.parse(raw));}
  catch {storageReadable = false; notice = '저장된 대결을 읽을 수 없습니다. 기존 저장값은 보존하며 JSON 내보내기를 사용해 주세요.';}
  const save = () => {
    if (atlasExample) return;
    if (!storageReadable) {notice = '브라우저 저장을 사용할 수 없습니다. 선택 JSON을 내보내 주세요.';return;}
    try {localStorage.setItem(storageKey,JSON.stringify(state));notice = '';}
    catch {notice = '브라우저 저장이 차단되거나 용량이 부족합니다. 선택 JSON을 내보내 주세요.';}
  };
  const escape = value => String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
  const {jointVideos, displayName, explainJoint} = videoTitles(data.items);
  const renderResults = (item, current, answer) => {
    const summary = node('summary'); summary.hidden = !showing;
    if (!showing) {summary.innerHTML = ''; return;}
    let hasJointVideo = false;
    const resultName = (itemId, candidate) => {
      hasJointVideo ||= jointVideos.has(itemId + ':' + candidate);
      return displayName(answer.candidates, itemId, candidate);
    };
    const resultLabel = (itemId, candidate) => {
      const label = answer.productionLabel(itemId, candidate);
      return label ? '<div>' + escape(label) + '</div>' : '';
    };
    if (state.active === FINAL) {
      const winners = state.final.skipped ? '건너뜀' : !current.done ? '미완료' : current.survivors.map(id => {
        const card = item.cards.find(c => c.candidate === id);
        return '<li>' + escape(resultName(card.itemId, card.original)) + resultLabel(card.itemId, card.original) + '</li>';
      }).join('');
      const result = state.final.skipped || !current.done ? '<p>' + escape(winners) + '</p>' : '<ul>' + winners + '</ul>';
      summary.innerHTML = `<h2>통합 결승 결과</h2>${result}`;
    } else {
      const publicItem = data.items[state.active];
      const rows = publicItem.cards.map(card => {
        const stage = card.failed ? '생성 실패' : current.incomparable ? '비교 불가' : current.reached.get(card.candidate) || '미대결';
        const name = escape(resultName(publicItem.id, card.candidate));
        const title = card.kind === 'video' && !card.failed && jointVideos.size
          ? `<span class="video-title">${name} · ${escape(publicItem.title || card.label)}</span>` : name;
        return `<tr><th scope="row">${escape(card.label)}</th><td data-tk-row-name>${title}${resultLabel(publicItem.id, card.candidate)}</td><td>${escape(stage)}</td></tr>`;
      }).join('');
      summary.innerHTML = `<h2>${escape(publicItem.title || '비교 결과')}</h2><table data-tk-group="${escape(publicItem.id)}"><caption>선택 기록으로 재생한 도달 라운드</caption><thead><tr><th scope="col">표본</th><th scope="col">${hasJointVideo ? '영상 제목' : '기법'}</th><th scope="col">도달 라운드</th></tr></thead><tbody>${rows}</tbody></table>`;
    }
    if (hasJointVideo) explainJoint(summary);
  };
  const previews = new Map();
  for (const sample of document.querySelectorAll('.sample')) {
    const content = sample.querySelector('.sample-content');
    if (!content?.dataset.htmlSrc) continue;
    const toggle = content.querySelector('.toggle-preview');
    const preview = {content, fallback:content.querySelector('.sample-fallback'), toggle,
      fallbackLabel:toggle.textContent, frame:null, active:false, useFallback:false};
    previews.set(sample, preview);
    toggle.hidden = false;
    toggle.addEventListener('click', () => {preview.useFallback = !preview.useFallback; updatePreview(preview);});
  }
  const updatePreview = preview => {
    const showFrame = preview.active && !preview.useFallback;
    if (!showFrame && preview.frame) {preview.frame.remove(); preview.frame = null;}
    if (showFrame && !preview.frame) {
      const frame = document.createElement('iframe');
      frame.title = '익명 설명 문서';
      frame.setAttribute('sandbox', 'allow-scripts allow-popups');
      frame.setAttribute('referrerpolicy', 'no-referrer');
      frame.src = preview.content.dataset.htmlSrc;
      preview.content.prepend(frame); preview.frame = frame;
    }
    preview.fallback.hidden = showFrame;
    preview.toggle.hidden = !preview.active;
    preview.toggle.textContent = preview.useFallback ? 'HTML로 보기' : preview.fallbackLabel;
  };
  const finalLocked = () => state.final.skipped || state.final.events.length>0;
  const scope = () => state.active===FINAL ? {...finalItem(finalEntrants(state.items)),events:state.final.events} : state.items[state.active];
  const stageState = index => index===FINAL ? (finalEntrants(state.items)?replay(finalItem(finalEntrants(state.items)),state.final.events):null) : replay(state.items[index], state.items[index].events);
  const nextStage = () => {
    const next = state.items.findIndex((_, i) => i > state.active && !stageState(i).done && !stageState(i).incomparable);
    if(next>=0)return next;
    const pending=state.items.findIndex((_,i)=>!stageState(i).done&&!stageState(i).incomparable);
    if(pending>=0)return pending;
    const final=stageState(FINAL);return final&&!final.done&&!state.final.skipped&&state.active!==FINAL?FINAL:-1;
  };
  const goStage = index => {
    document.querySelectorAll('audio, video').forEach(media => media.pause());
    state.active = index; showing = false; save(); render();
    node('versus-stages').querySelector('[aria-current="step"]')?.focus();
  };
  let gestureAt = 0;
  for (const type of ['pointerdown','keydown','click']) document.addEventListener(type, event => {if(event.isTrusted) gestureAt=Date.now();}, true);
  document.querySelectorAll('audio, video').forEach(media => {media.autoplay=false;media.pause();});
  document.addEventListener('play', event => {
    if (Date.now()-gestureAt > 30000) {event.target.pause();return;}
    document.querySelectorAll('audio, video').forEach(media => {if(media!==event.target) media.pause();});
  }, true);
  const main = document.querySelector('main');
  const stacked = matchMedia('(max-width:500px)');
  const choiceContainer = sample =>
    (stacked.matches && sample.querySelector('.sample-heading')) || sample.querySelector('.sample-choice');
  stacked.addEventListener('change', () => {
    const focused = document.activeElement;
    for (const id of ['choose-left', 'choose-right']) {
      const button = node(id);
      const sample = button.closest('.sample');
      if (!sample) continue;
      const target = choiceContainer(sample);
      if (target === button.parentElement) continue;
      target.append(button);
      if (button === focused) button.focus({preventScroll:true});
    }
  });
  const fitStackedVideos = () => {
    const stage = stacked.matches ? main.querySelector('section:not([hidden]) .versus-stage') : null;
    const frames = stage?.querySelectorAll('.sample:not([hidden]) > .sample-content > .tk-media-frame:only-child');
    let cap = '';
    if (frames?.length === 2) {
      const {top, bottom, height} = stage.getBoundingClientRect();
      // Subtract the actual card chrome so the measurement does not depend on the current cap.
      const chrome = height - frames[0].getBoundingClientRect().height - frames[1].getBoundingClientRect().height;
      const clearance = parseFloat(getComputedStyle(document.body).paddingBottom);
      const afterStage = Math.max(0, node('versus-controls').getBoundingClientRect().bottom - bottom);
      const available = innerHeight - (top + scrollY) - clearance - afterStage - chrome;
      if (available >= 2 * 136) cap = `${available * 8 / 9}px`;
    }
    if (main.style.getPropertyValue('--versus-video-cap') !== cap) {
      main.style.setProperty('--versus-video-cap', cap);
    }
  };
  let fitFrame;
  const scheduleStackedVideos = () => {
    cancelAnimationFrame(fitFrame);
    fitFrame = requestAnimationFrame(fitStackedVideos);
  };
  if (typeof ResizeObserver !== 'undefined') new ResizeObserver(scheduleStackedVideos).observe(main);
  addEventListener('resize', scheduleStackedVideos);
  const progress = node('versus-progress');
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let advancing;
  const render = () => {
    if (advancing) {
      clearTimeout(advancing.timer);
      advancing.animation.cancel();
      delete advancing.card.dataset.advancing;
      advancing = undefined;
    }
    delete progress.dataset.transition;
    const focused = document.activeElement;
    const atFinal=state.active===FINAL, item=scope(), current=replay(item,item.events); if(atFinal&&state.final.skipped) current.done=true;
    const answer = showing ? readComparisonAnswer(answerCode) : null;
    const activeIds = new Set(current.done ? current.survivors : current.incomparable ? item.cards.map(c=>c.candidate) : current.pair);
    document.querySelectorAll('section').forEach((section,index) => {section.hidden = atFinal || index !== state.active || showing;});
    const finalSection=node('grand-final');finalSection.hidden=!atFinal||showing||state.final.skipped;
    const finalGrid=node('final-grid');
    for(const sample of document.querySelectorAll('.sample[data-origin-section]')){const origin=node(sample.dataset.originSection);origin?.querySelector('.sample-grid').append(sample);delete sample.dataset.originSection;}
    if(atFinal&&!state.final.skipped){for(const card of item.cards){const sample=[...document.querySelectorAll('.sample')].find(s=>s.dataset.item===card.itemId&&s.dataset.candidate===card.original);if(sample){sample.dataset.originSection=sample.closest('section').id;finalGrid.append(sample);}}}
    // Return the primary buttons before moving them into the current pair's card footers.
    node('versus-controls').append(node('choose-left'), node('choose-right'));
    for (const sample of document.querySelectorAll('.sample')) {
      const token=atFinal?sample.dataset.item+':'+sample.dataset.candidate:sample.dataset.candidate;
      const hidden=showing||(atFinal?state.final.skipped||!activeIds.has(token):sample.dataset.item!==item.id||!activeIds.has(token));
      if (hidden && !sample.hidden) for (const media of sample.querySelectorAll('audio, video')) media.pause();
      sample.hidden = hidden;
      sample.setAttribute('tabindex','0');
      const preview = previews.get(sample);
      if (preview) {preview.active = !hidden && (current.pair.includes(token) || current.done && current.survivors.length === 1); updatePreview(preview);}
      const side = current.pair.indexOf(token);
      if (!hidden && side >= 0 && current.pair.length === 2) {
        choiceContainer(sample).append(node(side === 0 ? 'choose-left' : 'choose-right'));
      }
    }
    node('choose-left').hidden = node('choose-right').hidden = current.pair.length !== 2;
    node('choose-left').disabled = current.done || current.incomparable;
    node('choose-right').disabled = current.pair.length !== 2;
    node('choose-both').disabled = current.pair.length !== 2;
    node('choose-both').hidden = showing || current.pair.length !== 2;
    node('bye').hidden = showing || current.pair.length !== 1;
    node('versus-completion').hidden = !(current.done || current.incomparable) || showing;
    const stages = node('versus-stages');
    node('skip-final').hidden=showing||!atFinal||finalLocked();
    stages.replaceChildren(...[...data.items,...(roster.length>1?[{title:'통합 결승'}]:[])].map((entry,index)=>{const button=document.createElement('button');const stage=stageState(index);button.type='button';button.textContent=(entry.title || '항목 '+(index+1))+' · '+(!stage?'대기':index===FINAL&&state.final.skipped?'건너뜀':stage.incomparable?'비교 불가':stage.done?'완료':index===state.active?'진행 중':'대기');if(index===state.active)button.setAttribute('aria-current','step');button.disabled=!stage;button.addEventListener('click',()=>goStage(index));return button;}));
    const next=nextStage();node('next-stage').hidden=next<0;node('result-reveal').hidden=next>=0;node('next-stage').textContent=next>=0?(next===FINAL?'':'다음: ')+(next===FINAL?'통합 결승':data.items[next].title || '항목 '+(next+1))+' 시작 →':'';
    node('winner-message').textContent = atFinal&&state.final.skipped?'통합 결승을 건너뛰었습니다.':current.incomparable ? '이 항목은 대결 없이 넘어갑니다.' : current.survivors.length > 1 ? '공동 우승입니다.' : '우승이 정해졌습니다.';
    node('result-reveal').textContent = showing ? '결과 가리기' : '결과 보기';
    node('co-winners').disabled = !current.canCoWin;
    node('undo').disabled = atFinal?!finalLocked():!item.events.length||finalLocked();
    const failures = item.cards.filter(c=>c.failed).length;
    const size = 2 ** Math.ceil(Math.log2(current.survivors.length));
    const roundTitle = size === 2 ? '결승' : `${size}강`;
    const match = Math.floor(current.cursor / 2) + 1, total = Math.ceil(current.survivors.length / 2);
    const result = current.incomparable ? '비교 불가 · 성공 표본이 2개 미만입니다.' : current.done ?
      (current.survivors.length > 1 ? '공동 우승' : '우승') :
      `${roundTitle}${size === 2 ? '' : ` · ${match}/${total}`}${current.pair.length === 1 ? ' · 부전승' : ''}`;
    progress.textContent = `${atFinal?'통합 결승 · ':roster.length > 1 ? `항목 ${state.active+1}/${roster.length} · ` : ''}${result}${failures ? ` · 생성 실패 ${failures}개` : ''}`;
    for (const mark of document.querySelectorAll('.versus-mark')) mark.hidden = current.pair.length !== 2;
    if (focused && ['choose-left','choose-right'].includes(focused.id)) {
      (current.pair.length === 1 ? node('bye') : current.done ? (nextStage()>=0?node('next-stage'):node('result-reveal')) : focused).focus();
    }
    renderResults(item, current, answer);
    status.textContent = notice; status.hidden = !notice;
    node('reveal').setAttribute('aria-pressed',String(showing)); (node('reveal').querySelector('[data-reveal-label]') || node('reveal')).textContent = showing ? '결과 가리기' : '결과 보기';
    scheduleStackedVideos();
  };
  const choose = event => {
    if (advancing) return;
    const item=scope(), current=replay(item,item.events);if(state.active!==FINAL&&finalLocked()||state.active===FINAL&&state.final.skipped)return;
    if (event === 'co-winners' && (!current.canCoWin || !confirm('남은 후보를 모두 확인했습니다. 남은 후보 전부를 공동 1위로 확정할까요?'))) return;
    let next;
    try {next=replay(item,[...item.events,event]);}
    catch {notice='선택을 적용하지 못했습니다. 현재 기록을 내보내 주세요.';render();return;}
    item.events.push(event);save();
    const finish = () => {
      render();
      if (!reduceMotion.matches && next.round !== current.round) {
        progress.dataset.transition = roundName(next.survivors.length);
      }
    };
    const button = event === 'left' ? node('choose-left') : node('choose-right');
    const card = current.pair.length === 2 && (event === 'left' || event === 'right') ? button.closest('.sample') : null;
    if (!card || reduceMotion.matches) {finish();return;}
    const direction = event === 'left' ? 1 : -1;
    const offset = stacked.matches ? `0,${direction * 9}px` : `${direction * 12}px,0`;
    card.dataset.advancing = '';
    const animation = card.animate(
      [{transform:'none'}, {transform:`translate(${offset}) scale(1.035)`}],
      {duration:300, easing:'cubic-bezier(.2,.7,.25,1)', fill:'forwards'}
    );
    advancing = {card, animation, timer:setTimeout(finish, 580)};
  };
  for(const [id,event] of [['choose-left','left'],['choose-right','right'],['choose-both','both'],['co-winners','co-winners']]) node(id).addEventListener('click',()=>choose(event));
  node('bye').addEventListener('click',()=>choose('left'));
  node('next-stage').addEventListener('click',()=>{const next=nextStage();if(next>=0)goStage(next);});
  node('result-reveal').addEventListener('click',()=>node('reveal').click());
  node('skip-final').addEventListener('click',()=>{if(state.active===FINAL&&!finalLocked()){state.final.skipped=true;save();render();}});
  node('undo').addEventListener('click',()=>{if(state.active===FINAL){if(state.final.skipped)state.final.skipped=false;else state.final.events.pop();}else if(!finalLocked())state.items[state.active].events.pop();save();render();});
  const tools = document.querySelector('.versus-management');
  tools?.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || !tools.open) return;
    tools.open = false;
    tools.querySelector('summary').focus({preventScroll:true});
  });
  document.addEventListener('DOMContentLoaded', () => {
    window.bindTigerKitResultActions(document.querySelector('[data-tk-result-actions]'),
      () => ({title:data.title,...state}));
  });
  const input=node('import-file');
  node('import').addEventListener('click',()=>input.click());
  input.addEventListener('change',async()=>{
    try{
      const file=input.files[0];if(!file)return;
      const imported=validate(JSON.parse(await file.text()));
      if(state.items.some(item=>item.events.length) && imported.evaluator !== state.evaluator) throw Error('different evaluator');
      imported.revealed ||= state.revealed;state=imported;showing=false;save();render();
      toolsStatus.textContent='선택 JSON을 가져왔습니다.';
    }catch{toolsStatus.textContent='선택 JSON을 가져오지 못했습니다. 같은 비교·버전·내용·평가자의 파일인지 확인해 주세요. 기존 기록은 유지됩니다.';}
    finally{input.value='';}
  });
  const toggleReveal = () => {
    if (!answerCode) return;
    if(!showing && !state.revealed && state.items.some(item=>{const stage=replay(item,item.events);return !stage.done&&!stage.incomparable;}) && !confirm('아직 끝나지 않은 항목이 있습니다. 지금 후보 이름을 공개할까요?')) return;
    showing=!showing;if(showing){state.revealed=true;save();}render();
  };
  node('reveal').addEventListener('click',()=>{
    if (showing) {toggleReveal(); return;}
    if (globalThis.tigerkitAnswerKey) globalThis.tigerkitAnswerKey.request(toggleReveal);
    else if (answerCode) toggleReveal();
    else {status.hidden=false;status.textContent='결과를 보려면 이 비교의 정답표를 선택해 주세요.';}
  });
  node('toolbar').hidden=false;node('versus-controls').hidden=false;
  render();
})();
