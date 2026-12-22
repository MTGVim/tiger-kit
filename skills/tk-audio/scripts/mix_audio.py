#!/usr/bin/env python3
"""Mix narration, music and sound effects from a JSON timeline into one 48 kHz stereo WAV with ffmpeg.

{"duration_s": 40, "lufs": -14, "true_peak_db": -1.5,
 "voice": {"path": "narration.wav", "gain_db": 0},
 "music": {"path": "music.wav", "from_s": 0, "gain_db": -10, "duck_db": 8, "fade_in_s": 0, "fade_out_s": 1},
 "effects": [{"path": "impact.wav", "hit_s": 12.5, "gain_db": -6, "pan": 0}]}

voice, music and effects are each optional. Paths are relative to the JSON file. The voice file starts at 0 s.
The music plays once from from_s, is duck_db quieter while the voice speaks, and fades out where its sound ends.
hit_s puts the loudest moment of an effect at that time; start_s puts the start of its file there.
Defaults: gain_db 0, true_peak_db -1.5, from_s 0, duck_db 8, fade_in_s 0, fade_out_s 1, pan 0 (-1 left, 1 right).
Without lufs the overall level stays as it is and only peaks above true_peak_db are limited."""
import argparse, json, math, os, subprocess, sys, tempfile
from array import array
from pathlib import Path

from measure_audio import FLOOR, HOP, SILENCE_DB, levels

RATE = 48_000
SPAN = round(RATE * HOP)              # samples per level
HOLD, ATTACK, RELEASE = .5, .15, .4   # seconds: shortest pause that lets the music back, ramps before and after speech
FIELDS = {
    'top': {'duration_s', 'lufs', 'true_peak_db', 'voice', 'music', 'effects'},
    'voice': {'path', 'gain_db'},
    'music': {'path', 'gain_db', 'from_s', 'duck_db', 'fade_in_s', 'fade_out_s'},
    'effect': {'path', 'gain_db', 'hit_s', 'start_s', 'pan'},
}


def fields(item, kind, name):
    if not isinstance(item, dict): raise ValueError(f'{name} must be an object')
    unknown = sorted(item.keys() - FIELDS[kind])
    if unknown: raise ValueError(f"{name}: unknown field {', '.join(unknown)} (use {', '.join(sorted(FIELDS[kind]))})")
    if kind != 'top' and not isinstance(item.get('path'), str): raise ValueError(f'{name}: path is required')


def number(item, key, default, low, high, name):
    value = item.get(key, default)
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f'{name}: {key} must be a number from {low} to {high}')
    return value


def source(base, item, name):
    path = (base / item['path']).resolve()
    try: db, _, errors = levels(path)
    except ValueError as reason: raise ValueError(f'{name}: {path}: {reason}')
    if errors: raise ValueError(f'{name}: {path}: {errors[0]}')
    if max(db) <= FLOOR: raise ValueError(f'{name}: {path}: the file is silent')
    probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                            'stream=channels', '-of', 'csv=p=0', f'file:{path}'], capture_output=True, text=True, check=True)
    # ffmpeg turns mono into stereo 3 dB quieter, so copy the channel instead
    layout = 'pan=stereo|c0=c0|c1=c0' if probe.stdout.strip().strip(',') == '1' else 'aformat=channel_layouts=stereo'
    return path, db, f'aresample={RATE}:first_pts=0,aformat=sample_fmts=fltp,{layout}'


def speaking(db, count):
    """Hops with speech, with pauses shorter than HOLD filled in."""
    limit, on, last = max(db) - 35, [False] * count, None
    for i, value in enumerate(db[:count]):
        if value < limit: continue
        if last is None or (i - last) * HOP > HOLD: last = i
        for j in range(last, i + 1): on[j] = True
        last = i
    return on


def since(edges):
    """Seconds from the last edge with speech."""
    gap, result = math.inf, []
    for on in edges:
        gap = 0 if on else gap + HOP
        result.append(gap)
    return result


