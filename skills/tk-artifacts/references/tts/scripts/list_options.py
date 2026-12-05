#!/usr/bin/env python3
"""List supported local TTS routes without importing engines, installing or downloading."""
import argparse,importlib.util,json,platform,os,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent

ROUTES = [
        ('qwen3-mlx-5bit','mlx-files.json','Apple Silicon / Metal',['mlx','mlx_audio','soundfile'],['sohee','serena']),
        ('ppaso-onnx','ppaso-files.json','CPU',['onnxruntime','mecab','soundfile'],['model voice']),
        ('supertonic3-onnx','supertonic3-files.json','CPU',['onnxruntime','numpy','soundfile','cffi'],['F1','F2']),
        ('qwen3-mlx-8bit','mlx-8bit-files.json','Apple Silicon / Metal',['mlx','mlx_audio','soundfile'],['sohee','serena']),
        ('qwen3-pytorch','qwen3-files.json','CUDA / MPS / CPU',['torch','qwen_tts','soundfile'],['sohee','serena'])]

CACHE_DIRS = {'qwen3-mlx-5bit':'mlx','qwen3-mlx-8bit':'mlx','qwen3-pytorch':'qwen3','ppaso-onnx':'ppaso','supertonic3-onnx':'supertonic3'}

def missing_modules(engine, modules):
    root = Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache') / 'tigerkit' / 'tts'
    python = root / CACHE_DIRS[engine] / 'venv' / 'bin' / 'python'
    if python.is_file():
        probe = "import importlib.util,json,sys; print(json.dumps([n for n in sys.argv[1:] if importlib.util.find_spec(n) is None]))"
        try:
            result = subprocess.run([str(python), '-B', '-c', probe, *modules], capture_output=True, text=True, check=True, timeout=15)
            return json.loads(result.stdout), str(python), None
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            return [], str(python), str(exc)
    missing = []
    for name in modules:
        try: found = importlib.util.find_spec(name) is not None
        except (ModuleNotFoundError, ValueError): found = False
        if not found: missing.append(name)
    return missing, None, None

def options(preferred=None, preferred_voice=None):
    if preferred is not None and preferred not in {row[0] for row in ROUTES}:
        raise ValueError('unsupported preferred TTS engine')
    if preferred_voice is not None:
        route = next((row for row in ROUTES if row[0] == preferred), None)
        if route is None or preferred_voice not in route[4]:
            raise ValueError('preferred voice is unsupported for the selected TTS engine')
    apple=platform.system()=='Darwin' and platform.machine()=='arm64';rows=[]
    for id,file,device,modules,speakers in ROUTES:
        d=json.loads((R/file).read_text());missing,python,probe_error=missing_modules(id,modules)
        rows.append({'id':id,'model':d['repository'],'revision':d['revision'],'device':device,'platform_supported':apple if 'mlx' in id else True,'missing_modules':missing,'dependency_status':'probe-failed' if probe_error else ('missing' if missing else 'modules-present-unverified'),'dependency_python':python,'dependency_probe_error':probe_error,'model_cache_status':'not-inspected','runtime_verified':False,'speakers':speakers,'recommended':id=='supertonic3-onnx','recommended_voice':'F1' if id=='supertonic3-onnx' else None,'preferred':id==preferred,'preferred_voice':preferred_voice if id==preferred else None,'disclosure_required':True,'disclosure_notice':'이 음성은 AI로 합성되었습니다.','selection_notice':'TTS로 생성한 음성을 포함하는 산출물에는 합성 음성 고지가 필요합니다.','network_for_synthesis':False,'installation_or_model_download':'requires prior approval; inspect selected manifest and cache'})
        if id=='supertonic3-onnx':
            rows[-1].update({'upstream_status':'archived','maintenance_notice':'Upstream is archived; maintenance and security fixes are unavailable.'})
    return rows
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preferred',choices=[row[0] for row in ROUTES],help='Caller-resolved engine preference; does not select, install or download an engine')
    parser.add_argument('--preferred-voice',choices=sorted({voice for row in ROUTES for voice in row[4] if voice != 'model voice'}),help='Caller-resolved voice preference for the selected engine')
    args=parser.parse_args()
    try:
        rows=options(args.preferred,args.preferred_voice)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps({'options':rows,'note':'Module discovery is not runtime, model, pronunciation or license verification. Browser speech is a playback fallback, not an exported-audio engine.'},ensure_ascii=False,indent=2))
