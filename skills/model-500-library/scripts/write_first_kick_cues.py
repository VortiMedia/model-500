"""Write one labeled hot cue A at each track's first kick. Dry run by default.
Usage (run with ~/rekordbox-mcp/.venv/bin/python):
  write_first_kick_cues.py kicks.json --playlist-id ID --out plan.json [--only N] [--go]
kicks.json comes from model-500-sets/scripts/first_kick.py.
The kick snaps to the rekordbox beat grid (PQTZ in the track's ANLZ .DAT) when a beat is within 45 ms.
Label: "KICK" for high confidence, "KICK?" otherwise, so doubtful cues show on the deck.
--go refuses while rekordbox runs and skips a track that already has a hot cue A.
Back up the whole rekordbox folder first (model-500-library SKILL.md)."""
import argparse, bisect, json, os, sys, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _rbcommon import RB_DIR, nfc, open_db, rekordbox_running
HOT_CUE_A = 1
GREEN_INDEX = 1  # rekordbox hot cue color table
SNAP_S = 0.045


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kicks")
    ap.add_argument("--playlist-id", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", type=int, default=0, help="limit to the first N tracks, for a test")
    ap.add_argument("--go", action="store_true")
    a = ap.parse_args()
    if a.go and rekordbox_running():
        raise SystemExit("REFUSED: rekordbox is running. Quit it first.")
    from pyrekordbox.db6 import tables as T
    db, _ = open_db(RB_DIR, write=a.go)
    kicks = {nfc(k["path"]): k for k in json.load(open(a.kicks))}
    pl = db.get_playlist(ID=a.playlist_id)
    plan, new = [], 0
    songs = sorted(pl.Songs, key=lambda s: s.TrackNo)
    if a.only:
        songs = songs[: a.only]
    for s in songs:
        c = s.Content
        k = kicks.get(nfc(c.FolderPath))
        row = {"id": c.ID, "title": c.Title, "bpm": (c.BPM or 0) / 100}
        if not k or k.get("kick_s") is None:
            plan.append({**row, "status": "no kick found"})
            continue
        anlz = db.read_anlz_file(c, "DAT")
        if anlz is None or "PQTZ" not in anlz:
            plan.append({**row, "status": "no beat grid: analyze first"})
            continue
        times = [float(t) for t in anlz.get_tag("PQTZ").times]
        t = float(k["kick_s"])
        i = bisect.bisect_left(times, t)
        near = min((times[j] for j in (i - 1, i) if 0 <= j < len(times)), key=lambda b: abs(b - t), default=None)
        snapped = near is not None and abs(near - t) <= SNAP_S
        cue_s = near if snapped else t
        label = "KICK" if k["confidence"] == "high" and snapped else "KICK?"
        row.update(cue_s=round(cue_s, 3), detected_s=t, snapped=snapped, confidence=k["confidence"], label=label)
        have = db.get_cue(ContentID=c.ID, Kind=HOT_CUE_A).first()
        if have is not None:
            plan.append({**row, "status": f"already has hot cue A at {have.InMsec} ms"})
            continue
        plan.append({**row, "status": "write"})
        if a.go:
            msec = int(round(cue_s * 1000))
            db.add(T.DjmdCue(ID=str(db.generate_unused_id(T.DjmdCue)), ContentID=c.ID, InMsec=msec,
                             InFrame=int(cue_s * 150), InMpegFrame=0, InMpegAbs=0, OutMsec=-1, OutFrame=0,
                             OutMpegFrame=0, OutMpegAbs=0, Kind=HOT_CUE_A, Color=-1, ColorTableIndex=GREEN_INDEX,
                             ActiveLoop=0, Comment=label, BeatLoopSize=0, CueMicrosec=msec * 1000,
                             InPointSeekInfo="", OutPointSeekInfo="", ContentUUID=c.UUID, UUID=str(uuid.uuid4())))
            new += 1
    json.dump(plan, open(a.out, "w"), ensure_ascii=False, indent=0)
    from collections import Counter
    print("GO" if a.go else "DRY RUN", len(plan), "tracks", Counter(p["status"].split(":")[0] for p in plan), Counter(p.get("label") for p in plan))
    if a.go:
        db.commit()
        print("committed", new)


if __name__ == "__main__":
    main()
