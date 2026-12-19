#!/usr/bin/env python3
"""Put a thumbnail on frame 0 of a finished MP4 and embed it as cover art.

Apps that preview a video by its first frame (messengers, file browsers,
galleries) then show the thumbnail. Only frame 0 changes: the frame count,
duration and the audio packets (stream copy) stay as they were, and the
result is checked before it is written. The source is never modified.

  python3 stamp_thumbnail.py --video final.mp4 --thumbnail thumb.png --output share.mp4 [--crf 24] [--poster share.poster.jpg]
  python3 stamp_thumbnail.py --selftest

Exit codes: 0 written / selftest passed, 2 bad input or failed check (nothing written).
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from make_feedback_player import safe_input, safe_output

MIN_SSIM = 0.9


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, check=True, **kw)


def probe(ffprobe, path):
    info = json.loads(run([ffprobe, '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', str(path)]).stdout)
    streams = info['streams']
    video = [s for s in streams if s['codec_type'] == 'video' and not s.get('disposition', {}).get('attached_pic')]
    if not video:
        raise ValueError(f'no video stream: {path}')
    return info, video[0], [s for s in streams if s['codec_type'] == 'audio'], [s for s in streams if s['codec_type'] == 'subtitle']


def place(src, dst):
    """Hard-link src to a new dst; copy when the filesystem refuses links. Never overwrites."""
    try:
        os.link(src, dst)
    except OSError:
        with open(src, 'rb') as a, open(dst, 'xb') as b:
            try:
                shutil.copyfileobj(a, b)
            except BaseException:
                Path(dst).unlink(missing_ok=True)
                raise


def ssim(ffmpeg, a, b, w, h):
    """SSIM of the first frame of a against the first frame of b, both scaled to w x h."""
    out = subprocess.run([ffmpeg, '-nostdin', '-v', 'info', '-i', str(a), '-i', str(b), '-filter_complex',
                          f'[0:v:0]scale={w}:{h},format=yuv420p[x];[1:v:0]scale={w}:{h},format=yuv420p[y];[x][y]ssim',
                          '-frames:v', '1', '-f', 'null', '-'], capture_output=True, text=True, check=True).stderr
    m = re.search(r'All:([0-9.]+)', out)
    if not m:
        raise ValueError('SSIM could not be measured')
    return float(m.group(1))


def audio_md5(ffmpeg, path):
    return run([ffmpeg, '-nostdin', '-v', 'error', '-i', str(path), '-map', '0:a:0', '-c', 'copy', '-f', 'md5', '-']).stdout.strip()


def stamp(video, thumbnail, output, crf=18, poster=None):
    ffmpeg, ffprobe = shutil.which('ffmpeg'), shutil.which('ffprobe')
    if not ffmpeg or not ffprobe:
        raise ValueError('installed ffmpeg and ffprobe are required; no automatic installation')
    if output.suffix.lower() != '.mp4' or output.exists():
        raise ValueError('output must be a new .mp4 path')
    if poster is not None and (poster.suffix.lower() not in ('.jpg', '.jpeg') or poster.exists()):
        raise ValueError('poster must be a new JPEG path')
    if not 0 <= crf <= 51:
        raise ValueError('crf must be 0-51')
    info, src, src_audio, src_subs = probe(ffprobe, video)
    w, h, frames = int(src['width']), int(src['height']), int(src['nb_read_frames'])
    _, th, _, _ = probe(ffprobe, thumbnail)
    if abs(int(th['width']) / int(th['height']) - w / h) > 0.01 * (w / h):
        raise ValueError(f"thumbnail aspect {th['width']}x{th['height']} must match the video {w}x{h}")
    with tempfile.TemporaryDirectory(prefix='.stamp-', dir=output.parent) as stage:
        stage = Path(stage)
        cover, movie = stage / 'cover.jpg', stage / 'movie.mp4'
        run([ffmpeg, '-nostdin', '-v', 'error', '-i', str(thumbnail), '-vf', f'scale={w}:{h}', '-frames:v', '1', '-q:v', '2', str(cover)])
        cmd = [ffmpeg, '-nostdin', '-v', 'error', '-i', str(video), '-loop', '1', '-i', str(cover), '-i', str(cover),
               '-filter_complex', f"[1:v]scale={w}:{h}:out_range=tv,format=yuv420p[t];[0:v:0][t]overlay=0:0:enable='eq(n,0)':shortest=1,format=yuv420p[v]",
               '-map', '[v]', '-map', '0:a?', '-map', '0:s?', '-c:a', 'copy', '-c:s', 'copy']
        cmd += ['-map', '2:v:0', '-c:v:0', 'libx264', '-crf', str(crf), '-pix_fmt', 'yuv420p', '-threads', '1',
                '-c:v:1', 'mjpeg', '-disposition:v:1', 'attached_pic', '-movflags', '+faststart', str(movie)]
        run(cmd)
        out_info, out, out_audio, out_subs = probe(ffprobe, movie)
        if len(out_audio) != len(src_audio) or len(out_subs) != len(src_subs):
            raise ValueError(f'streams changed: audio {len(src_audio)}->{len(out_audio)}, subtitles {len(src_subs)}->{len(out_subs)}')
        if int(out['nb_read_frames']) != frames:
            raise ValueError(f"frame count changed: {frames} -> {out['nb_read_frames']}")
        rate = src.get('avg_frame_rate', '0/1').split('/')
        frame_s = float(rate[1]) / float(rate[0]) if float(rate[0]) else 0.05
        if abs(float(out_info['format']['duration']) - float(info['format']['duration'])) > frame_s:
            raise ValueError('duration changed by more than one frame')
        if src_audio and audio_md5(ffmpeg, video) != audio_md5(ffmpeg, movie):
            raise ValueError('audio packets changed')
        first, second, second_src = stage / 'f0.png', stage / 'f1.png', stage / 's1.png'
        for path, frame, target in ((movie, 0, first), (movie, 1, second), (video, 1, second_src)):
            run([ffmpeg, '-nostdin', '-v', 'error', '-i', str(path), '-map', '0:v:0', '-vf', f'select=eq(n\\,{frame})',
                 '-frames:v', '1', str(target)])
        frame0 = ssim(ffmpeg, first, cover, w, h)
        frame1 = ssim(ffmpeg, second, second_src, w, h) if frames > 1 else 1.0
        if frame0 < MIN_SSIM or frame1 < MIN_SSIM:
            raise ValueError(f'frame check failed: frame 0 vs thumbnail {frame0:.3f}, frame 1 vs source {frame1:.3f}')
        if not any(s.get('disposition', {}).get('attached_pic') for s in json.loads(
                run([ffprobe, '-v', 'error', '-show_streams', '-of', 'json', str(movie)]).stdout)['streams']):
            raise ValueError('cover art was not embedded')
        if poster is not None:
            place(cover, poster)
        try:
            place(movie, output)
        except OSError:
            if poster is not None:
                poster.unlink(missing_ok=True)
            raise
    return {'path': str(output), 'source': str(video), 'thumbnail': str(thumbnail), 'poster': str(poster) if poster else None,
            'frames': frames, 'duration_s': float(out_info['format']['duration']), 'crf': crf,
            'audio_copied': bool(src_audio), 'subtitle_streams': len(src_subs), 'frame0_vs_thumbnail_ssim': round(frame0, 4),
            'frame1_vs_source_ssim': round(frame1, 4), 'cover_art': True}


def selftest():
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        print('selftest needs ffmpeg', file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        src, thumb, out = d / 'src.mp4', d / 'thumb.png', d / 'out.mp4'
        srt = d / 'cap.srt'
        srt.write_text('1\n00:00:00,000 --> 00:00:01,000\nhello\n', encoding='utf-8')
        run([ffmpeg, '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=108x192:rate=30:duration=1', '-f', 'lavfi',
             '-i', 'sine=frequency=440:duration=1', '-i', str(srt), '-map', '0', '-map', '1', '-map', '2', '-c:v', 'libx264',
             '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-c:s', 'mov_text', '-t', '1', str(src)])
        run([ffmpeg, '-v', 'error', '-f', 'lavfi', '-i', 'color=c=red:size=216x384', '-frames:v', '1', str(thumb)])
        r = stamp(src, thumb, out, crf=18, poster=d / 'out.poster.jpg')
        assert r['frames'] == 30 and r['audio_copied'] and r['subtitle_streams'] == 1 and r['cover_art'], r
        assert r['frame0_vs_thumbnail_ssim'] >= MIN_SSIM and r['frame1_vs_source_ssim'] >= MIN_SSIM, r
        assert (d / 'out.poster.jpg').is_file()
        try:
            stamp(src, thumb, out)
            raise AssertionError('existing output was overwritten')
        except ValueError:
            pass
        wide = d / 'wide.png'
        run([ffmpeg, '-v', 'error', '-f', 'lavfi', '-i', 'color=c=blue:size=384x216', '-frames:v', '1', str(wide)])
        try:
            stamp(src, wide, d / 'wide.mp4')
            raise AssertionError('mismatched aspect was accepted')
        except ValueError:
            pass
    print('selftest passed')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--video')
    parser.add_argument('--thumbnail', help='PNG or JPEG with the video aspect ratio')
    parser.add_argument('--output', help='new MP4 path')
    parser.add_argument('--crf', type=int, default=18, help='H.264 quality for the re-encoded picture (default 18)')
    parser.add_argument('--poster', help='also write the thumbnail as this new JPEG (player poster)')
    parser.add_argument('--selftest', action='store_true')
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if not (args.video and args.thumbnail and args.output):
        parser.error('--video, --thumbnail and --output are required')
    try:
        result = stamp(Path(safe_input(args.video, 'video')), Path(safe_input(args.thumbnail, 'thumbnail')),
                       Path(safe_output(args.output)), args.crf, Path(safe_output(args.poster)) if args.poster else None)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        detail = (error.stderr or '').strip().splitlines()[-3:] if isinstance(error, subprocess.CalledProcessError) else [str(error)]
        print(f'Thumbnail stamp failed; source preserved: {type(error).__name__}: ' + ' | '.join(detail), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
