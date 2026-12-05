<p align="center">
  <img src="docs/wordmark.svg" alt="model-500 wordmark" width="700">
</p>

<p align="center"><strong>DJ prep for an AI agent, with every past failure written down as a rule.</strong></p>

<p align="center">
  <a href="https://github.com/VortiMedia/model-500/actions/workflows/ci.yml"><img src="https://github.com/VortiMedia/model-500/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-1b1a18" alt="License: MIT"></a>
  <a href="docs/status.md"><img src="https://img.shields.io/badge/hardware_tests-not_run-b04a22" alt="Hardware tests: not run"></a>
</p>

model-500 is a set of eight agent skills and two small MCP servers for [Claude Code](https://claude.com/claude-code). It is for DJs who use rekordbox on a Mac and want an agent to do the prep: clean a download folder, import and tag tracks, order a set from measured BPM and key, cut dialogue drops, and export to a USB stick. A skill is a folder of instructions that the agent loads when your request matches.

It was built on one rig and one library: 2 CDJ-3000X, DJM-A9, RMX-IGNITE, and rekordbox 7.2.19. **No stick from this suite has loaded on a CDJ-3000X, and no drop has played on an RMX-IGNITE.** The [status table](docs/status.md) says what has run and what has not.

The name is a nod to [Juan Atkins](https://en.wikipedia.org/wiki/Juan_Atkins)'s Model 500 alias. Juan Atkins has no connection to this project and does not endorse it.

## Why model-500

rekordbox libraries are easy to damage and hard to check. An agent that guesses can lose real work. So each skill carries a `## Do not` list of things that went wrong in real sessions, in the same form: what the agent did, what happened, and the rule.

Two entries from [`docs/failures.md`](docs/failures.md), as the skills hold them:

> **F06** Did: Ran `update_content_path(save=True)` to fix moved paths. Result: pyrekordbox rewrote ANLZ files: PVDI lost, PCOB, PCO2, PSSI changed. Rule: Use `safe_move.py`. Never call that function with `save=True`.

> **F12** Did: Wiped the stick, then needed a GUI export. Result: 162 stick-only tracks had no Mac copy. Rule: Diff stick against Mac and get an OK before any wipe.

Other parts you can check for yourself:

- `safe_move.py` splices only the path tag in each ANLZ file, then checks that every other tag is byte-identical.
- `safe_move.py` and `set_metadata.py` are dry runs unless you pass `--go`, and `--go` refuses while rekordbox runs.
- The mac-gui allowlist is three bundle IDs in a constant. No setting can add a fourth.
- Each skill has a "Not proven" section, so the agent does not say "works" about a step that never ran.

The ask-first rules are instructions to the agent, not locks. Keep your own backup. [SECURITY.md](SECURITY.md) lists what each tool writes.

## Quick start

Prerequisites. You do not need the hardware for the file, library, and set work.

- macOS. It has only run on macOS 27. `transcribe.py` needs Apple Silicon.
- [Claude Code](https://code.claude.com/docs/en/overview). Other agents are not tested.
- [uv](https://docs.astral.sh/uv/getting-started/installation/), [FFmpeg](https://ffmpeg.org/) with ffprobe, and `python3`. With [Homebrew](https://brew.sh): `brew install uv ffmpeg`.
- [rekordbox 7](https://rekordbox.com/en/download/), for the library, set, and export skills. It ran on 7.2.19. For the CDJ-3000X, use 7.2.11 or later, and avoid 7.2.12 (F16).
- Optional: RMX-IGNITE Sample Manager from [AlphaTheta](https://alphatheta.com/en/product/effector/rmx-ignite/black/) (studied at 1.0.0.0336), [Audacity 4](https://www.audacityteam.org/download/), and [yt-dlp](https://github.com/yt-dlp/yt-dlp).

**The short way:** paste this into Claude Code. [AGENTS.md](AGENTS.md) gives the agent the steps, the gates, and the checks.

```text
Clone https://github.com/VortiMedia/model-500 to ~/model-500. Read its AGENTS.md and install it for me.
```

**By hand:** the repo must sit at `~/model-500`, and the rekordbox MCP at `~/rekordbox-mcp`. The skills use those paths.

```sh
# 1. The suite. install.sh links skills/* into ~/.claude/skills and refuses to overwrite anything.
git clone https://github.com/VortiMedia/model-500 ~/model-500
cd ~/model-500
scripts/install.sh

# 2. Your private values. Git ignores both copies. Fill in PROFILE.md.
cp state/PROFILE.example.md state/PROFILE.md
cp state/STATE.example.md state/STATE.md

# 3. This repo's MCP servers
uv sync --directory ~/model-500/mcp/ignite-mcp --frozen
uv sync --directory ~/model-500/mcp/mac-gui --frozen
claude mcp add --scope user ignite -- uv --directory ~/model-500/mcp/ignite-mcp run --frozen python server.py
claude mcp add --scope user mac-gui -- uv --directory ~/model-500/mcp/mac-gui run --frozen mac-gui

# 4. The rekordbox MCP, pinned and patched
git clone https://github.com/davehenke/rekordbox-mcp ~/rekordbox-mcp
git -C ~/rekordbox-mcp checkout d8dce67
git -C ~/rekordbox-mcp apply ~/model-500/mcp/rekordbox-mcp-path.patch
uv sync --directory ~/rekordbox-mcp --frozen
claude mcp add --scope user rekordbox -- uv --directory ~/rekordbox-mcp run --frozen rekordbox-mcp
```

Then do these once, with rekordbox closed:

```sh
# Back up the whole library folder. The MCP's own backup misses recent changes (F03).
mkdir -p ~/rekordbox-backups
cp -Rp ~/Library/Pioneer/rekordbox ~/rekordbox-backups/pre-model-500

# rekordbox encrypts its database. This checks that pyrekordbox can open it.
uv --directory ~/rekordbox-mcp run --frozen python setup-key.py
```

If the key check says no key, pyrekordbox has a command that fetches one from the internet: `uv --directory ~/rekordbox-mcp run --frozen python -m pyrekordbox download-key`. That command has not run in this build. See the [pyrekordbox docs](https://pyrekordbox.readthedocs.io). The Audacity MCP is optional and needs a custom fork, so its setup is in [docs/tools/audacity.md](docs/tools/audacity.md).

Check the install:

```sh
ls -l ~/.claude/skills | grep -c model-500   # 8
claude mcp list                              # ignite, mac-gui, rekordbox: connected
~/model-500/tests/run_all.sh                 # a tool that is absent prints SKIP
```

Start a new chat, because a new MCP loads only in a new chat. Then ask "where are we on the DJ stuff". The `model-500` skill reads your profile, reports what it finds, and routes the work.

The skills assume the build rig, and the export steps assume a CDJ-3000X. If your gear differs, put it in `state/PROFILE.md` and tell the agent.

More setup: the patch in [docs/tools/rekordbox.md](docs/tools/rekordbox.md), and macOS permissions in [docs/tools/mac-gui.md](docs/tools/mac-gui.md). `scripts/install.sh --uninstall` removes only its own links.

### Try one script

`audit_folder.py` needs only ffmpeg and reads audio without changing it. This is real output, from three tones made with ffmpeg:

```console
$ python3 -I skills/model-500-crate/scripts/audit_folder.py new-crate

=== new-crate: 3 tracks, 0.01 GB, 0.1 h, probe errors 0 []
 codec:kbps: [('mp3:128', 1), ('mp3:320', 1), ('opus:160', 1)]
 under 180s (likely previews): 1; over 900s (likely mixes): 0
 lossy under 192 kbps: 2; junk words: 1; empty artist: 2; no ' - ' in title: 3
 shortest: [('Track One (Preview).mp3', 30)]
 longest: []

=== near-duplicates by cleaned title: 1 groups
  Track One (Preview).mp3:mp3:128k:30s | Track One.mp3:mp3:320k:240s
```

The flags are leads, not facts. Rip tags are often wrong (F20).

## Repository map

| Path | Contents |
|---|---|
| [`skills/`](skills) | The eight skills. Each has a `SKILL.md` with steps, gates, a `## Do not` list and a "Not proven" section |
| [`mcp/`](mcp) | The `ignite` and `mac-gui` MCP servers, and the patch for the rekordbox MCP |
| [`scripts/install.sh`](scripts/install.sh) | Links the skills into `~/.claude/skills`, or removes the links |
| [`state/`](state) | Templates for your private profile and state files |
| [`tests/`](tests) | `run_all.sh` runs the lint, the public-release check, the script tests and the MCP tests |
| [`docs/status.md`](docs/status.md) | What is proven, tested on fixtures only, and not run |
| [`docs/skills.md`](docs/skills.md) | How the skills hand work to each other, and the order they try tools in |
| [`docs/failures.md`](docs/failures.md) | The failure log behind every `## Do not` rule |
| [`docs/troubleshooting.md`](docs/troubleshooting.md) | Results that look like bugs and are not |
| [`docs/tools/`](docs/tools) | Setup and limits of each MCP server |
| [`docs/credits.md`](docs/credits.md) | The projects this runs on, with pinned versions, and the disclaimer |
| [`AGENTS.md`](AGENTS.md) | Steps for an agent that installs or changes this repo |
| [`CONTRIBUTING.md`](CONTRIBUTING.md), [`SECURITY.md`](SECURITY.md) | Contributing and security |

[docs/README.md](docs/README.md) is the full index.

## Current limitations

- No stick from this suite has loaded on a CDJ-3000X, and no drop has played on an RMX-IGNITE.
- It has run on one Mac, one rig and one rekordbox library. Only Claude Code has run it.
- The paths `~/model-500` and `~/rekordbox-mcp` are fixed in the skills.
- The ask-first rules are instructions to the agent, not locks. Keep your own backup.
- The Audacity MCP needs a custom Audacity fork and has not run here.
- No test sends real input to any app. [CI](.github/workflows/ci.yml) runs the lint and script tests on Ubuntu and the MCP tests on macOS.
- model-500 is not affiliated with AlphaTheta, Pioneer DJ, or Audacity. This software can change your library and your stick, and it comes with no warranty. See the [disclaimer](docs/credits.md#disclaimer).

## License

[MIT](LICENSE). Copyright VortiMedia.
