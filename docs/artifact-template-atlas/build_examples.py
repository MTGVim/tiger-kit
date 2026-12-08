import argparse
import base64
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from visual_examples import render_visual

source=Path(__file__).resolve().parent
root=source.parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('evidence',type=Path)
ev=parser.parse_args().evidence.resolve()
skills=root/'skills'
art=skills/'tk-artifacts'
writer=skills/'tk-doctor/references/writing'
runs=Path(tempfile.mkdtemp(prefix='examples-', dir=ev))
sysrun=lambda script,*args: subprocess.run([sys.executable,str(script),*map(str,args)],check=True,capture_output=True,text=True)
examples={}

def report(id_, manuscript, figures=None):
    folder=runs/id_
    folder.mkdir()
    (folder/'sample.md').write_text(manuscript)
    args=['--figures',figures] if figures else []
    sysrun(writer/'scripts/build_page.py', folder/'sample.md',folder/'raw.html','--no-download',*args)
    sysrun(writer/'scripts/deliver_page.py',folder/'raw.html',folder/'index.html','--owner-skill','tk-artifacts')
    examples[id_]=(folder/'index.html').read_text()

report('explain','''# 캐시는 왜 두 번째 요청을 빠르게 할까
온실 안내 앱 · 개발 입문

## 같은 요청에서 서버를 다시 읽는 조건

> 보관한 안내가 유효하면 캐시에서 바로 읽습니다. 첫 요청과 보관 기간이 지난 뒤의 요청은 서버에서 읽습니다.

| 요청 상황 | 안내를 읽는 곳 |
| --- | --- |
| 처음 요청함 | 서버에서 읽고 캐시에 보관합니다. |
| 보관 기간 안에 다시 요청함 | 캐시에서 읽습니다. |
| 보관 기간이 지난 뒤 다시 요청함 | 서버에서 최신 값을 읽고 캐시를 갱신합니다. |
''')
report('document','''# 온실 관람 안내
시민 온실 · 입장과 이동

## 입장 시간

오전 10시부터 오후 5시까지 문을 엽니다.

## 관람 동선

1. 입구에서 안내 지도를 받아요.
2. 난간을 따라 종자 전시실로 이동해요.
3. 출구에서 관람을 마쳐요.
''')
report('decision','''# 온실 안내 영상 편집 방식
안내 화면 개정 검토

## 선택지

> 첫 방문자에게는 입구부터 차례대로 보여주는 안을 추천합니다.

| 편집안 | 방문자에게 먼저 보여주는 것 |
| --- | --- |
| 입구부터 걷기 | 실제로 따라갈 입장 경로 |
| 지도부터 시작 | 온실 전체의 동선과 위치 |

## 편집 소요 시간

:::bars
caption: 도감 예시의 편집 소요 시간
unit: 분
- 입구부터 걷기 | 3
- 지도부터 시작 | 4 | quiet
:::
''')
folder=runs/'media'
folder.mkdir()
clip=folder/'preview.mp4'
poster=folder/'poster.jpg'
audio=folder/'preview.wav'
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-f','lavfi','-i',
  'testsrc2=duration=2.5:size=192x108:rate=10','-c:v','libx264','-pix_fmt','yuv420p','-movflags','faststart',str(clip)],check=True)
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i',str(clip),'-frames:v','1',str(poster)],check=True)
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-f','lavfi','-i',
  'sine=frequency=440:sample_rate=12000:duration=0.7','-af','volume=0.15',str(audio)],check=True)
def uri(path,mime):
    return f'data:{mime};base64,'+base64.b64encode(path.read_bytes()).decode('ascii')
video_uri=uri(clip,'video/mp4')
audio_uri=uri(audio,'audio/wav')
poster_uri=uri(poster,'image/jpeg')
def svg_uri(markup):
    return 'data:image/svg+xml;base64,'+base64.b64encode(markup.encode()).decode('ascii')

greenhouse='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 270"><rect width="480" height="270" fill="#15362c"/><circle cx="355" cy="83" r="53" fill="#f8ce7a"/><path d="M0 233L135 80l99 109 86-65 160 95v51H0" fill="#537f65"/><path d="M69 224V124L235 25l166 99v100Z M96 223v-88l139-85 140 85v88 M235 50v174M96 136h279" fill="none" stroke="#e3f5db" stroke-width="4"/><path d="M190 270l28-105h40l32 105" fill="#86a57c"/></svg>'
still_uri=svg_uri(greenhouse)


