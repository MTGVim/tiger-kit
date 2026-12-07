#!/usr/bin/env python3
"""Pinned Supertonic 3 Korean narration, CPU with F1 as the direct CLI compatibility default."""
from __future__ import annotations

import argparse
import contextlib
import copy
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import re
import sys

import tts_common as common
from speech_rate import minimum_seconds

VOICE_STYLES = {'F1': 'voice_styles/F1.json', 'F2': 'voice_styles/F2.json'}


def manifest():
    data = json.loads(Path(__file__).with_name('supertonic3-files.json').read_text(encoding='utf-8'))
    if (data['repository'] != 'supertone-oss-archive/supertonic-3'
            or data['revision'] != 'aafc6e32416a594460b32413efc49d7fe4ce6d46'
            or data['code_revision'] != '1e9799e964ea4c0dad7cde993b65c3c813a7b373'):
        raise ValueError('unreviewed Supertonic 3 source')
    for name, digest in data['files'].items():
        if Path(name).is_absolute() or '..' in Path(name).parts or not re.fullmatch('[0-9a-f]{64}', digest):
            raise ValueError('invalid pinned Supertonic 3 file manifest')
    if any(name not in data['files'] for name in VOICE_STYLES.values()):
        raise ValueError('Supertonic 3 manifest is missing a supported voice style')
    base = f"https://raw.githubusercontent.com/supertone-oss-archive/supertonic/{data['code_revision']}"
    if data['file_urls'] != {'runtime/helper.py': base + '/py/helper.py', 'runtime/LICENSE': base + '/LICENSE'}:
        raise ValueError('unreviewed Supertonic 3 runtime URLs')
    return data


def verify_runtime(data):
    for name in ['numpy', 'soundfile', 'cffi', 'onnxruntime']:
        if importlib.util.find_spec(name) is None:
            raise ModuleNotFoundError(name=name)
    for name, expected in data['dependencies'].items():
        actual = importlib.metadata.version(name)
        if actual != expected:
            raise ValueError(f'use pinned {name}: actual={actual}, expected={expected}; restore with this venv Python -m pip install {name}=={expected} after installation approval')


