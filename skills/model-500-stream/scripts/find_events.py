#!/usr/bin/env python3
"""Find drops and stutters in a set recording. Write one row per video frame.

Usage: find_events.py AUDIO FPS OUT.tsv
Needs ffmpeg and numpy.

Drop: the kick-band peak jumps 1.5x above the mean of the last 4 s. Thresholds fit a peak near 0.37.
Stutter: the kick cuts out for 0.35 to 2 s, or the mid band repeats at a period of 40 to 240 ms.
Kick: kick-band level, squared for contrast, with a 180 ms decay. It drives the logo pulse.
OUT columns: drop, stutter, kick. Each is 0 to 1. Events print to stdout as JSON.
"""
import json
import subprocess
import sys

import numpy as np

SR = 4800


def load(path, extra=None):
    af = ["-af", extra] if extra else []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, *af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def rms(x, hop):
    n = len(x) // hop
    return np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(axis=1))


def find_drops(env):
    """Return drop times in seconds. env is the kick-band RMS at 20 Hz."""
    peaks = np.array([env[i:i + 20].max() for i in range(0, len(env) - 20, 20)])
    drops = []
    for i in range(4, len(peaks)):
        before = peaks[i - 4:i].mean()
        if peaks[i] > 0.24 and peaks[i] > before * 1.5 and before < 0.2:
            if drops and i - drops[-1] < 8:
                continue
            drops.append(i)
    # Move each drop to the first strong kick in that second.
    return [round(d + int(np.argmax(env[d * 20:d * 20 + 20] > peaks[d] * 0.5)) / 20, 2) for d in drops]


def kick_gaps(env):
    """Return spans where the kick cuts out for 0.35 to 2 s."""
    spans, on = [], None
    for i, quiet in enumerate(env < 0.12):
        if quiet and on is None:
            on = i
        if not quiet and on is not None:
            if 0.35 <= (i - on) / 20 <= 2 and on > 0:
                spans.append((round(on / 20, 2), round(i / 20, 2)))
            on = None
    return spans


def loop_rolls(x):
    """Return spans where the mid band repeats at a period of 40 to 240 ms."""
    win, hop = int(SR * 0.2), int(SR * 0.05)
    lags = np.arange(int(SR * 0.04), int(SR * 0.24), 6)
    spans, on = [], None
    for k, start in enumerate(range(0, len(x) - win - lags[-1], hop)):
        a = x[start:start + win]
        ea = (a * a).sum()
        best = 0.0
        if ea >= 1e-4:
            for lag in lags:
                b = x[start + lag:start + lag + win]
                best = max(best, float((a * b).sum() / (np.sqrt(ea * (b * b).sum()) + 1e-9)))
        t = k * hop / SR
        if best >= 0.8 and on is None:
            on = t
        if best < 0.8 and on is not None:
            if t - on >= 0.1:
                spans.append((round(on, 2), round(t + 0.2, 2)))
            on = None
    return spans


def kick_curve(low, fps, frames):
    """Return one kick level per video frame. low is the kick-band audio."""
    rate = 200
    env = rms(low, SR // rate)
    raw = np.clip(env / max(np.percentile(env, 99), 1e-6), 0, 1) ** 2
    fall = np.exp(-1 / (rate * 0.18))
    held = np.zeros(len(raw))
    level = 0.0
    for i, value in enumerate(raw):
        level = max(value, level * fall)
        held[i] = level
    return held[np.minimum((np.arange(frames) / fps * rate).astype(int), len(held) - 1)]


def main():
    path, fps, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    low = load(path, "lowpass=f=110,lowpass=f=110")
    env = rms(low, SR // 20)
    drops = find_drops(env)
    gaps = kick_gaps(env)
    rolls = loop_rolls(load(path, "highpass=f=200,lowpass=f=2200"))
    frames = int(len(env) / 20 * fps)
    t = np.arange(frames) / fps
    drop = np.zeros(frames)
    for d in drops:
        age = t - d
        drop = np.maximum(drop, np.where(age >= 0, np.minimum(age * 10, 1) * np.exp(-age / 1.4), 0))
    stutter = np.zeros(frames)
    for a, b in gaps + rolls:
        stutter[(t >= a) & (t < b)] = 1
    np.savetxt(out, np.c_[drop, stutter, kick_curve(low, fps, frames)], fmt="%.4f", delimiter="\t")
    print(json.dumps({"frames": frames, "drops": drops, "kick_gaps": len(gaps), "loop_rolls": rolls}))


if __name__ == "__main__":
    main()
