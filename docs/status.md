# Tools and status

**Proven** means it ran for real on the build Mac, on real files or a real library. **Tested on fixtures only** means automated tests on generated data. **Not run** means neither.

| Tool | Source | Status | What ran |
|---|---|---|---|
| rekordbox MCP | [davehenke/rekordbox-mcp](https://github.com/davehenke/rekordbox-mcp), with one patch | proven | Imports, playlists, and reads on a real library in past sessions |
| ignite MCP | `mcp/ignite-mcp` | proven (reads); tested on fixtures only (preparation) | Read-only checks against a native backup and export; stdio tests on generated tones. No hardware playback |
| mac-gui MCP, reads | `mcp/mac-gui` | tested on fixtures only | Status, AX tree, and screenshot on the test's own window |
| mac-gui MCP, input | `mcp/mac-gui` | not run | Dry runs, and guard tests with recorders. Real input has never run |
| Audacity MCP | [xDarkzx/Audacity4-MCP](https://github.com/xDarkzx/Audacity4-MCP) | not run | Needs a custom Audacity fork with a bridge on port 2212. Not driven against stock Audacity 4.0.2. Only the tool list and a clean connect error ran |
| Computer-use tools | Host app, if present | not run | Absent from the Claude Code CLI |
| `transcribe.py` | samples | proven | 7 of 7 files in a real session. The text still needs checks (F27 to F30) |
| ffmpeg trim path | samples, the default | not run | The first mining run stopped after transcription. `ignite_prepare_sample` ran its own ffmpeg path on tones |
| `make_move_map.py` | library | proven | Built a real 21-file map. Moved nothing |
| `safe_move.py`, dry run | library | proven | Planned 21 real moves. Moved nothing |
| `safe_move.py --go` | library | not run | |
| `set_metadata.py` | library | not run | `--help` only |
| `audit_folder.py` | crate | tested on fixtures only | Generated files |
| `resolve_metadata.py` | crate | tested on fixtures only | `--no-network` only. The yt-dlp and iTunes steps did not run in this build |
| `read_pdb.py` | export | not run | Reported "no export" on a real stick. The parser did not run on a real export in this build |
| `stick_vs_mac.py` | export | tested on fixtures only | Track matching on fixtures. The real stick had no tracks to match |
| `build_rig.py`, test sources | stream | proven | Noise and a tone through to a ProRes file in a live TouchDesigner |
| `build_rig.py`, Osmo and DJM-A9 | stream | not run | Needs the camera and the mixer connected |
| `find_events.py`, `vec_rig.py` | stream | proven | One 40 s offline render on a real clip: 960 frames, picture sync 0 frames off. Thresholds fit that clip only. No person has reviewed the output |
| Syphon to OBS | stream | not run | OBS is not installed |
| CDJ-3000X load test | Hardware | not run | No stick from this suite has loaded on a CDJ |
| RMX-IGNITE playback | Hardware | not run | No drop from this suite has played on the unit. Native export paths and headers were inspected read-only |
