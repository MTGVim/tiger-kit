#!/usr/bin/env python3
"""Measure levels, silences, sharp rises and beat phase of audio or video files with ffmpeg."""
import argparse, json, math, re, shutil, subprocess, sys
from pathlib import Path

HOP = .01            # seconds per level sample
FLOOR = -80.0        # dBFS used for digital silence
SILENCE_DB, SILENCE_S = -50, .5


def levels(path):
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg: raise ValueError('ffmpeg is required')
    if not path.is_file(): raise ValueError('not a file')
    chain = ('ebur128=peak=true:framelog=verbose,aresample=48000:first_pts=0,asetnsamples=n=480:p=0,'
             'astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-')
    run = subprocess.run([ffmpeg, '-hide_banner', '-nostdin', '-loglevel', 'level+info', '-i', f'file:{path}', '-map', '0:a:0', '-vn',
                          '-af', chain, '-f', 'null', '-'],
                         capture_output=True, text=True, errors='replace')
    values = [float(v) for v in re.findall(r'RMS_level=(\S+)', run.stdout)]
    errors = [line.strip() for line in run.stderr.splitlines() if re.search(r'\[(error|fatal)\]', line)]
    if run.returncode or not values: raise ValueError((errors or ['no audio samples'])[0])
    summary = run.stderr[run.stderr.rfind('Summary:'):]
    loud = [re.search(p, summary) for p in (r'I:\s+(\S+) LUFS', r'Peak:\s+(\S+) dBFS')]
    loud = [float(m[1]) if m else -math.inf for m in loud]
    # ebur128 reports -70 LUFS or -inf when nothing could be measured
    return [max(FLOOR, v) if math.isfinite(v) else FLOOR for v in values], [v if v > -70 else None for v in loud], errors


def mean_db(part):
    return 10 * math.log10(sum(10 ** (v / 10) for v in part) / len(part))


def beat(rise, bpm):
    """Tempo near bpm and the two beat grids that collect the most level rise."""
    average = sum(rise) / len(rise)
    if not average: return None
    near = [a / 2 + b + c / 2 for a, b, c in zip([0] + rise, rise, rise[1:] + [0])]  # tolerate one hop of jitter

    def grids(tempo, part):
        gap = 60 / tempo / HOP
        for phase in range(min(math.ceil(gap), len(part))):
            hits = [part[int(phase + k * gap)] for k in range(int((len(part) - 1 - phase) / gap) + 1)]
            yield sum(hits) / len(hits), phase

    # Find the tempo in the busiest 30 s, then double the window and halve the step so long files do not drift.
    size, tempo, unit, steps = round(30 / HOP), bpm, .001, sorted(range(-20, 21), key=abs)
    start = max(range(0, max(1, len(near) - size + 1), 100), key=lambda i: sum(near[i:i + size]))
    while True:
        part = near[max(0, start):start + size]
        tempo = max((tempo * (1 + unit * i) for i in steps), key=lambda t: max(grids(t, part)))  # ties keep the tempo
        if len(part) == len(near): break
        start, size, unit, steps = start - size // 2, size * 2, unit / 2, (0, -1, 1, -2, 2)
    gap, found = 60 / tempo / HOP, []
    for score, phase in sorted(grids(tempo, near), reverse=True):
        if all(5 < abs(phase - f['first'] / HOP) < gap - 5 for f in found):
            found.append({'first': round(phase * HOP, 2), 'contrast': round(score / average / 2, 1)})
        if len(found) == 2: break
    return {'bpm': round(tempo, 2), 'interval': round(gap * HOP, 5), 'grids': found}


def measure(path, step, bpm):
    db, (lufs, peak), errors = levels(path)
    size = max(1, round(step / HOP))
    silences, start = [], None
    for i, v in enumerate(db + [0]):
        if v < SILENCE_DB and i < len(db): start = i if start is None else start
        elif start is not None:
            if (i - start) * HOP >= SILENCE_S: silences.append([round(start * HOP, 2), round(i * HOP, 2)])
            start = None
    rise = [0] + [max(0, b - max(a, -60)) for a, b in zip(db, db[1:])]
    peaks = []
    for i in sorted(range(len(rise)), key=lambda i: -rise[i]):
        if len(peaks) == 12 or rise[i] < 6: break
        if all(abs(i - j) > 10 for j in peaks): peaks.append(i)
    result = {'path': str(path), 'seconds': round(len(db) * HOP, 2), 'lufs': lufs, 'true_peak_db': peak, 'step': size * HOP,
              'levels_db': [round(mean_db(db[i:i + size])) for i in range(0, len(db), size)],
              'silences': silences, 'rises': [[round(i * HOP, 2), round(rise[i])] for i in sorted(peaks)]}
    if errors: result['error'] = errors[0]  # ffmpeg skipped damaged data; the numbers cover the rest
    if bpm: result['beat'] = beat(rise, bpm)
    return result


def show(r):
    lufs, peak = ['측정 불가' if v is None else v for v in (r['lufs'], r['true_peak_db'])]
    print(f"{r['path']}\n길이 {r['seconds']}초 · 통합 {lufs} LUFS · 최대 {peak} dBTP")
    print(f"{r['step']:g}초 구간별 크기(dB):")
    for i in range(0, len(r['levels_db']), 20):
        print(f"  {i * r['step']:g}초 " + ' '.join(map(str, r['levels_db'][i:i + 20])))
    print(f"무음({SILENCE_DB}dB 미만 {SILENCE_S}초 이상): " + (', '.join(f'{a}~{b}' + (' 끝까지' if b >= r['seconds'] else '') for a, b in r['silences']) or '없음'))
    print('갑자기 커지는 시각(+dB): ' + (', '.join(f'{t}(+{d})' for t, d in r['rises']) or '없음'))
    if r.get('beat'):
        b = r['beat']
        print(f"박자 {b['bpm']} BPM · 간격 {b['interval']}초 · 첫 박 후보 " + ', '.join(f"{g['first']}초({g['contrast']}배)" for g in b['grids'])
              + ('' if b['grids'][0]['contrast'] >= 2 else ' · 뚜렷한 박자 없음'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='+', type=Path)
    parser.add_argument('--step', type=float, default=.5, help='seconds per level value (default 0.5)')
    parser.add_argument('--bpm', type=float, help='requested tempo; report the tempo found within 2%% of it and the first beat')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    if not HOP <= args.step <= 3600: parser.error('--step must be between 0.01 and 3600')
    if args.bpm is not None and not 20 <= args.bpm <= 300: parser.error('--bpm must be between 20 and 300')
    failed, results = 0, []
    for path in args.files:
        try:
            results.append(measure(path, args.step, args.bpm))
            error = results[-1].get('error')
        except (ValueError, OSError) as reason: error = reason
        if error:
            failed = 1
            print(f'{path}: {error}', file=sys.stderr)
    if args.json: print(json.dumps(results, ensure_ascii=False))
    else:
        for r in results: show(r)
    return failed


if __name__ == '__main__':
    raise SystemExit(main())
