# Links and credits

**Code this suite runs on**

| Project | Use | Version here |
|---|---|---|
| [davehenke/rekordbox-mcp](https://github.com/davehenke/rekordbox-mcp) | rekordbox MCP server | [`d8dce67`](https://github.com/davehenke/rekordbox-mcp/tree/d8dce67), with [one patch](../mcp/rekordbox-mcp-path.patch) |
| [dylanljones/pyrekordbox](https://github.com/dylanljones/pyrekordbox) ([docs](https://pyrekordbox.readthedocs.io)) | Reads and writes the rekordbox database | 0.4.3, through the MCP's lock file |
| [xDarkzx/Audacity4-MCP](https://github.com/xDarkzx/Audacity4-MCP) | Audacity MCP server, optional | [`280c7a3`](https://github.com/xDarkzx/Audacity4-MCP/tree/280c7a3f46c19c8686c53a37f788264630aa4b8c) |
| [xDarkzx/Audacity4-Dev-MCP](https://github.com/xDarkzx/Audacity4-Dev-MCP/tree/feature/mcp-audio-cleanup-pipelines) | Audacity fork with the bridge that server needs | Not built here |
| [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) | Transcribes dialogue | Latest, through `uv run --with` |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Reads source metadata, optional | Your install |
| [mutagen](https://github.com/quodlibet/mutagen) | Writes audio tags | Through the MCP's lock file |

These projects do not endorse model-500.

**Apps and tools**

- [Claude Code](https://code.claude.com/docs/en/overview), [uv](https://docs.astral.sh/uv/), [FFmpeg](https://ffmpeg.org/), [Homebrew](https://brew.sh).
- [rekordbox](https://rekordbox.com/en/download/), [Audacity](https://www.audacityteam.org/download/).
- [RMX-IGNITE](https://alphatheta.com/en/product/effector/rmx-ignite/black/). The product page and [AlphaTheta support](https://www.alphatheta.com/en/support/) are the place to look for Sample Manager and its manual.

**References for the design**

- [The Complete Guide to Building Skills for Claude](https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf) (Anthropic) and [Claude Code skills](https://code.claude.com/docs/en/skills).
- [Model Context Protocol](https://modelcontextprotocol.io) and [MCP in Claude Code](https://code.claude.com/docs/en/mcp).
- [Computer use tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool). This suite does not call that API. See [docs/tools/computer-use.md](tools/computer-use.md).
- [ASD-STE100](https://www.asd-ste100.org/), the controlled language the skills loosely follow.
- [AGENTS.md](https://agents.md), the format of this repo's agent instructions.

## Disclaimer

model-500 is not affiliated with AlphaTheta, Pioneer DJ, or Audacity. CDJ, DJM, rekordbox, RMX-IGNITE, Audacity, and other names are the trademarks of their owners.

Respect copyright. Rips and dialogue clips are for reference and for live use you have the rights to. Buy tracks before you play them out. The suite does not strip protection from audio or unlock a device. It opens only your own rekordbox database, through pyrekordbox.

This software can change your library and your stick. Back up first. It comes with no warranty.
