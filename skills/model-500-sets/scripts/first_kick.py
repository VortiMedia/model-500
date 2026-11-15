"""Find the first kick drum in each track, beat by beat on the rekordbox grid. Read-only.
These are measurements, not ears: the agent cannot hear. The user checks doubtful tracks.
Usage (run with ~/rekordbox-mcp/.venv/bin/python; needs ffmpeg):
  first_kick.py --playlist-id ID --out kicks.json
Tracks must be analyzed first. Reads a temp copy of the database, so rekordbox can stay open.
At each grid beat it measures the 30-110 Hz level (25 ms window, longer than one bass cycle).
Kick = level jumps against the moment before the beat, and reaches a level near the track's normal kick.
The first kick is the earliest one that repeats (3+ of the next 8 beats).
Confidence: high = 6+ of those 8 hold a kick (four on the floor);
medium = 3-5 (rock, hip-hop, breaks); low = fewer; none = no kick found."""
import argparse, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.expanduser("~/model-500/skills/model-500-library/scripts"))
SR, HOP, WIN = 4000, 20, 100  # 5 ms hop, 25 ms window
FPS = SR / HOP


def low_band(path):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-af",
           "highpass=f=30,highpass=f=30,lowpass=f=110,lowpass=f=110,lowpass=f=110",
           "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32)


def envelope(x):
    c = np.concatenate(([0.0], np.cumsum(np.square(x.astype(np.float64)))))
    n = (len(x) - WIN) // HOP
    i = np.arange(n) * HOP
    return np.sqrt((c[i + WIN] - c[i]) / WIN + 1e-12)


def beat_features(env, beats):
    f = lambda s: int(round(s * FPS))
    out = []
    for b in beats:
        i = f(b)
        if i - f(0.1) < 0 and i < f(0.03):
            pre = 0.0
        else:
            pre = float(env[max(0, i - f(0.09)): max(1, i - f(0.02))].min())
        win = env[max(0, i - f(0.03)): i + f(0.07)]
        peak = float(win.max()) if len(win) else 0.0
        tail = env[i + f(0.18): i + f(0.26)]
        out.append((peak, pre, float(tail.mean()) if len(tail) else 0.0))
    return np.array(out)


def analyze(t):
    beats = np.array(t["grid"])
    env = envelope(low_band(t["path"]))
    beats = beats[beats < len(env) / FPS - 0.3]
    res = {"path": t["path"], "beats": len(beats)}
    if len(beats) < 16:
        return {**res, "kick_s": None, "confidence": "none"}
    x = beat_features(env, beats)
    peak, pre, tail = x[:, 0], x[:, 1], x[:, 2]
    contrast = peak / np.maximum(pre, 1e-4)
    punchy = contrast >= 1.6
    if punchy.sum() < 8:
        return {**res, "kick_s": None, "confidence": "none"}
    ref = float(np.percentile(peak[punchy], 75))
    kick = punchy & (peak >= 0.45 * ref) & ((tail < 0.75 * peak) | (contrast >= 3))
    res["kick_beats"] = int(kick.sum())
    # Earliest kick that repeats: 3+ of the next 8 beats. A lone hit is likely a bass note or a fill.
    idx = np.flatnonzero(kick)
    best, score = None, -1
    for i in idx:
        s = int(kick[i + 1: i + 9].sum())
        if s >= 3:
            best, score = i, s
            break
        if s > score:
            best, score = i, s
    if best is None:
        return {**res, "kick_s": None, "confidence": "none"}
    conf = "high" if score >= 6 else "medium" if score >= 3 else "low"
    locked = next((i for i in idx if kick[i + 1: i + 9].sum() >= 6), None)
    return {**res, "kick_s": round(float(beats[best]), 3), "beat_no": int(best), "confidence": conf,
            "next8": score, "rel": round(float(peak[best] / ref), 2), "contrast": round(float(contrast[best]), 1),
            "locked_s": round(float(beats[locked]), 3) if locked is not None else None}


def load_tracks(playlist_id):
    from _rbcommon import open_db
    db, _ = open_db()
    tracks = []
    for s in sorted(db.get_playlist(ID=playlist_id).Songs, key=lambda s: s.TrackNo):
        c = s.Content
        a = db.read_anlz_file(c, "DAT")
        if a is None or "PQTZ" not in a:
            tracks.append({"path": c.FolderPath, "grid": [], "title": c.Title})
            continue
        tracks.append({"path": c.FolderPath, "title": c.Title, "bpm": (c.BPM or 0) / 100,
                       "grid": [float(v) for v in a.get_tag("PQTZ").times]})
    return tracks


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--playlist-id", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    tracks = load_tracks(a.playlist_id)

    def safe(t):
        try:
            return {**analyze(t), "title": t.get("title"), "bpm": t.get("bpm")}
        except Exception as e:
            return {"path": t["path"], "title": t.get("title"), "kick_s": None, "confidence": "error", "error": str(e)[:100]}

    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(safe, tracks))
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=0)
    from collections import Counter
    print(Counter(r["confidence"] for r in res))


if __name__ == "__main__":
    sys.exit(main())
