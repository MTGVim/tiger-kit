(() => {
  const root = document.querySelector('#ui-layout');
  const find = query => root.querySelector(query);
  const group = find('[data-scenes]');
  const frames = find('[data-frames]');
  const regions = find('[data-regions]');
  const dialog = find('[data-inspector]');
  const crops = find('[data-crops]');
  const bounds = find('[data-bounds]');
  const picture = find('[data-picture]');
  const cropRatio = 16/10;
  let scene = 0, layer = 'outline', selected = '', opener;
  let showImages = true;
  const controls = comparison.scenes.map((item,index)=>{
    const button=document.createElement('button');
    button.type='button'; button.textContent=item.label;
    button.onclick=()=>{scene=index;render();};
    group.append(button);
    return button;
  });
  group.hidden=controls.length===1;

  const viewFrames = () => comparison.scenes[scene].frames;
  const dimensionsMatch = (a,b) => a.width===b.width && a.height===b.height;
  function element(tag,className,text) {
    const node=document.createElement(tag);
    if (className) node.className=className;
    if (text) node.textContent=text;
    return node;
  }

  function cropPicture(frame,box,span) {
    const [x,y,w,h]=box;
    const crop=element('div','layout-crop');
    const projection=element('span','layout-crop-outline');
    const width=Math.min(frame.width,span),height=Math.min(frame.height,span/cropRatio);
    const left=Math.max(0,Math.min(x+(w-width)/2,frame.width-width));
    const top=Math.max(0,Math.min(y+(h-height)/2,frame.height-height));
    crop.style.aspectRatio=width+'/'+height;
    const image = showImages && frame.image && !frame.imageInvalid;
    if (image) {
      crop.style.backgroundImage='url("'+frame.image+'")';
      crop.style.backgroundSize=100*frame.width/width+'% '+100*frame.height/height+'%';
      crop.style.backgroundPosition=(width===frame.width?0:100*left/(frame.width-width))+'% '+
        (height===frame.height?0:100*top/(frame.height-height))+'%';
    } else {
      crop.dataset.gray='';
    }
    crop.setAttribute('role','img');
    crop.setAttribute('aria-label',frame.label+' '+selected+(image?' 원본 확대':' 그레이박스 확대'));
    const estimated=frame.estimated?.includes(selected);
    if (estimated) projection.classList.add('is-estimated');
    Object.assign(projection.style,{left:100*(x-left)/width+'%',top:100*(y-top)/height+'%',
      width:100*w/width+'%',height:100*h/height+'%'});
    projection.hidden=Boolean(image) && bounds.getAttribute('aria-pressed')==='false';
    crop.append(projection);
    return crop;
  }

  function inspect() {
    const views=viewFrames(),base=views[0];
    find('#layout-region-name').textContent=selected+' 확대';
    crops.style.setProperty('--frames',views.length);
    const boxes=views.filter(frame=>Object.hasOwn(frame.regions,selected));
    const canShowImage=boxes.some(frame=>frame.image && !frame.imageInvalid);
    picture.hidden=!canShowImage;
    picture.setAttribute('aria-pressed',String(showImages));
    bounds.hidden=!canShowImage;
    bounds.disabled=!showImages;
    crops.replaceChildren(...views.map(frame=>{
      const card=element('section');
      card.append(element('h3',null,frame.label));
      const box=Object.hasOwn(frame.regions,selected) ? frame.regions[selected] : null;
      if (!box) {
        card.append(element('p','layout-measure','대응 영역 없음'));
        return card;
      }
      const [x,y,w,h]=box;
      const regionSpan=Math.max(...boxes.filter(other=>dimensionsMatch(other,frame)).map(other=>{
        const [,,width,height]=other.regions[selected];
        return Math.max(width,height*cropRatio);
      }))*1.45;
      card.append(cropPicture(frame,box,Math.max(regionSpan,frame.width/24)));
      if (frame.imageInvalid) card.append(element('p','layout-warning','원본을 확인할 수 없습니다. 입력 경계를 표시합니다.'));
      let measurement='위치 '+x+', '+y+'px · 크기 '+w+' × '+h+'px';
      if (frame.estimated?.includes(selected)) measurement+=' · 추정';
      if (frame!==base && !frame.imageInvalid && !base.imageInvalid && Object.hasOwn(base.regions,selected) && dimensionsMatch(frame,base)) {
        const [dx,dy,dw,dh]=box.map((value,i)=>+(value-base.regions[selected][i]).toFixed(2));
        measurement+=' · 기준 대비 위치 '+dx+', '+dy+'px · 크기 '+dw+' × '+dh+'px';
      }
      card.append(element('p','layout-measure',measurement));
      return card;
    }));
  }

  function open(name,button) {
    selected=name;
    opener=button;
    showImages=layer!=='gray';
    bounds.setAttribute('aria-pressed',String(layer!=='raw'));
    inspect();
    dialog.showModal();
    dialog.scrollTop=0;
  }

  function regionButton(name,text,className) {
    const button=element('button',className,text);
    button.type='button';
    button.setAttribute('aria-haspopup','dialog');
    button.onclick=()=>open(name,button);
    return button;
  }

  function render() {
    const views=viewFrames();
    const same=views.every(frame=>dimensionsMatch(frame,views[0]));
    controls.forEach((button,index)=>button.setAttribute('aria-pressed',String(index===scene)));
    root.querySelectorAll('[data-layer]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.layer===layer)));
    const names=new Set(views.flatMap(frame=>Object.keys(frame.regions)));
    regions.replaceChildren(...[...names].map(name=>regionButton(name,name)));
    regions.hidden=!names.size;
    frames.style.setProperty('--frames',views.length);
    const sharedRatio=Math.min(...views.map(frame=>frame.width/frame.height));
    frames.replaceChildren(...views.map(frame=>{
      const panel=element('section'), stage=element('div','layout-stage'), screen=element('div','layout-screen');
      panel.append(element('h3',null,frame.label+' · '+frame.width+' × '+frame.height),stage);
      stage.style.setProperty('--ratio',sharedRatio);
      screen.style.aspectRatio=frame.width/frame.height;
      if (layer==='gray') screen.dataset.gray='';
      stage.append(screen);
      if (frame.image) {
        const img=element('img');
        img.alt=frame.label+' 원본';
        img.hidden=layer==='gray';
        const invalid=()=>{
          frame.imageInvalid=true;
          if (screen.hasAttribute('data-image-invalid')) return;
          screen.dataset.imageInvalid='';
          panel.append(element('p','layout-warning','원본을 읽을 수 없거나 입력 크기가 원본과 다릅니다.'));
          if (dialog.open) inspect();
        };
        img.onload=()=>{
          if (img.naturalWidth!==frame.width || img.naturalHeight!==frame.height) invalid();
        };
        img.onerror=invalid;
        img.src=frame.image;
        screen.append(img);
        if (frame.imageInvalid) invalid();
      }
      if (layer==='raw' && !frame.image) {
        screen.append(element('p','layout-empty','원본 이미지 없음'));
      }
      const entries=Object.entries(frame.regions).sort(([,a],[,b])=>b[2]*b[3]-a[2]*a[3]);
      if (layer!=='raw') for (const [name,[x,y,w,h]] of entries) {
        const button=regionButton(name,name,'layout-box');
        button.setAttribute('aria-label',frame.label+' '+name+' 확대');
        button.classList.toggle('is-estimated',Boolean(frame.estimated?.includes(name)));
        Object.assign(button.style,{left:100*x/frame.width+'%',top:100*y/frame.height+'%',width:100*w/frame.width+'%',height:100*h/frame.height+'%'});
        screen.append(button);
      }
      return panel;
    }));
    find('[data-note]').textContent='화면의 경계나 위의 영역 이름을 누르면 같은 영역을 확대합니다. 점선은 추정한 경계입니다.'+
      (same?'':' 크기나 비율이 다른 프레임은 원본 비율을 유지하고 좌표 차이는 표시하지 않습니다.');
  }

  root.querySelectorAll('[data-layer]').forEach(button=>{button.onclick=()=>{layer=button.dataset.layer;render();};});
  bounds.onclick=()=>{
    bounds.setAttribute('aria-pressed',String(bounds.getAttribute('aria-pressed')==='false'));
    inspect();
  };
  picture.onclick=()=>{
    showImages=!showImages;
    inspect();
  };
  find('[data-close]').onclick=()=>dialog.close();
  dialog.onclose=()=>opener?.focus({preventScroll:true});
  render();
})();
