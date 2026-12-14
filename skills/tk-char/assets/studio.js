const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
const art=JSON.parse($('#art').textContent);
function saveUrl(filename,url){
 const link=document.createElement('a');
 link.href=url;link.download=filename;document.body.append(link);link.click();link.remove();
}
function download(filename,text){
 const url=URL.createObjectURL(new Blob([text],{type:'image/svg+xml'}));
 saveUrl(filename,url);
 setTimeout(()=>URL.revokeObjectURL(url),1500);
}
function chooseStory(key){
 all('.story').forEach(n=>n.hidden=n.id!==key);
 all('[data-story]').forEach(n=>n.setAttribute('aria-pressed',n.dataset.story===key));
}
all('[data-story]').forEach(n=>n.onclick=()=>chooseStory(n.dataset.story));
all('[data-file]').forEach(button=>{
 const key=button.dataset.file, img=$('#'+key+' picture img'), png=$('#'+key+' [data-png]');
 function update(){
  const webp=(img.currentSrc||img.src).startsWith('data:image/webp;');
  button.textContent=webp?'WebP 저장':'PNG 저장';
  png.hidden=!webp;
 }
 img.addEventListener('load',update);
 update();
 button.onclick=()=>{
  const url=img.currentSrc||img.src;
  saveUrl(key+(url.startsWith('data:image/webp;')?'.webp':'.png'),url);
 };
 png.onclick=async()=>{
  const status=png.nextElementSibling;
  status.textContent='';
  try{
   await img.decode();
   const canvas=document.createElement('canvas');
   canvas.width=img.naturalWidth;canvas.height=img.naturalHeight;
   canvas.getContext('2d').drawImage(img,0,0);
   const url=canvas.toDataURL('image/png');
   if(!url.startsWith('data:image/png;'))throw Error();
   saveUrl(key+'.png',url);
  }catch{status.textContent='PNG를 저장하지 못했습니다. 다시 시도해 주세요.'}
 };
});
const by=id=>document.getElementById(id),val=id=>by(id).value;
const lib=art.library,traitsKeys=Object.keys(lib.options);
function seeded(seed){
 const chosen={};
 for(const [k,values] of Object.entries(lib.options)){
   let hash=2166136261;
   for(const byte of new TextEncoder().encode(seed+'|'+k))hash=Math.imul(hash^byte,16777619)>>>0;
   chosen[k]=values[(hash>>>8)%values.length];
 }
 if(chosen.detail==='beard')chosen.detail='none';
 return chosen;
}
const readTraits=()=>Object.fromEntries(traitsKeys.map(k=>[k,val('attr-'+k)]));
function syncSeed(){
 const seed=val('seed').trim()||'봄바람'; by('seed').value=seed;
 for(const [k,v] of Object.entries(seeded(seed)))by('attr-'+k).value=v;
}
function codeFor(t){
 const seed=val('seed').trim()||'봄바람',initial=seeded(seed);
 return 'person('+JSON.stringify(seed)+traitsKeys.filter(k=>t[k]!==initial[k]).map(k=>', '+k+'='+JSON.stringify(t[k])).join('')+')';
}
function portrait(t,m,v){
 const k=t.style,back=v==='back', [skin,hair,light]=lib.people[k],colors={[skin]:t.skin,[hair]:t.hair,[lib.iris[k]]:t.iris,[light]:'#ffffff'};
 const group=(tr,s)=>'<g transform="'+tr+'">'+s+'</g>';
 let s=lib.plain[k+m+v].replace(/#[0-9a-fA-F]{6}/g,c=>colors[c]||c);
 s+=lib.ears[k+t.species+Number(back)].replaceAll('#fedccb',t.skin).replaceAll('#fff1cc',t.hair);
 if(!back){
   s+=group(v==='side'?'translate(16 0) scale(.86 1)':'translate(0 0)',lib.ornaments['glasses'+t.glasses]+lib.ornaments['detail'+t.detail]+lib.marks[t.gender+t.species]);
   s+=lib.ornaments['ornament'+t.ornament];
 }
 return group({soft:'scale(1)',long:'scale(.92 1.04)',wide:'scale(1.06 .96)'}[t.shape],group(t.gender==='male'?'scale(1.04 .96)':'scale(.97 1.02)',s));
}
by('make').onclick=()=>{by('who').value='custom';syncSeed();pose()};
by('roll').onclick=()=>{by('seed').value='별빛'+Math.floor(Math.random()*1000000);by('make').click()};
by('seed').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();by('make').click()}};

