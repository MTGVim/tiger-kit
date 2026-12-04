(() => {
  const root = document.querySelector('#ui-layout');
  const find = query => root.querySelector(query);
  const group = find('[data-scenes]');
  const frames = find('[data-frames]');
  let scene = 0, layer = 'outline', selected = '';
  const controls = comparison.scenes.map((item,index)=>{
    const button=document.createElement('button');
    button.type='button'; button.textContent=item.label;
    button.onclick=()=>{scene=index;selected='';render();};
    group.append(button);
    return button;
  });
  group.hidden=controls.length===1;

  function inspect() {
    const candidates=comparison.scenes[scene].frames;
    const readable=candidates.find(frame=>frame.image && !frame.imageInvalid && frame.regions[selected]);
    find('[data-inspector]').hidden=!selected;
    frames.querySelectorAll('[data-region]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.region===selected)));
    if (!selected) return;
    const crop=find('[data-crop]');
    crop.hidden=!readable;
    if (readable) {
      const [x,y,w,h]=readable.regions[selected], scale=Math.min(180/w,110/h);
      Object.assign(crop.style,{width:w*scale+'px',height:h*scale+'px',backgroundImage:'url("'+readable.image+'")',
        backgroundSize:readable.width*scale+'px '+readable.height*scale+'px',backgroundPosition:-x*scale+'px '+(-y*scale)+'px'});
      crop.setAttribute('aria-label',readable.label+' '+selected+' 원본 확대');
    }
    find('[data-region-name]').textContent=selected;
    const base=candidates[0];
    find('[data-metrics]').replaceChildren(...candidates.map(frame=>{
      const line=document.createElement('div'), box=frame.imageInvalid ? null : frame.regions[selected];
      let delta='';
      if (box && frame!==base && !base.imageInvalid && base.regions[selected] && frame.width===base.width && frame.height===base.height) {
        delta=' · 기준 대비 '+box.map((value,i)=>+(value-base.regions[selected][i]).toFixed(2)).join(', ')+'px';
      }
      line.textContent=frame.label+' · '+(frame.imageInvalid ? '원본 크기 불일치' : box ? box.slice(0,2).join(', ')+'px · '+box[2]+' × '+box[3]+'px'+delta : '대응 영역 없음');
      return line;
    }));
  }

  function render() {
    const views=comparison.scenes[scene].frames;
    const same=views.every(frame=>frame.width===views[0].width&&frame.height===views[0].height);
    controls.forEach((button,index)=>button.setAttribute('aria-pressed',String(index===scene)));
    root.querySelectorAll('[data-layer]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.layer===layer)));
    frames.style.setProperty('--frames',views.length);
    frames.replaceChildren(...views.map(frame=>{
      const panel=document.createElement('div'), title=document.createElement('h3'), stage=document.createElement('div');
      title.textContent=frame.label+' · '+frame.width+' × '+frame.height;
      panel.append(title,stage); stage.className='layout-stage';
      const ratio=frame.width/frame.height;
      const sharedRatio=Math.min(...views.map(item=>item.width/item.height));
      stage.style.setProperty('--ratio',sharedRatio);
      const screen=document.createElement('div'); screen.className='layout-screen';
      if (frame.imageInvalid) screen.dataset.imageInvalid='';
      screen.style.aspectRatio=ratio; stage.append(screen);
      if (frame.image && layer!=='gray') {
        const img=document.createElement('img');
        img.alt=frame.label+' 원본';
        const invalid=()=>{
          frame.imageInvalid=true;
          screen.dataset.imageInvalid='';
          const warning=document.createElement('p');
          warning.className='layout-warning'; warning.textContent='원본을 읽을 수 없거나 입력 크기가 원본과 다릅니다.';
          panel.append(warning);
          inspect();
        };
        img.onload=()=>{
          if (img.naturalWidth!==frame.width || img.naturalHeight!==frame.height) invalid();
        };
        img.onerror=invalid;
        img.src=frame.image;
        screen.append(img);
      }
      if (layer==='raw') {
        if (!frame.image) {
          const empty=document.createElement('p');
          empty.className='layout-empty';
          empty.textContent='원본 이미지 없음';
          screen.append(empty);
        }
        return panel;
      }
      for (const [name,[x,y,w,h]] of Object.entries(frame.regions)) {
        const button=document.createElement('button'); button.type='button'; button.className='layout-box';
        button.dataset.region=name; button.textContent=name;
        button.classList.toggle('is-estimated',Boolean(frame.estimated?.includes(name)));
        Object.assign(button.style,{left:100*x/frame.width+'%',top:100*y/frame.height+'%',width:100*w/frame.width+'%',height:100*h/frame.height+'%'});
        button.onclick=()=>{selected=selected===name?'':name;inspect();};
        screen.append(button);
      }
      return panel;
    }));
    find('[data-note]').textContent=same
      ? '영역을 선택하면 원본과 좌표 차이를 확인할 수 있습니다. 점선은 추정한 경계입니다.'
      : '프레임의 크기 또는 비율이 다릅니다. 원본 비율을 유지하고 프레임이 다른 화면의 좌표 차이는 계산하지 않습니다.';
    inspect();
  }
  root.querySelectorAll('[data-layer]').forEach(button=>{button.onclick=()=>{layer=button.dataset.layer;render();};});
  find('[data-clear]').onclick=()=>{selected='';inspect();};
  render();
})();
