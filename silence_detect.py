import re
import subprocess
import sys

import config

_SILENCE_START_RE = re.compile(r"silence_start:\s*(-?\d+(?:\.\d+)?)")
_SILENCE_END_RE = re.compile(r"silence_end:\s*(-?\d+(?:\.\d+)?)")

_silence_cache = {} 


def check_ffmpeg():
    try:
        subprocess.run(["ffmpeg", "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        sys.exit("ffmpeg was not found on your computer")


def get_silence_intervals_sec(file_path):
    """Runs ffmpeg silencedetect once per unique file and caches the result."""
    if file_path in _silence_cache:
        return _silence_cache[file_path]

    cmd = [
        "ffmpeg", "-i", file_path,
        "-af", f"silencedetect=noise={config.NOISE_THRESHOLD_DB}dB:d={config.MIN_SILENCE_DURATION}",
        "-f", "null", "-",
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    intervals = []
    pending_start = None
    for line in result.stdout.splitlines():
        m = _SILENCE_START_RE.search(line)
        if m:
            pending_start = float(m.group(1))
            continue
        m = _SILENCE_END_RE.search(line)
        if m and pending_start is not None:
            intervals.append((pending_start, float(m.group(1))))
            pending_start = None

    _silence_cache[file_path] = intervals
    return intervals


def build_segments(source_start, source_end, silence_frames):
    clipped = []
    for s, e in silence_frames:
        cs, ce = max(s, source_start), min(e, source_end)
        if ce >= cs:
            clipped.append((cs, ce))
    clipped.sort()

    segments = []
    cursor = source_start
    for cs, ce in clipped:
        if cs > cursor:
            segments.append({"start": cursor, "end": cs - 1, "is_silence": False})
        segments.append({"start": cs, "end": ce, "is_silence": True})
        cursor = ce + 1
    if cursor <= source_end:
        segments.append({"start": cursor, "end": source_end, "is_silence": False})

    return [s for s in segments if (s["end"] - s["start"] + 1) >= config.MIN_SEGMENT_FRAMES]