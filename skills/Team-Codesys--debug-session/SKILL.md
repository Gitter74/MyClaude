---
name: Team-Codesys--debug-session
description: 'Our way of running a debug session on a Machine Expert (CODESYS) PLC project — one self-contained debug folder, code read into per-module docs, problems matched against logs, code changed only after an agreed plan.'
when_to_use: '"debug session", "debug plc", "start debugging", investigating a ME project; any session in a folder with a debug-folder CLAUDE.md or 00_Index.md; resuming an investigation.'
---

# Debug session on a Machine Expert project

Everything for one project lives **in one folder**, so each project stays self-contained and anyone
opening the folder sees what was learned. Nothing project-specific goes into Claude's memory.

Related skills — load when needed:
- [[Team-Codesys--project-framework]] — how our projects are built up. **Load at the start.**
- [[Team-Codesys--programming]] + [[Team-Codesys--naming-conventions]] — before writing any code.
- [[Team-Codesys--mcp]] — MCP mechanics and work-arounds (RunScript, ChangeCode, ReadVariables, compile).
- [[Team-Diagviewer--queries]] (connections: → references/connections.md) — if the project has DiagViewer.
- [[Team-Codesys--hardware-debug]] — when the stop looks electrical or safety-related (E-stop, 24 V, Sercos, power slices, SLC).

## Session settings (per debug folder)

Three rules depend on the project and the line, so each debug folder records its own choice in
`00_ProjectRules.md` under `## Session settings`. **New folder:** ask them in the setup question round,
naming the default. **Existing folder without that section:** use the defaults and offer once to
record them.

| Setting | Default | Alternative |
|---|---|---|
| **Project open / close / save** | user only — never `OpenProject`, `CloseProject`, `SaveProject`, `SaveProjectAs`, not even to refresh a stale index (an open instance can hold unsaved work that a close destroys; the version name usually changes before saving). If the MCP can't see something, ask the user to reload it. | Claude may save under a new version name when the user asks for it at that moment |
| **Approving code changes** | one agreed plan covers its edits; a new or changed plan needs a new agreement | every edit separately |
| **The line** | live: no writes to a running PLC, online / OPC UA reads batched and throttled, DiagViewer one query at a time with tight windows | test bench / simulation: writes allowed after saying what and where, no throttling |

In `00_ProjectRules.md`:
```
## Session settings
- Project open/close/save: user only
- Code changes approved: per plan
- Line: live
```

Whatever the setting: **plan before editing code** — explain the change (which POUs, what and why) and
agree on it; after editing, compile (errors only) and report.

## Hard rules

1. **Everything that matters later goes in the debug folder** — docs, evidence (logs, exports or dumps a
   claim or a compare rests on), helper scripts worth reusing. Never in the project's own working folder.
   Temporary and bulky intermediate files (scratch, raw exports that only get processed) may go to a local
   temp folder.
2. **Evidence over assumption.** Trust code wiring over comments, a repeated query over a single 0-result,
   and say which claims are verified and which are inferred. **A subagent's claim is a hypothesis until you
   checked it yourself** before passing it on (a relayed "these units are variant-only" turned out to be units simply
   missing from a list). **Same for your own scans:** before reporting that existing code lacks something
   (a gap, an "uncovered" case), open two of the hits and read them in full — a scan for one exact name misses variants
   (a suffixed variable name, or the line sitting on the next line).
3. **Check earlier decisions before proposing or asking.** Before you propose a design or ask the user how something works,
   grep the whole debug folder (`investigations\`, `MachineDoc\`, `00_*.md`) for the units and terms involved — not only the
   investigation you are in. A question the user already answered costs their trust — decisions often sit in another
   investigation file or in the module doc. When you find an earlier decision, quote it with its file and line in your proposal.
4. **Base code vs user code, always.** Note for every finding and every change which of the two it is in; a fix
   only in base code of the project is wiped at the next generation.
5. **Skills get the generic lesson only; the project keeps the facts** (names, versions, values go into the debug
   folder first) — see [references/skill-maintenance.md](references/skill-maintenance.md).
6. **One tracker, answered from the script.** Every change, bug, line action and after-download check is a row in
   `00_Tracker.md` with a fixed status word and a target. A decision made in chat goes into the tracker **at once**,
   not "later". "What is still open / what is in this download / anything else?" is answered **only** from the output
   of `tools\status.py` — every open row — never from memory or a context summary: answering from memory repeatedly
   gave "all is well" while agreed changes were still open. → [references/tracker.md](references/tracker.md)

## Workflow in steps

1. **Start** — existing folder: read `00_Index.md`, `00_ProjectRules.md`, run `tools\status.py` for the open
   rows (older folder without `00_Tracker.md`: `00_PendingDownload.md`, and offer to migrate), open investigations; `ListInstances` vs recorded versions; summarise; ask what's on today. New folder: one
   question round, then the skeleton. → [folder-setup.md](references/folder-setup.md)
2. **Read the code** — generator data first, pass 1 structure, pass 2 per module, written down at once.
   → [code-reading.md](references/code-reading.md)
3. **Investigate** — one investigation file per problem; pin the time, logs, map onto code, hypothesis both
   ways, status per reported item, customer reply. → [investigating.md](references/investigating.md)
4. **Change code** — plan (base/user, online change/download), agree, edit, compile, read back + diff.
   → [changing-code.md](references/changing-code.md)
5. **Online / download** — reads, drive objects, live-line writes by the user, baseline before a swap.
   → [online-access.md](references/online-access.md)
6. **Keep the skills right** — at a natural moment, propose generic lessons. → [skill-maintenance.md](references/skill-maintenance.md)

## References

| File | Read when |
|---|---|
| [references/folder-setup.md](references/folder-setup.md) | starting a session (existing or new folder), the folder layout, the `CLAUDE.md` marker |
| [references/code-reading.md](references/code-reading.md) | building `MachineDoc` — pass 1/2, the per-module template |
| [references/investigating.md](references/investigating.md) | a problem to investigate; robot "did something strange"; writing the customer reply |
| [references/tracker.md](references/tracker.md) | any status question ("what is open / in this download?"), a decision to record, before a save or download, migrating an older folder |
| [references/status.py](references/status.py) | copy into the debug folder's `tools\` — prints the open tracker rows and checks |
| [references/changing-code.md](references/changing-code.md) | before any edit — the plan, base vs user code, online change vs download, which tool for the edit, hand edits, dumps, two versions side by side |
| [references/bulk-and-interface-changes.md](references/bulk-and-interface-changes.md) | renames/retyped GVLs across PLCs, ladder/visu references, the same refactor in many POUs |
| [references/regeneration.md](references/regeneration.md) | the user regenerates with the Template Generator |
| [references/online-access.md](references/online-access.md) | reading online, drive objects, writes on a live line, before a download / program swap |
| [references/skill-maintenance.md](references/skill-maintenance.md) | proposing a change to this or another skill |
| [references/dump_project.py](references/dump_project.py) | dumping a whole project to text (for diffs and read-backs) — don't write a new one |
| [references/dump_full.py](references/dump_full.py) + [references/diff3.py](references/diff3.py) | merging two branches: a complete dump incl. graphical/non-text objects, and a 3-way compare per object (changing-code.md). A plain version compare goes through version-compare ([[Team-Codesys--tools]]) |

---
*Versie 1.0.4 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
