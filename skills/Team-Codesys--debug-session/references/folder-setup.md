# Starting a session and the folder layout

## Starting: new or existing debug folder?

**Existing** — the working folder has a `CLAUDE.md` calling it a debug folder, or a `00_Index.md`:
1. Read `00_Index.md`, `00_ProjectRules.md` (including its **Session settings** — none yet: use the
   defaults and offer once to record them) and run `python tools\status.py` ([tracker.md](tracker.md)) for the
   open rows; open the investigation files marked open. **Older folder without `00_Tracker.md`** (status in
   `00_PendingDownload.md`, a bug list, investigation "Open" sections): read those lists as before, and offer once
   to migrate it ([tracker.md](tracker.md)). Until it is migrated, the old lists are the status.
   Load [[Team-Codesys--project-framework]] now, not halfway.
   Before investigating a problem, read the **cross-cutting `MachineDoc\00_*.md`** files that touch it
   (e.g. an OEE playbook) — they hold mechanisms already worked out; don't rediscover them from the code.
   Before **editing code through the MCP**, read the tool notes in `reference\` (e.g. `CodesysMCP_notes.md`):
   the known tool limits are there, and otherwise get rediscovered by trial and error.
2. Ask the MCP which projects are loaded (`ListInstances`; the port↔PLC mapping is not stable) and compare
   with the project versions recorded in the docs. Newer version loaded → the docs for changed modules
   may be stale; mention it, re-check a module against the code before relying on it for an edit.
   The user usually **renames the projects (Save As, new version) before editing** — call `ListInstances`
   again then; the MCP refuses the old name.
   Does the project name in the folder's `CLAUDE.md` and the `00_*` headers match the project that is open?
   If not (a copied folder), say so and propose fixing the headers.
3. Give a short summary: what's documented, which investigations are open and where they stand — the open rows
   come from the `status.py` output, including its "to confirm" list and checks. **Say how far the code reading is
   (pass 1 / pass 2, which modules have a module doc) and which open proposals rest on code nobody has read in full** —
   a proposal built on a search or inventory is not a proposal built on reading the cycles.
4. Ask what we're working on today.

**New** — ask first (use one question round, not a drip):
- **Where do the docs go?** The folder Claude was started in, or a subfolder (e.g. `ClaudeDebug\`) next
  to the project? The user sometimes creates the folder beforehand.
- Which project(s)/PLCs, and which MCP instances are they loaded in?
- Which sources exist: **DiagViewer** (connection?), **online access**, OPC UA, electrical drawings,
  alarm history, the customer's description? Don't assume any of them.
- Optional subsystems in this project: OEE, HardwareStatistics, OPC UA, multi-PLC sockets?
- What's the problem (symptom, when, how often, who reported it, time zone of the report)?
- The **session settings** (see SKILL.md): who opens/saves the project, approval per plan or per edit,
  live line or test bench? Name the defaults; record the answers in `00_ProjectRules.md`.

Then create the skeleton (below) and start reading code ([code-reading.md](code-reading.md)).

## Folder layout

```
<debug folder>\
├── CLAUDE.md                 marker: "debug folder — load Team-Codesys--debug-session, start at 00_Index.md"
├── 00_Index.md               entry point: what's here, open investigations, project versions
├── 00_ProjectRules.md        rules for THIS project (house rules, variants, line access limits)
├── 00_Tracker.md             THE list: every change / bug / line action / check, status + target (tracker.md)
├── tools\status.py           copy of references/status.py — open rows per target + checks (tracker.md)
├── MachineDoc\               the machine map, built from the code (code-reading.md)
│   ├── 00_Overview.md
│   ├── 00_<cross-cutting>.md  e.g. CrossPLC, DoorsZones, Messages — only what this machine needs
│   └── <PLC>_<Module>.md      one per module
├── investigations\
│   └── YYYY-MM-DD_<topic>.md  one per problem (investigating.md)
├── reference\                 how to reach this line's tools (DiagViewer, OPC UA, MCP notes)
└── scratch\                   exports, dumps, throwaway scripts
```

`CLAUDE.md` content (keep it this short):

```markdown
# Debug folder — <customer> <machine>
This is a Machine Expert debug-session folder. Load the skill `Team-Codesys--debug-session`
and start at `00_Index.md`.
```
