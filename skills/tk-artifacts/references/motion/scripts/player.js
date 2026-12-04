(() => {
  'use strict';
  const init = () => {
    const video = window.VIDEO, seek = window.seek, build = window.buildAudio;
    if (!video || !Number.isFinite(video.duration) || video.duration <= 0 || typeof seek !== 'function') throw Error('Invalid motion contract');
    const duration = video.duration;
    if (new URLSearchParams(location.search).has('render')) return;
    const root = document.createElement('div');
    root.id = 'tk-motion-player';
    const shadow=root.attachShadow({mode:'open'});const style=document.createElement('style');style.textContent=__TK_PLAYER_CSS__;shadow.append(style);const controls=document.createElement('div');controls.className='controls';shadow.append(controls);
    const button = (label, fn) => { const b=document.createElement('button');b.textContent=label;b.onclick=fn;controls.append(b);return b; };
    const play = button('재생', () => running ? pause() : start());
    const scrub = document.createElement('input');scrub.type='range';scrub.min=0;scrub.max=duration;scrub.step='0.01';scrub.value=0;scrub.setAttribute('aria-label','재생 위치');scrub.style.flex='1';controls.append(scrub);
    const clock=document.createElement('span');controls.append(clock);
    const speed=document.createElement('select');speed.setAttribute('aria-label','배속 (음높이 변화 가능)');
    for(const n of [.75,1,1.25]){const o=document.createElement('option');o.value=n;o.textContent=n+'×';speed.append(o);}speed.value='1';controls.append(speed);
    const repeat=document.createElement('input');repeat.type='checkbox';repeat.checked=__TK_LOOP__;const label=document.createElement('label');label.append(repeat,' 반복');controls.append(label);
    button('크게 보기',()=>{if(document.fullscreenElement)document.exitFullscreen();else document.documentElement.requestFullscreen?.().catch(()=>{});});
    const status=document.createElement('span');status.setAttribute('role','status');controls.append(status);
    document.body.append(root);
    let t=0, running=false, rate=1, startTime=0, startPos=0, ac, source, buffer, preparing, generation=0, audioFailed=false;
    const now=()=>performance.now()/1000;
    const position=()=>running?Math.min(duration,startPos+(now()-startTime)*rate):t;
    const draw=v=>{t=v;seek(v);scrub.value=v;clock.textContent=v.toFixed(1)+' / '+duration.toFixed(1)+'초';};
    const stopSource=()=>{if(source){try{source.stop();}catch{}source.disconnect();source=null;}};
    const syncAudio=()=>{stopSource();if(!running||!buffer||!ac||ac.state!=='running'||position()>=duration)return;source=ac.createBufferSource();source.buffer=buffer;source.playbackRate.value=rate;source.connect(ac.destination);source.start(0,Math.min(position(),buffer.duration));};
    const prepare=()=>{
      if(typeof build!=='function'||audioFailed)return;
      try{ac??=new AudioContext();ac.resume().then(syncAudio).catch(()=>{});}catch(e){audioFailed=true;status.textContent='음성 준비 실패';return;}
      if(preparing)return;
      preparing=(async()=>{try{const off=new OfflineAudioContext(2,Math.ceil(duration*48000),48000);await build(off);buffer=await off.startRendering();syncAudio();}catch(e){audioFailed=true;status.textContent='음성 준비 실패 · 화면 재생 유지';}})();
    };
    function pause(){const p=position();running=false;generation++;stopSource();draw(p);play.textContent='재생';}
    function start(){if(running)return;if(t>=duration)draw(0);running=true;startPos=t;startTime=now();play.textContent='정지';prepare();syncAudio();const g=++generation;
      function tick(){if(!running||g!==generation)return;let p=position();if(p>=duration){if(repeat.checked){startPos=0;startTime=now();p=0;syncAudio();}else{pause();return;}}draw(p);requestAnimationFrame(tick);}requestAnimationFrame(tick);}
    function jump(v){startPos=v;startTime=now();draw(v);syncAudio();}
    scrub.oninput=()=>jump(Number(scrub.value));
    speed.onchange=()=>{const p=position();rate=Number(speed.value);jump(p);};
    draw(0);
    window.tkMotionPlayer={pause,seek:jump,position,duration,setTheme:v=>{if(v==='system')delete root.dataset.theme;else root.dataset.theme=v;},getAudio:async()=>{prepare();await preparing;return buffer;}};
  };
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
