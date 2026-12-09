import argparse
import base64
import gzip
import json
from pathlib import Path
import re
import runpy

from visual_examples import render_visual

source=Path(__file__).resolve().parent
root=source.parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('evidence',type=Path)
args=parser.parse_args()
p=args.evidence.resolve()
samples=json.loads((source/'samples.json').read_text())+json.loads((source/'layouts.json').read_text())
examples=json.loads((p/'actual-examples.json').read_text())
runs=Path((p/'latest-examples').read_text())
media=runs/'media'
get_uri=lambda path,mime: f'data:{mime};base64,'+base64.b64encode(path.read_bytes()).decode("ascii")

def stable_fixture_video():
    page=examples['video']
    for name,mime in [('preview.mp4','video/mp4'),('poster.jpg','image/jpeg')]:
        asset=get_uri(media/name,mime)
        attr={'preview.mp4':'video_url','poster.jpg':'poster_url'}[name]
        page=re.sub('("'+attr+'":\\s*)'+json.dumps(name),lambda m:m[1]+json.dumps(asset),page)
    return page

examples['video']=stable_fixture_video()
A='skills/tk-artifacts/'
W='skills/tk-artifacts/references/html/'
ctl=runpy.run_path(str(root/W/'scripts/html_controls.py'))
shared_components=ctl['component_assets']()
report=[W+'scripts/build_page.py',W+'assets/page.css']
index={
 'explain':('문서',[A+'references/explanation/workflow.md',*report]),
 'decision':('문서',[W+'references/renderer-contract.md',*report]),
 'document':('문서',[A+'references/local-html.md',*report]),
 'diagram':('문서',[A+'references/local-html.md',A+'references/image/references/layouts.md']),
 'whiteboard':('문서',[A+'references/local-html.md',W+'references/html-output.md']),
 'gallery':('비교',[A+'references/open-comparison.md',A+'scripts/open_comparison.py']),
 'blind-score':('비교',[A+'references/blind-comparison/workflow.md',A+'references/blind-comparison/assets/gallery.html']),
 'versus':('비교',[A+'references/blind-comparison/references/versus.md',A+'references/blind-comparison/assets/versus.css']),
 'atlas':('문서',[A+'references/atlas/workflow.md',A+'references/atlas/references/design.md']),
 'video':('미디어',[A+'references/video/scripts/feedback-player-template.html',W+'assets/media-playback.js']),
 'audio':('미디어',[A+'references/audio/references/workflow.md',W+'assets/media-playback.js']),
 'motion':('미디어',[A+'references/motion/scripts/studio.html',A+'references/motion/scripts/make_studio.py']),
 'picker':('관리',[W+'scripts/build_variant_gallery.py',A+'references/backend-selection.md']),
 'library':('관리',[A+'references/library.md',A+'scripts/library.html']),
 'static-visual':('미디어',[A+'references/image/workflow.md',A+'references/backend-selection.md']),
}
if not (root/index['audio'][1][0]).exists():
    index['audio']=('미디어',[A+'SKILL.md',W+'assets/media-playback.js'])