sysrun(art/'references/video/scripts/make_feedback_player.py','--video',clip,'--poster','poster.jpg',
       '--output',folder/'player.html','--title','온실 안내 영상','--writing-root',writer)
video=(folder/'player.html').read_text()
for src,dest in [('preview.mp4',video_uri),('poster.jpg',poster_uri)]:
    for attr in ("src", "href", "poster"):
        video=video.replace(f'{attr}="{src}"',f'{attr}="{dest}"')
examples['video']=video

figures=runs/'fragments'
figures.mkdir()
manifest=dict(metrics=['time','tokens'],baseline='baseline',ratio_note='대조군 ×1.0',candidates=[
    dict(id='a',name='입구부터 걷기',rank=1,metrics=dict(time='3분 00초',tokens='8,000개'),measured=dict(time=180,tokens=8000),
         media=dict(kind='video',src='preview.mp4',poster=poster_uri)),
    dict(id='baseline',name='무스킬 대조군',metrics=dict(time='4분 00초',tokens='10,000개'),measured=dict(time=240,tokens=10000))])
(figures/'gallery.json').write_text(json.dumps(manifest,ensure_ascii=False))
fragment=sysrun(art/'scripts/open_comparison.py',figures/'gallery.json').stdout
(figures/'cards.html').write_text(fragment.replace('data-media-src="preview.mp4"',f'data-media-src="{video_uri}"').replace('href="preview.mp4"',f'href="{video_uri}"'))
report('gallery','# 온실 안내 영상 비교\n제작 비교 · 계측 요약\n\n## 기법별 비교\n\n[[figure:cards]]\n',figures)
(figures/'sound.html').write_text(f'<div><audio data-tk-audio-player data-media-src="{audio_uri}" preload="none" aria-label="재생 예제"></audio></div>')
report('audio','# 온실의 아침\n플레이어 검토 · 0.7초 테스트 음원\n\n## 미리 듣기\n\n[[figure:sound]]\n',figures)

layout_samples={row['id']:row for row in json.loads((source/'layouts.json').read_text())}
for name, title, description, markup in [
    ('diagram','예약 취소와 빈자리 안내','대기 명단 확인 결과에 따라 안내 또는 공개 예약으로 이어집니다.',(source/'diagram.html').read_text()),
    ('whiteboard','공방 안내 동선','방문자가 막힌 위치와 그 위치에서 시험할 안내를 연결합니다.',(source/'whiteboard.html').read_text()),
    ('static-visual','온실 수업 자료','슬라이드에는 공간 전체를, 배부 자료에는 요소 사이의 관계를 담습니다.',
      '<div class="tk-visual-stack"><figure><img width="480" height="270" src="'+still_uri+'" alt="온실 입구를 배경으로 한 발표용 슬라이드"><figcaption>발표 슬라이드</figcaption></figure><figure>'+render_visual(layout_samples['image-layout-hub-spoke'])+'<figcaption>배부용 관계도</figcaption></figure></div>'),
    ('atlas','잎을 보고 식물 찾기','잎 모양으로 온실 식물을 찾아보세요.',(source/'knowledge.html').read_text()),
]:
    (figures/f'{name}.html').write_text(markup)
    report(name,f'# {title}\n{description}\n\n## { {"diagram":"안내 절차","whiteboard":"방문 동선","static-visual":"자료 미리보기","atlas":"식물 찾아보기"}[name] }\n\n[[figure:{name}]]\n',figures)

blind=runs/'blind'
blind.mkdir()
spec={'study_id':'atlas-blind','version':'1','seed':'fixture','title':'온실 입구 안내 비교',
 'transformations':['같은 안내 조건에서 비교합니다.'],
 'candidates':[{'id':'sample-a','name':'후보 기법 하나'},{'id':'sample-b','name':'후보 기법 둘'}],
 'items':[{'id':'route','title':'길 찾기','description':'첫 방문자가 입구를 찾기 쉬운 설명을 선택합니다.'}],
 'outputs':[{'item_id':'route','candidate_id':'sample-a','kind':'text','text':'현관에서 안내판을 따라 온실까지 이동합니다.'},
            {'item_id':'route','candidate_id':'sample-b','kind':'text','text':'안내 데스크 왼편 통로의 끝에 온실 입구가 있습니다.'}]}
