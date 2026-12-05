---
name: model-500-stream
description: Film a DJ set in TouchDesigner. Takes a DJI Osmo Action 5 Pro as webcam and the DJM-A9 mix over USB, then records to ProRes and sends video to OBS by Syphon. Use when the user says "film the set", "record the set", "set up the camera", "go live", "stream the set", "is TouchDesigner working". Do not use for clip edits for Instagram (td-ig-reel), shaders (td-glsl, td-pops), or rekordbox exports (model-500-export).
---

# model-500-stream

One camera in. One stereo mix in. One recording out. One Syphon feed out. Add nothing else unless the user asks.

Chain: `Osmo (USB-C) -> Video Device In -> Fit 1280x720 -> Movie File Out + Syphon Out`. Audio: `DJM-A9 (USB) -> Audio Device In -> Select 2 channels -> Movie File Out`.

PRO DJ LINK moves track data. Do not plan on it for audio to the Mac. Take the mix from the DJM-A9 USB port.

## Session start
1. Run `pgrep -x TouchDesigner`. If it prints nothing, run `open -g -a /Applications/TouchDesigner.app <project.toe>`. The `-g` keeps focus with the user.
2. Load `mcp__touchdesigner__*` with ToolSearch. Call `get_td_info`. A connection error on port 9981 means the project has no `mcp_webserver_base.tox`. Ask the user to drag it in from `~/touchdesigner-mcp-td/`.
3. Run `system_profiler SPCameraDataType SPAudioDataType | grep -iE 'osmo|dji|djm'`. Expect a camera line and a DJM line.
4. Run `df -h ~`. Tell the user the hours left. The rig writes ProRes 422 Proxy. A test on synthetic video measured 6.7 GB per hour. Plan on 10 GB per hour until a real recording is measured.

## Physical steps for the user
1. Connect power to the Osmo first. Battery alone can stop the feed mid-set.
2. Connect the Osmo USB-C port to the Mac directly, not through a hub. Tap **Webcam** on the camera screen. Expect "Webcam 1080p30".
3. Connect a DJM-A9 USB port to the Mac. Keep PRO DJ LINK as it is.
4. Play a track through the mixer with the channel fader up.

## Build
1. Call `execute_python_script` with this line: `import os;exec(open(os.path.expanduser('~/model-500/skills/model-500-stream/scripts/build_rig.py')).read())`.
2. Read the JSON it prints: camera, audio device, channel count, codec, errors. A missing device stops the build and lists the choices. The rig never falls back to a built-in camera or mic.
3. Call `get_top_image` on `/project1/set_rig/out` with `maxSize` 640. Look at the frame. Check the camera is the Osmo.
4. Run `print(op('/project1/set_rig/ext').module.levels())` during music. It prints the RMS level per channel. Set the pair that moves with the music: `op('/project1/set_rig/ext').module.pick(1, 2)`.
5. Ask the user to check the framing. Report measurements. The agent cannot hear (F38).
6. Ask before `op('/project1/set_rig/out').openViewer()`. It takes focus (F40).

The MCP server can run the last line of a script again. `rec()` and the build are safe to repeat. Put `done=1` last on other scripts.

## Record
- Before start: run `caffeinate -dims` in the background. Sleep would stop the recording.
- Start: `op('/project1/set_rig/ext').module.rec(True)`.
- Stop: `op('/project1/set_rig/ext').module.rec(False)`. Then stop `caffeinate`.
- Check 30 s after start: `ls -l` on the output file. The size must grow. Run the check again 30 s later.
- After stop: check the file with `ffprobe`. Expect one video stream and one audio stream.
- Keep rekordbox recording on as a second audio copy. Sync it to the video later with `ffmpeg`.

Output folder: `~/Movies/Footage/MonDD_set/`. Name: `MonDD_set_HHMMSS.mov`. Never move or delete other files in `~/Movies`.

## Marks on a recorded clip
Footage stays clean and cold. Marks appear only on drops and stutters. No text, HUD, boxes, or colour glitch.
1. Extract a WAV: `ffmpeg -i clip.mp4 -vn -ac 2 -ar 48000 -c:a pcm_s16le clip.wav`.
2. Find events: `~/rekordbox-mcp/.venv/bin/python scripts/find_events.py clip.wav FPS events.tsv`. Show the event times to the user. Its thresholds fit a kick-band peak near 0.37.
3. Build with the run line in `scripts/vec_rig.py`. It makes `/project1/set_vec`.
4. Render: `op('/project1/set_vec/ext').module.render(start_s, secs, path)`. It runs offline, about 16 fps on the build Mac.
5. Mux the source audio from the first rendered frame: `-ss` is `int(start_s * fps) * 1001 / 24000` for 23.976 fps. Encode mp4 with `ffmpeg`.
6. Tune with `op('/project1/set_vec').store(key, value)`: `vec_gain`, `vec_min`, `emit`, `freeze`, `dots`. Measure flow first. `vec_min` must sit above the flow noise.
7. Logo: only when the user supplies one. Set `VEC_LOGO` to a PNG under 1280 px with ink in alpha. It sits on a small CRT panel that pulses on the `kick` column.
8. Live node view: `loop(start_s, secs)` plays the rig in the network editor. `stop()` ends it.
9. Save a copy beside the MCP folder, or symlink `touchdesigner-mcp-td` next to it. The MCP tox loads modules by a relative path. A save to another folder drops its routes until TD reopens.

This path needs a recording. Event times come from the whole file, so it does not run live. Film clean with the rig above. Add marks after.

## Go live
TD cannot send RTMP on a Mac. Video Stream Out TOP is listed for Windows and Nvidia only.
1. Ask before installing OBS: `brew install --cask obs`.
2. In OBS, add source **Syphon Client**. Pick `set_rig`.
3. In OBS, add **Audio Input Capture**. Pick the DJM-A9. Pick the same two channels.
4. Set a sync offset on the OBS audio source. Clap on camera to measure it.
5. Do a private test stream first. The account, stream key, and "go live" click belong to the user.

A public stream of a set can draw copyright claims. Tell the user once. The choice is theirs.

## Errors
| Error | Cause | Fix |
|---|---|---|
| `ECONNREFUSED 127.0.0.1:9981` | TD is closed, or the project has no MCP tox | Open TD, or drag in `mcp_webserver_base.tox` |
| No DJI device in the menu | Camera is not in Webcam mode, or macOS blocks it | Tap Webcam. Check Camera access for TouchDesigner in System Settings. |
| No DJM device in the menu | No USB cable to the mixer, or mixer off | Connect the cable. Rerun the build. |
| All channels read 0 | Wrong pair, or no signal on that USB bus | Run `levels()` during music. Check the routing in the DJM-A9 Setting Utility. |
| File stays at 0 bytes | Nothing pulls Movie File Out | Check that `set_rig/pull` is active |
| Picture stops, file grows | USB camera dropped | Reconnect the camera. Stop and start a new file. |

## Do not
- Do not add Audio Device Out. It can feed the mix back to the mixer.
- Do not add overlays or a second camera before one full recording has played back.
- Do not use RGB split, always-on glitch, zoom punch, trails, or text. The user rejected this look as a cheap filter.
- Do not raise the size above 1280. The Non-Commercial licence blocks it.
- Do not use H.264 in TD. The Non-Commercial licence blocks it. Convert after the set with `ffmpeg`.

## Not proven
See the status table in `docs/status.md`. Rig status lives in `state/STATE.md`.

## Example
User says "film the set". Run session start. Give the physical steps. Build. Show one frame and the levels. Ask for framing OK. Start the recording when the user says go. Check the file grows.
