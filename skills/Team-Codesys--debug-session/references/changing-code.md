# Changing code

1. Write the plan in the investigation's **Fix plan**: POUs, exact change, why, risk, how to verify.
   **Say whether each change is in base code or user code:**
   - **User code** — the fix lives in this project only.
   - **Base code** — a fix made only in the project is wiped at the next generation. The plan must say
     how it gets into the **base project** (so it is regenerated), and whether the other projects on
     the same base (other PLCs, other machines) have the same bug. Never quietly patch base code in the
     project as if it were permanent.
     If the project's base is **frozen** (see `00_ProjectRules.md`), the fix goes into the project's own
     base copy; say whether it is also worth porting to the current template.
   - Project-specific logic never goes into base code; put it in user code.

   **And say whether it is an online change or needs a download.** Online-changeable = only code in
   existing POUs, no new variables/objects/types. New variables, a changed struct, a new FB → download.
   Every agreed change gets a row in **`00_Tracker.md`** ([tracker.md](tracker.md)) with its target: a change
   that needs a download is implemented at download prep (after re-reading the POUs in the then-loaded version)
   or earlier when the user wants it in the coming download; an online-changeable fix can go in right away if
   the user wants.
   Either way the row moves through `InProject` → `Saved` → `Downloaded` → `Verified`, so the tracker is the
   one place that says what is on the line, what is in the project and what is still coming.
2. Check it against [[Team-Codesys--programming]], [[Team-Codesys--naming-conventions]] and
   `00_ProjectRules.md`.
3. **Agree with the user.** Then edit.
4. `Compile` (errors only). A POU no task reaches isn't compiled — make sure new code is reachable.
5. **Read back and diff:** dump the changed objects after the edit and diff them against a dump from
   before (both in `scratch\`) — the diff must show exactly the intended change and nothing else.
6. Report what changed; set the tracker row to `InProject`. The user saves or closes the project → `Saved`;
   downloads → `Downloaded`, target `verify`.
   **Don't remind the user to save** — not after an edit, not in a status answer. Unsaved work is rare (only after an
   ME crash) and the reminders are noise. When you need a project saved (before a download, a restart, a risky
   change), ask once: the user saves it — or you, only when the session setting allows Claude to save and the user
   says so at that moment. On a newly opened project, check that your earlier edits are in it.
7. Update the investigation's **Status** with the project version the change went into.

## How to make the edit
Tool limits: see `reference\` of the debug folder and [[Team-Codesys--mcp]] (sections ChangeCode and RunScript).
- a change or insert at a unique anchor → `ChangeCode` (`oldString` may span several lines; line endings
  are normalised, and the written text is read back);
- a change that must match a pattern or several places with conditions → a small inline `RunScript` that
  builds old/new text with escapes, requires **exactly one** match and otherwise changes nothing;
- the same change in many POUs → the bulk pipeline ([bulk-and-interface-changes.md](bulk-and-interface-changes.md)).
  Don't build scripting infrastructure for a handful of edits.

## The user makes a small agreed edit by hand
Re-read the POU from the MCP and compare it with the version read before (save both to `scratch\` and
diff): confirm that exactly the intended line changed, and check the edit covers the case that was
analysed (e.g. every message step of the FB, not just the one named). Record it in the tracker row
(`InProject` / `Saved`) and the investigation, and later as `Downloaded` when the user says so.

If the user is logged in online: no new objects can be added — fold new code into existing methods.

## Dumping a whole project to text (for diffs and read-backs)
Use [dump_project.py](dump_project.py) — don't write a new one. Set `OUT` to an empty folder in
`scratch\` and send the script through `RunScript`. It writes `textual_declaration` +
`textual_implementation` per object, files named by a **hash of the object path** (path in the first
line + an `_index.txt`) — full paths as file names exceed the Windows path limit in synced folders.
Because the format is always the same, two dumps diff by object path. It reads the project of the
instance it runs in; several PLCs → once per MCP instance.

**The text dump misses everything that isn't text:** SFC/ladder/FBD bodies, tasks, devices (drives, SLC),
symbol configuration, recipes, visualisations, library manager. **What changed between two versions**
(release notes, review): use version-compare, [[Team-Codesys--tools]] → references/version-compare.md.
**Merging two branches**, where every object must be checked, including graphical ones: use
[dump_full.py](dump_full.py). It writes the same text files, plus a native XML export of every non-text object
(volatile timestamp lines stripped) and an `_objects.txt` with a content hash per object. Call it with
`OUT_ARG=…; NAT_ARG=…; execfile(r'<path>\dump_full.py')`. `OUT_ARG` (text files + `_objects.txt`, the
evidence) goes in the debug folder; `NAT_ARG` (the raw XML) in a local temp folder, not a synced one:
a medium project takes several minutes and produces a few hundred MB of XML.

**Merging two branches** (two people continued from the same version):
- Dump the common ancestor as well as both branches, and compare per object with [diff3.py](diff3.py)
  (`base ours theirs`). Objects changed on one side are taken from that side. Objects changed on both
  sides are a conflict: show it, never merge it automatically.
- Many native-XML differences are noise: the same lines in a different order (visus re-serialised),
  or only GUIDs that differ (a folder recreated). Check by comparing the sorted lines with the GUIDs
  masked out before you call something a change.
- Copy added objects with `ExportNativeObject` / `ImportNativeObject` (parent path, `replace=false`).
  Write changed text objects from the source text (`textual_*.replace`), guarded: only write when the
  target still equals the base.
- Afterwards, dump the result again and check every object against the side it should come from.
  Safety objects must be identical to their source.
- Task POU-call entries can't be exported: compare tasks with `GetTasks`.

## Old and new version side by side
The user may open the new project version in an extra MCP instance (the new version on its own port
next to the running one). Target it by project name (`ListInstances`), and make the read-back diff
across the two instances: `RunScript` writes each POU text to a file (`io.open(..., encoding='utf-8')`,
closed afterwards — see [[Team-Codesys--mcp]] → RunScript), then a plain `diff`. The diff must show only
the intended change plus changes already known for that version.