theme_adapter="""<style>
html[data-atlas-embedded]:not([data-atlas-expanded]) .fs-reading-controls,
html[data-atlas-embedded]:not([data-atlas-expanded]) .versus-management{visibility:hidden}
html[data-atlas-flow]:not([data-atlas-expanded]){--tk-dock-clearance:16px;height:auto;min-height:0;overflow:visible}
html[data-atlas-flow]:not([data-atlas-expanded]) body{height:auto;min-height:0;overflow:visible}
html[data-atlas-flow=motion]:not([data-atlas-expanded]) #preview{height:auto;aspect-ratio:16/9}
html[data-atlas-flow=video]:not([data-atlas-expanded]) #frameWrap{--preview-height:22rem}
html[data-atlas-flow=versus]:not([data-atlas-expanded]) :is(main,main>section,.sample-grid,.sample-content,#versus-stages,#summary){height:auto;max-height:none;overflow:visible}
html[data-atlas-flow=versus]:not([data-atlas-expanded]) .sample-grid{grid-template-rows:none;grid-auto-rows:auto}
html[data-atlas-flow=versus]:not([data-atlas-expanded]) .sample{height:auto}
html[data-atlas-flow=versus]:not([data-atlas-expanded]) #versus-stages{flex-wrap:wrap}
</style><script>
const atlasRoot=document.documentElement;
new ResizeObserver(()=>{
  if(!atlasRoot.hasAttribute('data-atlas-expanded')){
    const {height}=document.body.getBoundingClientRect();
    parent.postMessage({atlasHeight:Math.ceil(Math.max(height,document.body.scrollHeight))},'*');
  }
}).observe(document.body);
document.addEventListener('click',event=>{
  if(event.defaultPrevented||event.button)return;
  const link=event.target.closest('a[href^="#"]');
  if(!link)return;
  // A bare hash in srcdoc resolves against the outer Atlas URL.
  event.preventDefault();
  const target=document.getElementById(link.hash.slice(1));
  if(!target)return;
  if(!target.hasAttribute('tabindex')){
    target.tabIndex=-1;
    target.addEventListener('blur',()=>target.removeAttribute('tabindex'),{once:true});
  }
  target.focus({preventScroll:true});
  if(atlasRoot.hasAttribute('data-atlas-expanded'))target.scrollIntoView({block:'start'});
  else parent.postMessage({atlasAnchor:target.getBoundingClientRect().top},'*');
});
addEventListener('message',event=>{
  if(event.source!==parent||!['light','dark','system'].includes(event.data?.atlasTheme))return;
  const root=document.documentElement,choice=event.data.atlasTheme;
  root.toggleAttribute('data-atlas-expanded',event.data.atlasExpanded===true);
  if(window.__tigerkitTheme)window.__tigerkitTheme.apply(choice);
  else if(choice==='system')delete root.dataset.theme;
  else root.dataset.theme=choice;
});</script>"""
entries=[]
for sample in samples:
    id_=sample['id']
    if id_ in index:
        category,sources=index[id_]
    else:
        group,kind,name=sample['route'].split('/')
        folder={'layout':'layouts','preset':'presets'}[kind]
        reference=A+f'references/{group}/references/{folder}/{name}.md'
        category,sources=sample['category'],[reference]
    assert all((root/source).is_file() for source in sources), (id_,sources)
    actual=examples.get(id_)
    if actual and (not ctl['has_delivery_shell'](actual) or actual.count(shared_components) != 1):
        raise ValueError(f'{id_}: 공용 전달 셸로 예시를 다시 생성해야 합니다.')
    if actual:
        attributes = f' data-atlas-embedded data-atlas-flow="{id_}"'
        embedded = re.sub(r'<html\b', '<html'+attributes, actual, count=1, flags=re.I)
        value = base64.b64encode(gzip.compress(embedded.replace('</body>',theme_adapter+'</body>',1).encode(),mtime=0)).decode()
    else:
        value = render_visual(sample)
    assert actual or not re.search(r'<script\b|\son[a-z]+\s*=',value,re.I)
    entries.append({'id':id_,'title':sample['title'],'category':category,'sources':sources,
                    'example':value,'kind':bool(actual)})
assert len(entries)==len({r['id'] for r in entries})==48
data=json.dumps(entries,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
raw=(source/'atlas.template').read_text().replace('ATLAS_DATA',data)
delivered=ctl['assemble_delivery_shell'](raw,owner='tk-artifacts',source=None,version_source='tigerkit-template-atlas-entry-ids-v1')
(p/'artifact-template-atlas.html').write_text(delivered)
print(len(entries),sum(r['kind'] for r in entries),'bytes',len(delivered.encode()))