def load_runtime(root):
    # Only the already hash-verified snapshot helper may execute, never a parent runtime.
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('_tigerkit_supertonic3_runtime', root / 'runtime/helper.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def selected_manifest(data, voice):
    if voice not in VOICE_STYLES:
        raise ValueError('unsupported Supertonic 3 voice')
    selected = copy.deepcopy(data)
    style = VOICE_STYLES[voice]
    selected['files'] = {name: digest for name, digest in data['files'].items()
                         if name not in VOICE_STYLES.values() or name == style}
    optional = tuple(name for name in VOICE_STYLES.values() if name != style)
    return selected, optional


def synthesize(root, text_file, output, voice='F1'):
    selected, optional = selected_manifest(manifest(), voice)
    data = common.verify(root, selected, optional)
    verify_runtime(data)
    rows, output = common.script_inputs(text_file, output)
    before, limits = common.cache_inventory()
    cache = common.configure_runtime(root)
    import numpy as np
    import soundfile  # Check native audio dependencies before loading model weights.

    helper = load_runtime(root)
    model = helper.load_text_to_speech(str(root / 'onnx'), use_gpu=False)
    if any(session.get_providers() != ['CPUExecutionProvider'] for session in
           [model.dp_ort, model.text_enc_ort, model.vector_est_ort, model.vocoder_ort]):
        raise ValueError('Supertonic 3 requires CPUExecutionProvider only')
    rate = model.sample_rate
    if rate != 44100:
        raise ValueError('invalid Supertonic 3 sample rate')
    style = helper.load_voice_style([str(root / VOICE_STYLES[voice])])
    parts, trimmed, chunk_count = [], 0.0, 0
    length_rows = []
    for row in rows:
        chunks = []
        for chunk in helper.chunk_text(row, max_len=120):
            audio, duration = model.batch([chunk], ['ko'], style, total_step=8, speed=1.05)
            samples = np.asarray(audio, dtype=np.float32)
            duration = np.asarray(duration).reshape(-1)
            if (samples.ndim != 2 or samples.shape[0] != 1 or not np.isfinite(samples).all()
                    or duration.size != 1 or not np.isfinite(duration[0]) or duration[0] <= 0):
                raise ValueError('invalid Supertonic 3 audio or duration')
            frames = int(float(duration[0]) * rate)
            if not 0 < frames <= samples.shape[1]:
                raise ValueError('Supertonic 3 duration exceeds decoded audio or is empty')
            if chunks:
                chunks.append(np.zeros(round(.3 * rate), dtype=np.float32))
            # Crop each native chunk before joining, so decoder padding cannot truncate later speech.
            chunks.append(samples[0, :frames])
            chunk_count += 1
        if not chunks:
            raise ValueError('Supertonic 3 produced no text chunks')
        samples, removed = common.trim_leading_silence(np.concatenate(chunks), rate)
        count = len(re.findall('[가-힣]', row))
        # The normalized Korean narration must not be accepted when its decoded speech is too short.
        minimum = minimum_seconds(count)
        windows = [samples[i:i+max(1,rate//50)] for i in range(0,len(samples),max(1,rate//50))]
        rms = [float(np.sqrt(np.mean(w*w))) for w in windows]
        active = [i for i,v in enumerate(rms) if v >= max(32/32768,max(rms,default=0)*.015)]
        seconds = min(len(samples)/rate, (active[-1]-active[0]+1)*.02) if active else 0.
        if not count or seconds < minimum:
            raise ValueError(f'sentence {len(parts)+1} too short: {seconds:.2f}s < {minimum:.2f}s; regenerate before delivery')
        length_rows.append({'sentence':len(parts)+1,'syllables':count,'active_seconds':seconds,'minimum_seconds':minimum})
        parts.append(samples)
        trimmed += removed
    import statistics
    median = statistics.median(r['syllables']/r['active_seconds'] for r in length_rows)
    for row in length_rows:
        if row['syllables']/row['active_seconds'] > median*1.25:
            raise ValueError(f"sentence {row['sentence']} exceeds median speech rate by 25%; regenerate or use bounded time stretching")
    samples = np.concatenate(parts)
    common.write_audio(samples, rate, output)
    return {'path': str(output), 'duration_seconds': len(samples) / rate,
            'trimmed_leading_seconds': trimmed, 'engine': 'supertonic3-onnx', 'device': 'cpu',
            'speaker': voice, 'sentence_count': len(rows), 'native_chunk_count': chunk_count,
            'total_step': 8, 'speed': 1.05, 'length_gate_pass': True, 'length_gate_sentences': length_rows, 'revision': data['revision'],
            'code_revision': data['code_revision'], 'human_action': 'listen',
            **common.disclosure_fields(data['disclosure_notice']),
            **common.memory_metrics(), **common.cache_report(before, limits, cache)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-dir', type=Path)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--cache-status', action='store_true', help='Inspect pinned model files without loading the runtime')
    parser.add_argument('--voice', choices=tuple(VOICE_STYLES), default='F1',
                        help='Supertonic 3 voice style; defaults to the existing F1 path')
    parser.add_argument('--text-file', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.cache_status and (args.download or args.verify or args.text_file or args.output):
        parser.error('--cache-status is read-only and cannot be combined with other operations')
    before, limits = common.cache_inventory()
    owned = None
    try:
        data = manifest()
        selected, optional = selected_manifest(data, args.voice)
        cache = Path(os.environ.get('XDG_CACHE_HOME', str(Path.home() / '.cache'))) / 'tigerkit/tts/supertonic3'
        root = args.model_dir or cache / 'snapshots' / data['revision']
        if args.cache_status:
            missing = [name for name in selected['files'] if not (root / name).exists()]
            if not missing:
                common.verify(root, selected, optional)
            elif root.resolve() != root.absolute():
                raise ValueError('unsafe model directory')
            print(json.dumps({'status': 'missing' if missing else 'verified',
                              'revision': data['revision'], 'model_bytes': data['model_bytes'],
                              'model_dir': str(root), 'speaker': args.voice}))
            return 0
        owned = common.runtime_cache(root)
        if args.verify or args.text_file or args.output:
            verify_runtime(data)
        if args.download:
            common.download(root, selected, optional)
        if args.verify:
            common.verify(root, selected, optional)
            print(json.dumps({'verified_files': len(selected['files']), 'revision': data['revision'], 'speaker': args.voice}))
        if args.text_file or args.output:
            if not args.text_file or not args.output:
                raise ValueError('text-file and output are required together')
            with contextlib.redirect_stdout(sys.stderr):
                result = synthesize(root, args.text_file, args.output, args.voice)
            print(json.dumps(result, ensure_ascii=False))
        elif not args.verify and not args.download:
            raise ValueError('select verify, download or synthesis')
        return 0
    except Exception as exc:
        detail = str(exc) if isinstance(exc, ValueError) else 'Supertonic 3 unavailable; no audio accepted'
        if isinstance(exc, ModuleNotFoundError) and isinstance(exc.name, str) and re.fullmatch(r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*', exc.name, flags=re.ASCII):
            detail = 'missing runtime module: ' + exc.name
        print(json.dumps({'narration_status': 'unavailable', 'error': type(exc).__name__,
                          'detail': detail, **common.cache_report(before, limits, owned)}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
