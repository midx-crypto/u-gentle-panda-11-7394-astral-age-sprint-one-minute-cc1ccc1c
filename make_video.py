#!/usr/bin/env python3
"""Build video.mp4 for 'Astral Age Sprint: One Minute of Star Magic'.

One Minute of Star Magic: a 60.5-second vertical pilot for an 80s New Age
space magic fantasy series. Eight original AI-generated stills (a hooded
traveller in a violet star-embroidered cloak, an original character) are
animated with slow Ken Burns zooms and crossfades, one 7.5s shot each, so
every frame of the video is a frame of a shot that plays. The soundtrack is
an original ambient synth pad synthesised from sine oscillators with
ffmpeg (no samples, no borrowed music): four slow chords, one per 15s.

Usage: python3 make_video.py  (run from the repository root)
Requires: ffmpeg + ffprobe on PATH.
Outputs: video.mp4 (1080x1920, H.264 + AAC, ~60.5 s).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCENES = ROOT / "scenes"
SEG_LEN = 8.0        # seconds per shot
XFADE = 0.5          # crossfade seconds between shots
FPS = 30
W, H = 1080, 1920
N = 8

# Scene files in story order: 1 opening, 2 pyramids, 3 rune, 4 orb,
# 5 staircase, 6 city, 7 star-serpent, 8 return (callback to the opening).
SCENE_FILES = [
    "media-generation-scene1-opening-0-5a7447b8-0fae-4b40-bd08-137a1f52ba35.webp",
    "media-generation-scene2-pyramids-0-a6d2f47e-7d46-46b8-89b9-0f58e14cea0f.webp",
    "media-generation-scene3-rune-0-b2d37b1a-5afd-43ea-829b-41e086c6541a.webp",
    "media-generation-scene4-orb-0-da64ea33-4048-48a0-98c6-9f2e1beb6c64.webp",
    "media-generation-scene5-staircase-0-e856e9a2-f5d9-48e1-b944-9b964c5f1a67.webp",
    "media-generation-scene6-city-0-4dc4aa32-32e9-4657-b7dc-57eb6abd0a3d.webp",
    "media-generation-scene7-serpent-0-3f2fa072-3978-4730-9859-031f9dbbd914.webp",
    "media-generation-scene8-return-0-c8b4161b-785e-42e0-a8a8-015ca155df86.webp",
]

# Original ambient pad: four slow chords (Hz), one per ~15 s.
CHORDS = [
    [110.00, 130.81, 164.81, 196.00, 246.94],   # Am9
    [87.31, 110.00, 130.81, 164.81],            # Fmaj7
    [130.81, 164.81, 196.00, 246.94],           # Cmaj7
    [98.00, 123.47, 146.83, 220.00],            # Gadd9
]


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)


def render_segment(i, src):
    """One 8 s Ken Burns shot from a still (zoom in on even shots, out on odd)."""
    out = ROOT / f"seg-{i}.mp4"
    frames = int(SEG_LEN * FPS) - 1
    if i % 2 == 0:
        z = f"1+0.12*on/{frames}"
    else:
        z = f"1.12-0.12*on/{frames}"
    vf = (
        f"scale=1296:2304,"
        f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d=1:s={W}x{H}:fps={FPS}"
    )
    run([
        "ffmpeg", "-v", "error", "-y",
        "-loop", "1", "-framerate", str(FPS), "-t", str(SEG_LEN),
        "-i", str(src),
        "-vf", vf, "-frames:v", str(int(SEG_LEN * FPS)),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
        "-an", str(out),
    ])
    return out


def gate(start, end):
    """Trapezoid gate: 0.5 s fade in before `start`, 0.5 s fade out after `end`."""
    return (
        f"(min(max((t-{start - 0.5})/1,0),1)"
        f"*min(max(({end + 0.5}-t)/1,0),1))"
    )


def pad_expression(total):
    """Mono aevalsrc expression: gated chords + slow tremolo + high shimmer."""
    parts = []
    for k, chord in enumerate(CHORDS):
        s, e = k * 15.0, min((k + 1) * 15.0, total)
        notes = "+".join(f"0.075*sin(2*PI*{f}*t)" for f in chord)
        parts.append(f"{gate(s, e)}*({notes})")
    shimmer = "0.02*sin(2*PI*1320*t)*(0.5+0.5*sin(2*PI*0.07*t))"
    body = "+".join(parts) + f"+{shimmer}"
    return f"({body})*(0.85+0.15*sin(2*PI*0.05*t))"


def render_audio(total, out):
    expr = pad_expression(total)
    run([
        "ffmpeg", "-v", "error", "-y",
        "-f", "lavfi", "-i", f"aevalsrc='{expr}':d={total}:s=48000",
        "-af", "lowpass=f=1200,afade=t=in:st=0:d=2,afade=t=out:st=57.5:d=3,volume=0.9",
        "-c:a", "aac", "-b:a", "128k", "-ac", "2",
        str(out),
    ])
    return out


def main():
    for name in SCENE_FILES:
        if not (SCENES / name).exists():
            print(f"MISSING scene: {name}", file=sys.stderr)
            return 1
    total = N * SEG_LEN - (N - 1) * XFADE
    print(f"total video length: {total:.1f} s")

    segs = [render_segment(i, SCENES / SCENE_FILES[i]) for i in range(N)]

    # Crossfade chain: offsets 7.5, 15.0, 22.5, ... (SEG_LEN - XFADE apart).
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for s in segs:
        cmd += ["-i", str(s)]
    filt = ""
    last = "0:v"
    for i in range(1, N):
        off = i * (SEG_LEN - XFADE)
        filt += f"[{last}][{i}:v]xfade=transition=fade:duration={XFADE}:offset={off}[x{i}];"
        last = f"x{i}"
    filt = filt[:-1]  # drop trailing ';'
    video_only = ROOT / "video-nomix.mp4"
    run(cmd + ["-filter_complex", filt, "-map", f"[{last}]",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
               "-r", str(FPS), str(video_only)])

    audio = render_audio(total, ROOT / "audio.m4a")

    out = ROOT / "video.mp4"
    run(["ffmpeg", "-v", "error", "-y",
         "-i", str(video_only), "-i", str(audio),
         "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "copy",
         "-shortest", "-movflags", "+faststart", str(out)])

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size:stream=codec_type,codec_name,width,height",
         "-of", "json", str(out)],
        check=True, capture_output=True, text=True)
    info = json.loads(probe.stdout)
    fmt, streams = info["format"], info["streams"]
    print(json.dumps({"duration": fmt["duration"], "size": fmt["size"],
                      "streams": streams}, indent=1))
    dur = float(fmt["duration"])
    assert 30 <= dur <= 90, f"duration {dur} out of 30-90 s"
    v = [s for s in streams if s["codec_type"] == "video"][0]
    a = [s for s in streams if s["codec_type"] == "audio"][0]
    assert (v["width"], v["height"]) == (W, H), "not 1080x1920"
    assert v["codec_name"] == "h264" and a["codec_name"] == "aac"
    assert int(fmt["size"]) <= 100 * 1024 * 1024, "over 100 MiB"
    print("OK: video.mp4 verified (1080x1920 H.264 + AAC, "
          f"{dur:.1f} s, {int(fmt['size']) / 1e6:.1f} MB)")
    for s in segs:
        s.unlink()
    video_only.unlink()
    audio.unlink()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
