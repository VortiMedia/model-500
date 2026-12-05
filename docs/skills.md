# Skill map

Ask for a specific task and its skill loads directly. Ask a general question and the router picks one.

```mermaid
flowchart LR
    R["model-500<br/>status and routing"]
    C["crate<br/>audit, identify, tag, buy list"]
    L["library<br/>import, playlists, safe moves, backups"]
    S["sets<br/>order by BPM, key, length"]
    E["export<br/>stick, verify, pre-gig check"]
    M["samples<br/>find and cut dialogue drops"]
    I["ignite<br/>check clips, plan banks"]
    U1(["You, at the CDJ"])
    U2(["You, at the unit"])
    R -.-> C
    R -.-> L
    R -.-> S
    R -.-> E
    R -.-> M
    R -.-> I
    C --> L
    L --> S
    S --> L
    L --> E
    E --> U1
    M --> I
    I --> U2
```

A set from a folder that is not in rekordbox runs crate, then library, then sets.

## Tool order

Each skill tries tools in this order, and stops at the first that can do the job:

1. **Named MCP:** `rekordbox`, `ignite`.
2. **Repo scripts:** `skills/*/scripts/`. Those that need pyrekordbox run in the `~/rekordbox-mcp` environment.
3. **GUI:** computer-use tools if the host has them, otherwise `mac-gui`.
4. **You:** only for what is physical or a decision. The agent names the exact click.

The samples skill differs. It defaults to scripts and ffmpeg, because the Audacity MCP cannot drive stock Audacity.