def music_gain(on, count, length, music):
    """Music gain in dB at every hop edge."""
    fade_in, fade_out, duck = music['fade_in_s'], music['fade_out_s'], music['duck_db']
    edges = [(i > 0 and on[i - 1]) or (i < count and on[i]) for i in range(count + 1)]
    after, before = since(edges), since(edges[::-1])[::-1]
    result = []
    for i in range(count + 1):
        ducked = max(0, 1 - before[i] / ATTACK, 1 - after[i] / RELEASE)
        t = i * HOP
        fade = min(1, t / fade_in if fade_in else 1, max(0, length - t) / fade_out if fade_out else 1)
        result.append(10 ** ((music['gain_db'] - duck * ducked) / 20) * fade)
    return result


def ffmpeg(*args):
    run = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', *map(str, args)],
                         capture_output=True, text=True, errors='replace')
    if run.returncode: raise ValueError(f"ffmpeg failed: {(run.stderr.strip().splitlines() or ['unknown error'])[0]}")


def power(db): return 10 ** (db / 10)


def average(values): return 10 * math.log10(max(1e-12, sum(values) / len(values)))


def mix(timeline, output):
    try: data = json.loads(timeline.read_text(encoding='utf-8'))
    except ValueError as reason: raise ValueError(f'timeline is not valid JSON: {reason}')
    fields(data, 'top', 'timeline')
    base, total = timeline.resolve().parent, round(number(data, 'duration_s', None, .1, 7200, 'timeline') * RATE)
    target = None if data.get('lufs') is None else number(data, 'lufs', None, -40, -5, 'timeline')
    ceiling = number(data, 'true_peak_db', -1.5, -20, 0, 'timeline')
    if output.suffix.lower() != '.wav' or output.exists() or output.is_symlink():
        raise ValueError('output must be a new WAV path')
    count, inputs, chains, report = math.ceil(total / SPAN), [], [], {}
    bed = [0.0] * count             # power of voice and music at every hop, to compare the effects with
    speech = [False] * count

    if (voice := data.get('voice')) is not None:
        fields(voice, 'voice', 'voice')
        gain = number(voice, 'gain_db', 0, -60, 40, 'voice')
        path, db, stereo = source(base, voice, 'voice')
        if (len(db) - 1) * SPAN >= total: raise ValueError(f'voice: {len(db) * HOP:.2f}s does not fit in duration_s')
        speech = speaking(db, count)
        for i, value in enumerate(db[:count]): bed[i] += power(value + gain)
        chains.append(f'[{len(inputs)}:a:0]{stereo},volume={gain}dB')
        inputs += [['-i', path]]
    spoken = [i for i in range(count) if speech[i]]

    with tempfile.TemporaryDirectory(prefix='.mix-', dir=output.parent) as tmp:
        tmp = Path(tmp)
        if (music := data.get('music')) is not None:
            fields(music, 'music', 'music')
            music = dict(music, **{key: number(music, key, default, low, high, 'music') for key, default, low, high in
                                   (('gain_db', 0, -60, 40), ('from_s', 0, 0, 7200), ('duck_db', 8, 0, 60),
                                    ('fade_in_s', 0, 0, 600), ('fade_out_s', 1, 0, 600))})
            path, db, stereo = source(base, music, 'music')
            db = db[round(music['from_s'] / HOP):][:count]
            while db and db[-1] + max(0, music['gain_db']) < SILENCE_DB: db.pop()  # generated music often ends early and stays silent
            if not db: raise ValueError('music: no sound after from_s')
            length = min(len(db) * HOP, total / RATE)
            gains = music_gain(speech, count, length, music)
            played = [power(v) * gains[i] ** 2 for i, v in enumerate(db)]
            both = [i for i in spoken if i < len(played)]
            if both: report['voice_over_music_db'] = round(average([bed[i] for i in both]) - average([played[i] for i in both]), 1)
            for i, value in enumerate(played): bed[i] += value
            report['music_ends_s'] = round(length, 2)
            curve = array('f')
            for a, b in zip(gains, gains[1:]): curve.extend(a + (b - a) * k / SPAN for k in range(SPAN))
            if sys.byteorder == 'big': curve.byteswap()
            (tmp / 'gain.f32').write_bytes(curve.tobytes())
            n = len(inputs)
            inputs += [['-ss', f"{music['from_s']:.6f}", '-i', path], ['-f', 'f32le', '-ar', RATE, '-ac', 1, '-i', tmp / 'gain.f32']]
            chains.append(f'[{n}:a:0]{stereo}[music];[{n + 1}:a:0]pan=stereo|c0=c0|c1=c0,aformat=sample_fmts=fltp[gain];'
                          '[music][gain]amultiply')

        effects = data.get('effects', [])
        if not isinstance(effects, list): raise ValueError('effects must be a list')
        known, report['effects'] = {}, []
        for index, effect in enumerate(effects, 1):
            name = f'effect {index}'
            fields(effect, 'effect', name)
            if ('hit_s' in effect) == ('start_s' in effect): raise ValueError(f'{name}: give either hit_s or start_s')
            gain, pan = number(effect, 'gain_db', 0, -60, 40, name), number(effect, 'pan', 0, -1, 1, name)
            key = 'hit_s' if 'hit_s' in effect else 'start_s'
            at = number(effect, key, None, 0, total / RATE, name)
            if effect['path'] not in known: known[effect['path']] = source(base, effect, name)
            path, db, stereo = known[effect['path']]
            start = round(at * RATE)
            if start >= total: raise ValueError(f'{name}: {key} is at the end of the timeline')
            if key == 'start_s': db = db[:math.ceil((total - start) / SPAN)]
            peak = db.index(max(db))
            if key == 'hit_s': start = max(start - SPAN // 2, 0) - peak * SPAN
            hit = start // SPAN + peak
            left, right = min(1, 1 - pan), min(1, 1 + pan)
            level = db[peak] + gain + 10 * math.log10((left ** 2 + right ** 2) / 2)
            around = average(bed[max(0, hit - 25):hit + 25])  # half a second, so a gap between syllables does not decide it
            report['effects'].append({'path': effect['path'], 'hit_s': round(start / RATE + (peak + .5) * HOP, 2),
                                      'over_mix_db': round(level - around) if around >= SILENCE_DB else None})
            cut = f',atrim=start_sample={-start},asetpts=PTS-STARTPTS' if start < 0 else f',adelay={start}S:all=1'
            chains.append(f'[{len(inputs)}:a:0]{stereo}{cut},volume={gain}dB,pan=stereo|c0={left}*c0|c1={right}*c1')
            inputs += [['-i', path]]
        if not chains: raise ValueError('timeline needs voice, music or effects')

        labels = [f'[mix{i}]' for i in range(len(chains))]
        parts = [chain + label for chain, label in zip(chains, labels)]
        parts.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,apad=whole_len={total},atrim=end_sample={total}[out]")
        ffmpeg(*[arg for item in inputs for arg in item], '-filter_complex', ';'.join(parts),
               '-map', '[out]', '-c:a', 'pcm_f32le', tmp / 'raw.wav')

        gain, (loudness, peak) = 0, levels(tmp / 'raw.wav')[1]
        if target is not None:
            if loudness is None: raise ValueError('the mix is too quiet or too short to measure its loudness; leave out lufs')
            gain = target - loudness
        # The limiter looks ahead 5 ms; latency=1 keeps every hit on time. Oversampling lets it see peaks between samples.
        ffmpeg('-i', tmp / 'raw.wav', '-af',
               f'volume={gain}dB,aresample={RATE * 4},alimiter=limit={10 ** (ceiling / 20):.6f}:level=0:latency=1,'
               f'aresample={RATE},apad=whole_len={total},atrim=end_sample={total}', '-c:a', 'pcm_s16le', tmp / 'mix.wav')
        limited = max(0, round(peak + gain - ceiling, 1)) if peak is not None else 0
        loudness, peak = levels(tmp / 'mix.wav')[1]
        os.link(tmp / 'mix.wav', output)  # refuses to replace a file that appeared meanwhile
    return {'path': str(output), 'seconds': total / RATE, 'lufs': loudness, 'true_peak_db': peak,
            'gain_db': round(gain, 1), 'limited_db': limited, **report}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('timeline', type=Path)
    parser.add_argument('--out', type=Path, required=True, help='new WAV path')
    args = parser.parse_args()
    try: result = mix(args.timeline, args.out)
    except (ValueError, OSError, subprocess.SubprocessError) as reason: parser.exit(1, f'{reason}\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