(blind/'manifest.json').write_text(json.dumps(spec,ensure_ascii=False))
builder=art/'references/blind-comparison/scripts/build_gallery.py'
for name,mode in [('blind-score','gallery'),('versus','versus')]:
    sysrun(builder,'build',blind/'manifest.json','--output',blind/name,'--evidence-dir',blind/(name+'-evidence'),
           '--mode',mode,'--answer-key','separate')
    examples[name]=(blind/name/'gallery.html').read_text()

library_items=[]
for index, (title,kind,project) in enumerate([
        ('온실 입구에서 종자 전시실까지','videos','온실 안내'),
        ('물 한 방울이 잎에 닿기까지','motions','과학 수업'),
        ('잎을 보고 식물 찾기','atlases','온실 안내')],1):
    library_items.append({'id':f'{kind}/demo-{index}','title':title,'type':kind,'entryUrl':'#library',
                          'project':project,'trashed':False,'created':'2026-12-01','updated':'2026-12-07',
                          'thumbnailUrl':still_uri if index==1 else ''})
import runpy
library_builder=runpy.run_path(str(art/'scripts/artifact_library.py'))
examples['library']=library_builder['library_page'](json.dumps({'items':library_items,'warnings':[]},ensure_ascii=False))

motion=runs/'motion'
motion.mkdir()
(motion/'scene.html').write_text((source/'motion-scene.html').read_text())
sysrun(art/'references/motion/scripts/make_studio.py','--source',motion/'scene.html',
       '--output',motion/'index.html','--format','explainer-default')
examples['motion']=(motion/'index.html').read_text()
picker=runs/'picker'
picker.mkdir()
(picker/'preview.html').write_text('<!doctype html><html lang="ko"><meta charset="utf-8"><title>온실 안내 화면 시안</title><main>'+greenhouse+'</main></html>')
for name, colors in {'baseline':('#15362c','#f8ce7a'), 'editorial':('#264769','#d5edfa'), 'map':('#563c65','#ffdbb6')}.items():
    (picker/f'{name}.svg').write_text(greenhouse.replace('#15362c',colors[0]).replace('#f8ce7a',colors[1]))

manifest={'title':'온실 안내 화면 시안','lede':'기준 화면과 비교해 각 시안을 유지하거나 제외합니다.','items':[
    {'id':'baseline','name':'현재 안내','href':'preview.html#baseline','thumb':'baseline.svg','diff':'현재 입구 안내 화면','baseline':True},
    {'id':'editorial','name':'큰 제목과 짧은 안내','href':'preview.html#editorial','thumb':'editorial.svg','diff':'첫 화면에서 목적지를 강조합니다.','misfit':'상세 정보는 다음 화면에서 확인해야 합니다.'},
    {'id':'map','name':'동선 카드','href':'preview.html#map','thumb':'map.svg','diff':'관람 동선을 단계별로 보여 줍니다.','misfit':'통로가 바뀌면 카드를 갱신해야 합니다.'},
]}
(picker/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False))
sysrun(writer/'scripts/build_variant_gallery.py',picker/'manifest.json',picker/'index.html')
picker_page=(picker/'index.html').read_text()
for asset in picker.glob('*.svg'):
    picker_page=picker_page.replace(f'src="{asset.name}"',f'src="{svg_uri(asset.read_text())}"')
for name in ('baseline','editorial','map'):
    panel=(picker/'preview.html').read_text()
    picker_page=picker_page.replace(f'href="preview.html#{name}"',f'href="data:text/html;base64,{base64.b64encode(panel.encode()).decode()}"')
examples['picker']=picker_page
(ev/'latest-examples').write_text(str(runs))
(ev/'actual-examples.json').write_text(json.dumps(examples,ensure_ascii=False))
print('Actual examples:',', '.join(examples))
