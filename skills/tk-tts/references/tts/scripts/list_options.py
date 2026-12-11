#!/usr/bin/env python3
"""List supported local TTS routes without importing engines, installing or downloading."""
import argparse
import importlib.util
import json
import os
import subprocess
from pathlib import Path
R=Path(__file__).resolve().parent

ENGINE = 'supertonic3-onnx'
MODEL = json.loads((R / 'supertonic3-files.json').read_text(encoding='utf-8'))
SPEAKERS = tuple(Path(name).stem for name in MODEL['files'] if name.startswith('voice_styles/'))
MODULES = ('onnxruntime', 'numpy', 'soundfile', 'cffi')
RETIRED_ENGINES = ('qwen3-mlx-5bit', 'qwen3-mlx-8bit', 'qwen3-pytorch', 'ppaso-onnx')

def missing_modules():
    root = Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache') / 'tigerkit' / 'tts'
    python = root / 'supertonic3' / 'venv' / 'bin' / 'python'
    if python.is_file():
        probe = "import importlib.util,json,sys; print(json.dumps([n for n in sys.argv[1:] if importlib.util.find_spec(n) is None]))"
        try:
            result = subprocess.run([str(python), '-B', '-c', probe, *MODULES], capture_output=True, text=True, check=True, timeout=15)
            return json.loads(result.stdout), str(python), None
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            return [], str(python), str(exc)
    missing = []
    for name in MODULES:
        try: found = importlib.util.find_spec(name) is not None
        except (ModuleNotFoundError, ValueError): found = False
        if not found: missing.append(name)
    return missing, None, None

def options(preferred=None, preferred_voice=None):
    if preferred in RETIRED_ENGINES:
        raise ValueError(f'retired TTS engine: {preferred}')
    if preferred is not None and preferred != ENGINE:
        raise ValueError(f'unsupported preferred TTS engine: {preferred}')
    if preferred_voice is not None and (preferred != ENGINE or preferred_voice not in SPEAKERS):
        raise ValueError('preferred voice is unsupported for the selected TTS engine')
    missing, python, probe_error = missing_modules()
    return [{
        'id': ENGINE,
        'model': MODEL['repository'],
        'revision': MODEL['revision'],
        'device': 'CPU',
        'platform_supported': True,
        'missing_modules': missing,
        'dependency_status': 'probe-failed' if probe_error else ('missing' if missing else 'modules-present-unverified'),
        'dependency_python': python,
        'dependency_probe_error': probe_error,
        'model_cache_status': 'not-inspected',
        'runtime_verified': False,
        'speakers': list(SPEAKERS),
        'recommended': True,
        'recommended_voice': 'F2',
        'preferred': preferred == ENGINE,
        'preferred_voice': preferred_voice,
        'disclosure_required': True,
        'disclosure_notice': '이 음성은 AI로 합성되었습니다.',
        'selection_notice': 'TTS로 생성한 음성을 포함하는 산출물에는 합성 음성 고지가 필요합니다.',
        'network_for_synthesis': False,
        'installation_or_model_download': 'requires prior approval; inspect selected manifest and cache',
        'upstream_status': 'archived',
        'maintenance_notice': 'Upstream is archived; maintenance and security fixes are unavailable.',
    }]

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preferred',metavar=ENGINE,help='Caller-resolved engine preference; does not select, install or download an engine')
    parser.add_argument('--preferred-voice',choices=SPEAKERS,help='Caller-resolved voice preference for the selected engine')
    args=parser.parse_args()
    try:
        rows=options(args.preferred,args.preferred_voice)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps({'options':rows,'note':'Module discovery is not runtime, model, pronunciation or license verification. Browser speech is a playback fallback, not an exported-audio engine.'},ensure_ascii=False,indent=2))