syncSeed();

function pose(){
 const pick=val('who'), traits=pick==='custom'?readTraits():pick==='seol'?lib.preset:null;
 by('maker').hidden=pick!=='custom';by('new-avatar').hidden=pick==='custom';
 const k=traits?traits.style:pick,m=val('mood'),v=val('view'),q=val('pose'),t=Number(val('tilt')),obj=val('object'),dress=val('wear');
 const hands=['left','right'].map(a=>['x','y','b'].map(v=>+val(a+v)));
 const back=v==='back',held=obj!=='none'&&!back,free=q==='free'&&!back&&!held;
 $('#object').disabled=back;$('#mood').disabled=$('#tilt').disabled=back;
 $('#pose option[value=free]').disabled=back;
 if(back&&q==='free'){$('#pose').value='stand';return pose()}
 $('#custom').hidden=!free;
 all('input[type=range]').forEach(n=>n.nextElementSibling.value=n.value);
 const h=q==='sit'?13:q==='fly'?-5:q==='bow'?13:0;
 const face=traits?portrait(traits,m,v):back?art.parts[k+'rear']:art.parts[k+m+v];
 let body=back?art.parts[k+'back'+q].replace('@back@',face):art.parts[k+(held?'held'+(q==='free'?'stand':q):q)].replace('@head@','<g transform="translate(0 '+h+') rotate('+t+')">'+face+'</g>');
 const costumeId=Number(k==='chiro')+''+Number(back);
 const under=(dress==='none'||dress==='scarf') && lib.defaults[k]?art.wear[costumeId+lib.defaults[k]]:'';
 const outer=dress==='none'?'':art.wear[costumeId+dress];
 body=body.replace(/(<g data-costume="(?:body|bird)">)/,'$1'+under+outer);
 all('[data-pick]').forEach(n=>{const [field,value]=n.dataset.pick.split('/');n.setAttribute('aria-pressed',val(field)===value)});
 if(held){
   if(k==='chiro'||['plant','umbrella','note','chart'].includes(obj))body=body.replace('translate(0 80) scale(.78)','translate(0 86) scale(.72)');
   body=body.replace('@prop@',art.objects[obj]);
 }
 if(traits){
   let tail=lib.tail[traits.species+Number(back)];
   if(k==='seol')tail=tail.replaceAll('#f29957',traits.hair);
   body=back?body+tail:tail+body;
 }
 let definitions=art.defs;
 if(lib.people[k]){
   const [a,b]=lib.coats[k], [a2,b2]=lib.sleeves[dress]||[a,b],skin=lib.people[k][0];
   definitions=definitions.replace(/<linearGradient.*?<\/linearGradient>/g,d=>d.includes('id="'+k+'-')?d.replaceAll(a,a2).replaceAll(b,b2).replaceAll(skin,traits?.skin||skin):d);
 }
 if(k==='sora'&&!back){
   let locks=art.lengths;
   if(traits)locks=locks.replace(/#ffedc2|#fffdef/g,c=>c==='#ffedc2'?traits.hair:'#ffffff');
   body=locks+body.replace('@lengths@','');
 }
 if(free)hands.forEach((a,j)=>{
   const [tr,d,cuff,palm]=art.arms[+(k==='chiro')+'-'+a.join('-')],dir=j*2-1;
   const shape=(path,fill,w=0)=>'<path d="'+path+'" fill="'+fill+'" stroke="'+(w?'#332332':'none')+'" stroke-width="'+w+'"/>';
   const skin=traits?.skin||lib.people[k]?.[0], cloth=(lib.sleeves[dress]||lib.coats[k])[1];
   const limb=skin?shape(d,cloth)+shape(cuff,'#fffaf0')+shape(palm,skin)+shape(d,'none',4.5):shape(d,'url(#'+k+')',4.5);
   body=body.replace('@arm'+dir+'@','<g transform="scale('+dir+' 1) '+tr+'">'+limb+'</g>');
 });
 const svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="-176 -184 352 354" width="704" height="708" stroke-linejoin="round" stroke-linecap="round"><defs>'+definitions+'</defs>'+body+'</svg>';
 $('#sample').src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg);
 $('#sample').alt=by('who').selectedOptions[0].text+' '+by('view').selectedOptions[0].text+' '+by('pose').selectedOptions[0].text;
 const code='actor('+(pick==='custom'?codeFor(traits):JSON.stringify(k))+', 300, 245, 1, "'+(back?'smile':m)+'", "'+(q==='free'?'stand':q)+'", "'+v+'"'+(!back&&t?', tilt='+t:'')+(dress!=='none'?', wear="'+dress+'"':'')+(held?', held="'+obj+'"':'')+(free?', reach=(('+hands[0].join(', ')+'), ('+hands[1].join(', ')+'))':'')+')';
 $('#code').textContent=code;by('copy-info').textContent='';
 $('#char-save').onclick=()=>download(k+'-'+q+'.svg',svg);
 $('#character').dataset.feedbackAnchor='캐릭터 작업실 · '+code;
 $('#pose-note').textContent=back?'등을 보일 때는 꼬리와 뒷면을 확인하세요.':free?(k==='chiro'?'날개는 몸에 붙도록 길이와 각도를 제한합니다.':'손이 얼굴에 가려지면 바깥쪽으로 더 뻗어 보세요.'):held?'소품을 들면 팔을 앞으로 모읍니다.':'표정과 몸짓을 바꿔 보세요.';
}
$('#controls').addEventListener('input',e=>{if(e.target.id==='seed')return;pose()});
all('[data-guest]').forEach(b=>b.onclick=()=>{
 const guest=lib.guests[Number(b.dataset.guest)];
 by('who').value='custom';by('seed').value=guest.name;by('wear').value=guest.wear;
 for(const [k,v] of Object.entries(guest.traits))by('attr-'+k).value=v;
 by('view').value='straight';by('mood').value=guest.name==='이안'?'excited':'smile';
 by('pose').value=guest.name==='하루'?'wave':'stand';by('object').value='none';by('tilt').value=0;
 pose();by('character').scrollIntoView({block:'start'});
});
by('new-avatar').onclick=()=>{by('who').value='custom';pose()};
$('#reach').onclick=()=>{if(val('view')==='back')by('view').value='straight';by('object').value='none';by('pose').value='free';pose()};
$('#reset').onclick=()=>{$('#controls').reset();syncSeed();pose()};
all('[data-choose]').forEach(b=>b.onclick=()=>{
 let [f,v]=b.dataset.choose.split('/');
 if(f==='mood'&&val('view')==='back')by('view').value='straight';
 if(f==='object'&&val('view')==='back')by('view').value='straight';
 if(f==='who'){by('controls').reset();syncSeed();by('pose').value='stand'}
 by(f).value=v;pose();by('character').scrollIntoView({block:'start'});
});
pose();
document.addEventListener('click',ev=>{
 const location=ev.target.closest('.fs-where');if(!location)return;
 const key=location.textContent.split(' · ').pop();
 if(by(key)?.classList.contains('story'))chooseStory(key);
},true);
$('#copy-code').onclick=async()=>{
 try{await navigator.clipboard.writeText($('#code').textContent);$('#copy-info').textContent='코드를 복사했습니다.'}
 catch{const range=document.createRange();range.selectNodeContents($('#code'));window.getSelection().removeAllRanges();window.getSelection().addRange(range);$('#copy-info').textContent='선택한 코드를 복사하세요.'}
}

all('[data-pick]').forEach(b=>b.onclick=()=>{
 const [key,v]=b.dataset.pick.split('/');
 if(key==='object'&&val('view')==='back')by('view').value='straight';
 by(key).value=v;

 pose();
});
const narrow=matchMedia('(max-width:760px)');
function placePortrait(){
 const parent=narrow.matches?by('controls'):$('.preview');
 if(narrow.matches) parent.querySelector('.friends').after(by('sample'));
 else parent.prepend(by('sample'));
}
narrow.addEventListener('change',placePortrait);placePortrait();
