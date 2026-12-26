#!/usr/bin/env python3
"""Transcribe a speech file with whisper-cli and compare it with the script it should say. Never downloads."""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, unicodedata
from pathlib import Path

MODEL = next(item for item in json.loads((Path(__file__).resolve().parents[1] / 'backends.json').read_text(encoding='utf-8'))
             ['backends'] if item['name'] == 'Whisper 받아쓰기 모델')


def find_model():
    hub = Path(os.environ.get('HF_HUB_CACHE') or Path(os.environ.get('HF_HOME') or Path.home() / '.cache/huggingface') / 'hub')
    path = hub / f"models--{MODEL['source'].replace('/', '--')}/snapshots/{MODEL['revision']}/{MODEL['files'][0]}"
    if not path.is_file():
        raise ValueError(f"model not found: {path}; with download approval run: hf download {MODEL['source']} "
                         f"{MODEL['files'][0]} --revision {MODEL['revision']}")
    return path


def letters(text):
    """Compare only letters and digits: Whisper's spacing and punctuation differ from the script's."""
    return [c for c in unicodedata.normalize('NFKC', text).lower() if c.isalnum()]


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1]


def check(audio, text, lang, model):
    tools = {name: shutil.which(name) for name in ('whisper-cli', 'ffmpeg')}
    if missing := [name for name, path in tools.items() if not path]:
        raise ValueError(f"{', '.join(missing)} is required")
    if not audio.is_file():
        raise ValueError(f'not a file: {audio}')
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / 'speech.wav'  # whisper-cli reads 16 kHz mono WAV
        subprocess.run([tools['ffmpeg'], '-v', 'error', '-nostdin', '-i', f'file:{audio}', '-ar', '16000', '-ac', '1', wav], check=True)
        run = subprocess.run([tools['whisper-cli'], '-m', model, '-l', lang, '-nt', '-np', '-f', wav],
                             capture_output=True, text=True, errors='replace')
    errors = [line for line in run.stderr.splitlines() if line.startswith('error:')]  # e.g. unknown --lang exits 0
    if run.returncode or errors:
        raise ValueError(f"whisper-cli failed: {' '.join(errors) or run.stderr.strip()[-300:]}")
    heard = ' '.join(run.stdout.split())
    expected = letters(text)
    return {'file': str(audio), 'heard': heard,
            'cer': round(distance(expected, letters(heard)) / max(len(expected), 1), 3)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('audio', type=Path, help='WAV, MP3 or a video with speech')
    ap.add_argument('--text', required=True, help='the exact script the audio should say')
    ap.add_argument('--lang', default='ko')
    ap.add_argument('--model', type=Path, help=f"default: {MODEL['files'][0]} in the Hugging Face cache")
    ap.add_argument('--max-cer', type=float, help='exit 1 when the character error rate is above this')
    a = ap.parse_args()
    try:
        result = check(a.audio.resolve(), a.text, a.lang, a.model or find_model())
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        ap.exit(2, f'{error}\n')
    print(json.dumps(result, ensure_ascii=False))
    return 1 if a.max_cer is not None and result['cer'] > a.max_cer else 0


if __name__ == '__main__':
    sys.exit(main())
