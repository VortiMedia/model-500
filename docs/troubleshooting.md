# Things that will look like bugs

**A clean export still says "not tested on a CDJ".** That is correct. `read_pdb.py` reads `export.pdb`. The CDJ-3000X reads OneLibrary, an encrypted file this suite cannot open. Only a load test proves it (F14, F15).

**Every Audacity tool fails with a connect error.** The MCP lists 159 tools, but they talk to a bridge that exists only in a custom fork. Upstream says only Windows was built end to end. See [docs/tools/audacity.md](tools/audacity.md).

**rekordbox reads show BPM 0 after analysis.** The MCP's read is stale. The agent must call `connect_database` again (F01).

**`--database-path` does nothing.** The flag is in the upstream README but not in the code. The [patch](tools/rekordbox.md) fixes path detection (F04).

**The ignite MCP cannot fill a bank.** There is no write tool, on purpose. Native export paths were inspected, but slot edits and export stay in the Sample Manager app. See [docs/tools/ignite.md](tools/ignite.md).

**mac-gui refuses your app.** It accepts three apps. That is the design, not a missing setting.

**A skill cannot find a file after you clone elsewhere.** The paths `~/model-500` and `~/rekordbox-mcp` are fixed in the skills.
