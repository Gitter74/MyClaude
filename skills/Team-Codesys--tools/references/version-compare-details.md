# Comparing two libraries / projects (git-style change report)

Purpose: produce a detailed, reviewable changelog when a library or a project moves from one version
to the next — usable as the backing document for the ReleaseNotes entry. (Formerly *library-compare*;
the examples below are mostly libraries, but every step works the same on a `.project`.)

## Why not use Machine Expert's own "Project compare"

ME's `Project → Compare...` throws

    Item has already been added. Key in dictionary: '49'   Key being added: '49'

when comparing our merged `AUT_Trajectories_PD_V2.3.1.0_ME2.2.2` against the official
`AUT_Trajectories_PD_V2.3.0.1016_ME20`.

Established facts:

- Our merged library is structurally clean — 227 objects, **no duplicate names under any parent and no
  duplicate GUIDs** (a duplicate object was the prime suspect; ruled out).
- The two files were written by **different Core versions**: ME2.0 = `Core 3.5.16.3`,
  ME2.2.2 = `Core 3.5.19.40`.
- Inside a `.library` (a ZIP), object `.meta` records contain **no names**. They reference strings via
  **integer ids** in `__shared_data_storage_string_table__` / `__shared_data_storage_schema_table__`.
  Those tables are produced by the Core assembly and differ between versions (5981 vs 5106 bytes here).

Best explanation (consistent with the evidence, not proven): a compare loads both projects into one
instance, and an id such as 49 means something different in each file → `Dictionary.Add` collision.
The dialog shows no stack trace because it is a generic .NET `ArgumentException` deep in the load layer.

**Decisive test if it ever matters:** compare two *same-profile* libraries (e.g. official 2.3.0.1015 vs
2.3.0.1016, both ME2.0). If that works, the cross-profile explanation holds.

**Workaround inside ME:** open the older library, let ME update it to the 2.2.2 profile (or Save As a
copy), then compare — both sides then share one Core version.

## The tool

Built on the **scripting object model**, not the file format — the object model is stable across ME
versions, which is exactly what the on-disk format is not.

| file | runs where | does |
|---|---|---|
| `scripts/version-compare/me_snapshot.py` | inside ME (IronPython 2.7, via MCP `RunScript`) | dumps the open project to a normalized text tree |
| `scripts/version-compare/me_report.py` | outside ME (Python 3) | diffs two snapshots → Markdown report |

### Snapshot layout

```
OUT_DIR/_project.md        title / version / company / namespace / author / released
OUT_DIR/_libraries.md      library references: placeholder (+default/effective) vs fixed
OUT_DIR/_tree.txt          object tree with resolved types
OUT_DIR/<path>/<name>.st        declaration + implementation per object
OUT_DIR/<path>/<name>.visu.xml  native XML per visualisation
```

Everything is newline-normalized and emitted in sorted order, so a diff only shows real changes.

### Procedure

`projects.open()` / `.close()` drive this **without** raising the "update project" dialog, so a whole
dossier does not need one MCP call per step — `scripts/version-compare/me_snapshot_batch.py` snapshots a list of libraries
in one `RunScript` call:

```python
JOBS = [("AUT_Toolbox|old", r"...\ME\AUT_Toolbox\AUT_Toolbox_V1.0.0.2005_ME20.library", r"C:\...\old"),
        ("AUT_Toolbox|new", r"...\New libs\AUT_Toolbox_V1.0.2.0_ME2.2.2.library",       r"C:\...\new")]
LOG_PATH = r"C:\...\batch.log"
execfile(r"%USERPROFILE%\.claude\skills\Team-Codesys--tools\scripts\version-compare\me_snapshot_batch.py")
```

`execfile` needs the absolute path; `%USERPROFILE%` is not expanded inside IronPython, so fill in the
real profile folder.

The whole 18-library dossier ran as 6 such calls. For a single library the manual route also works:
`OpenProject` → `RunScript` with `OUT_DIR` + `execfile(me_snapshot.py)` → `CloseProject`.

> **Keep the snapshot root short.** Object trees are deep
> (`AUT_Template_PD\Axis_Function_Blocks\4_FunctionBlocks\0_PD3_Axis\FB_AUT_AXIS_TPL\Private\...`) and
> Windows' 260-char MAX_PATH aborts the run mid-way. `me_snapshot.py` writes via a `\\?\` prefix which
> lifts the limit, but `me_report.py` (CPython) still reads normal paths — a root like
> `%TEMP%\ms` keeps everything comfortable. This bit 8 of 36 snapshots on the first run.

Then:

```
python "%USERPROFILE%\.claude\skills\Team-Codesys--tools\scripts\version-compare\me_report.py" <snap_old> <snap_new> -o report.md \
    --title "AUT_Trajectories_PD 2.3.0.1016 -> 2.3.1.0"
```

Because the snapshot is a plain text tree, `git init` + commit-old + commit-new + `git diff` also works
and gives real git tooling (blame, `--stat`, per-file history) — `me_report.py` is just the readable
Markdown wrapper.

### What the report contains

Project-info diff, library-reference diff, folder renames, added / removed / renamed-moved objects, a
unified diff per changed object, and the full text of added objects.

### Moves and folder renames (user feedback 2026-07-15)

Pairing moves by *identical content only* is not enough: renaming a folder while the objects also change
(`AUT_Translation` `FBs/Privates` → `FBs/Private`, with the error system added in the same round) listed
all 8 objects under **both** Added and Removed — reading as if the library gained and lost them.

`guess_moves()` therefore runs two passes: identical content, then **same object name + content
similarity**. `folder_renames()` collapses moves whose paths differ in exactly one segment into the
folder rename that explains them, so you read one row instead of 87.

**Similarity alone is not enough.** After PD3Control's root rename `AUTOMOTION.PD3Control` →
`AUT_PD3Control`, objects such as `AssignAnalogInput.st` were *also* heavily rewritten and scored
**0.49–0.81** — under the threshold, which cannot be lowered (unrelated same-name objects score ~0.70).
They were listed as both added and removed even though their identity is obvious. So a third pass,
`pair_by_folder_rename()`, uses the rename as evidence: once it is established from other moves, an
**identical relative path underneath it is the identity** — same folder, same name, same position. No
similarity needed. It loops, because a rename can reveal pairs that establish a further rename.

**Renames nest.** PD3Control renamed its root *and* `PRG_GCodeMotion/Privates` → `Private`; those 13
moves differ in two segments, so a single pass sees neither. `folder_renames()` therefore applies the
renames it found to the old paths and looks again, reporting the inner rename relative to the renamed
outer folder.

**The count is every object under the prefix, not just the fingerprints.** PD3Control's root rename
fingerprints on 74 single-segment moves but 87 objects sit under it; reporting 74 against a `moved` total
of 87 invites exactly the doubt it should remove.

**Convention renames need a curated list — nothing in the data can find them.** `PRG_ReleaseNotes` →
`ReleaseNotes` (required by [[Team-Codesys--aut-libs]] → references/conventions.md) defeats every automatic
signal:

| signal | says |
|---|---|
| name | different (`PRG_ReleaseNotes` vs `ReleaseNotes`) |
| path | different, so the folder rename does not map it |
| content similarity | **0.119** — *lower* than `SetError` vs `ClearError` (**0.135**), two genuinely unrelated objects in the same folder. Any rule loose enough to catch the real rename mis-pairs those first. |
| GUID | different — and GUIDs are no help here at all: the merged libraries rebuilt their AUT subtree, so every object in it has a fresh GUID (verified on PD3Control: **0** objects share a GUID across a move; the 322 GUIDs that do match are the vendored `GCodeMotion_SE_v1.6.1.0` folder, copied verbatim at an unchanged path) |

So `KNOWN_OBJECT_RENAMES` in `me_report.py` lists them explicitly. That is a documented fact about our
conventions, not a guess — and it keeps the similarity threshold high enough to stay safe.

Effect on the dossier: AUT_Translation `+17 −8` → **`+9 −0`** (all 8 "removals" were moves);
AUT_PD3Control `+35 −31` → **`+6 −2`** with 88 moved, and what remains is real: the added error system,
`ClearError` in, two `SetError` out.

**Calibration matters here** — a wrong pairing hides a genuine add *and* a genuine remove:

| | ratio |
|---|---|
| genuine pairs (real `Privates` → `Private` rename, content also changed) | ≥ 0.977 |
| two unrelated objects that merely share a name | 0.697 |

Threshold **0.85**. `quick_ratio()` is an optimistic upper bound (it rated that unrelated pair 0.708, and
at a 0.6 threshold it *did* pair them in testing) — it is used only as a cheap pre-filter, and `ratio()`
makes the decision. Unmatched objects stay reported as added/removed rather than being guessed into a
pair. A move whose content also changed is marked `(+changed)` and still gets its full diff.

**Library references are rendered as an old-vs-new table, not a diff** (user feedback 2026-07-15: a diff
puts all removed lines in one block and all added lines in another, so you cannot see what replaced
what). Rows are keyed on the library itself, which also keeps a **fixed → placeholder** switch — the core
of the ME2.2.2 migration — on a single row instead of an unrelated remove + add. Unchanged references
collapse into a `<details>` block.

Three things that key must survive, all found on real data:

- A placeholder's row is keyed on its **default** resolution, not its effective one — the effective
  resolution can be absent.
- Keys are **lower-cased**: ME2.0 Trajectories declares `#system_visuinputs` → `visuinputs (system)`
  where ME2.2.2 has `#System_VisuInputs` → `VisuInputs (System)`. Case-sensitive keys split them.
- `effective_resolution` reports the literal string **`None`** when the declared version is not installed
  in the running ME. Parsed naively that becomes a library named "None". This is also a reminder that
  *effective* resolution is a property of the installation, not of the file; the report footnotes it.

### Library parameters (GPL) and the project-only sections (user feedback 2026-08-13)

Three report sections are **project-only** and are omitted when the compared snapshots are a `.library`:
the **GPL library-parameters** table, **Task configuration** and **Device settings**. A library has no
tasks and no devices, and its own parameter defaults are set at the GVL declaration — so they already show
up as ordinary declaration diffs, and a separate GPL table for a library would only restate them. For a
**project** all three stay: a changed cycle time or device parameter is a release-note fact in its own
right.

The report tells library from project via `is_library_snapshot()`: the `File` line in `_project.md` ends
in `.library` (fallback for older snapshots: no devices *and* no task configuration were dumped).

The GPL table itself (project only) reports **only parameters whose value actually changed** — not the
full list. Two subtleties, both from real data:

- ME stores only overrides that **differ from the library default**, so a parameter nobody overrode is
  absent, and stays absent after a bump that introduced it. The report says so, and points at ME's
  *Library Manager → Library Parameters* dialog for current-vs-default.
- The same parameter can be stored **several times per manager** (the same library pulled in along two
  dependency paths). Change detection compares the **distinct** values (a different *count* of the same
  value is not a change), and identical repeats are collapsed to one entry with a `×N` count instead of
  printing `4, 4, 4`.

### Formatting is not a change (user feedback 2026-07-15)

Re-declaring a POU in Machine Expert re-aligns the whole declaration and upper-cases type names:

```
-    i_sFileName      : sRecipeFileName;              →   +    i_sFileName    : SRECIPEFILENAME;
-    i_stConfiguration : ST_RecipeManager_Configuration;  +    i_stConfiguration : ST_RECIPEMANAGER_CONFIGURATION;
```

It also **reorders** the VAR block, which a sequence diff reports as a delete + an insert per line — 17
lines of noise around one genuinely new variable.

IEC 61131-3 is **whitespace- and case-insensitive** for identifiers and keywords, and declaration order
inside a POU's VAR block is meaningless — so none of that is a change, but diffed literally it buries the
line that really moved. Three mechanisms handle it:

1. `normalize_st()` — the semantic form of ST source (literal-aware; see the table below).
2. `udiff_st()` — matches lines on their normalized form but **prints the original source**, so an object
   with *both* a real change and a re-alignment shows only the real change, with re-aligned lines as
   plain context. Blank-line additions/removals are suppressed and an all-blank hunk is dropped. Used for
   **implementations**, where order is behaviour.
3. `udiff_decl()` — compares a **declaration** as a multiset of normalized lines, so a reorder vanishes
   and only genuinely added/removed declarations remain (header: `@@ declaration (order ignored; N
   unchanged declarations) @@`). Lone `VAR` / `END_VAR` keywords are ignored — meaningless once order is;
   a removed block still shows via its variables.

An object is listed under **Formatting-only objects** when the resulting diff is *empty* — i.e. nothing
semantic survived. Classifying on the diff itself avoids the trap of an object landing under "Changed"
with nothing to show.

**Order-insensitivity is applied per object kind**, from the `(* === KIND : name === *)` header the
snapshot writes:

| kind | declaration | why |
|---|---|---|
| POU / Method / Action / … | order **ignored** | VAR block order is meaningless |
| **DUT** | order **kept** | a DUT is a STRUCT: field order *is* the memory layout, and this codebase does `SysMemMove`/pointer casts over those structs and shares them with the HMI |

Implementations always keep order — reordering statements changes behaviour.

**What must NOT be normalized** — the reason this needs a real tokenizer rather than a regex:

| must stay significant | why |
|---|---|
| string literals (`'…'`, `"…"`) | `'Reset Errors'` ≠ `'reset errors'`, and `'a  b'` ≠ `'a b'` — values, not layout. `$` escapes (`'it$'s'`) are handled. |
| a space **between two word characters** | `INT X` is two tokens, `INTX` is one. Only spaces *not* flanked by `[A-Za-z0-9_]` are dropped, which is what makes `INT:=2000` == `INT := 2000`. |
| project metadata (`_project.md`) | it is not ST. Case-folding there would have hidden the real `Author: Automotion NL → NV` fix. `diff_meta` therefore uses the plain `udiff()`. |
| statement order in an implementation | `a(); b();` ≠ `b(); a();` — only *declarations* are order-free. |
| field order in a DUT | it is the memory layout. |

Known trade: ignoring declaration order also ignores a reorder of `VAR_INPUT`/`VAR_OUTPUT`, which would
matter for *positional* FB calls. The AUT code uses named arguments throughout and added/removed inputs
still show, so this is accepted deliberately.

There is a self-test for exactly these cases; run it after touching `normalize_st`:

```python
from me_report import normalize_st as N
assert N("c_i : INT:=2000;") == N("c_i  :  INT:= 2000;")     # layout
assert N("VAR INT X;")       != N("VAR INTX;")               # token boundary
assert N("q:='Reset Errors';") != N("q:='reset errors';")    # literal
```

### Line numbers instead of `@@` headers (user feedback 2026-07-15)

Diffs carry real line numbers per line rather than the unified-diff header `@@ -11,6 +11,14 @@`, which
encodes start+count for both files and exists for patch tools, not for reading:

```diff
     9| 
+   10| 	//New error system bridge: mirror the consolidated trajectory error into q_stErrorInfo
+   11| 	fbError.LinkFeedback(i_rxError:=xDummyErr, ...);
    18| q_xReady:=pstInternal^.xReadyToReceiveNewPoints;
```

A `-` line only exists in the old file and a `+` line only in the new one, so each line is numbered in
the file it belongs to. Context lines show the **new** text with the **new** number — the two versions of
a context line can differ in layout (they matched on their normalized form), and the number must point at
the line it is showing. `⋮` marks unchanged lines skipped between hunks. `+`/`-`/space stays in column 0
so the block still highlights. The project-information diff drops the header too — it is a handful of
metadata lines.

Numbers refer to the position in the **whole object**, not in the section being diffed: an object's
snapshot is `header + declaration + (* --- implementation --- *) + implementation`, so `udiff_st` gets an
offset per side (`decl.count('\n')`). Numbering per section made the implementation restart at 1, so a
declaration line 93 was followed by an "implementation line 38" and the numbering appeared to run
backwards. The offsets differ per side because the two declarations are not the same length.

There is a self-check for this — worth running after touching the numbering, since it caught a real bug
(context lines printed the old text under the new number, 120 mismatches):

```python
# for each '### `path`' diff block, re-read the snapshot files and assert
#   '+'/context line N == new_file[N-1]   and   '-' line N == old_file[N-1]
```

Last run: **8583 numbered diff lines across 18 reports, 0 mismatches.**

**The POUs ME generates from the project properties are excluded by default** — the whole
`Library Information` folder (`GetLibVersion`, `GetLibVersionNumber`, `IsLibReleased`; user decision
2026-07-15) and `Project Information/GetTextProperty(2)` (user decision 2026-08-12). They are
*generated*, so they diff on every version bump while only restating what the Project-information
section at the top of the report already shows. The report says so explicitly;
`--include-generated` (old name `--include-libinfo`, still accepted) brings them back.

## Settings are not code (`_tasks.md`, `_devices.md`)

One release of a machine project changed the sercos task from 10 to 25 ms and **nothing else**. A snapshot
of declarations + implementations reported "no functional change" for a release that changed the
machine's bus cycle. So the snapshot also dumps the settings that live in the object tree, and the
report gives them their own sections *before* the code diffs.

Probed on a two-controller machine project (2026-08-12), ~1400 objects: 2 applications, 2 task
configurations, ~20 tasks, ~200 devices, ~6900 parameters (most of them with a value, default or mapping).

**`dir()` is useless here.** Tasks and devices come back as `ExtendedObject[IScriptObject]`, a proxy
that attaches the scripting members dynamically: `dir()` lists only `Equals`/`GetHashCode`/`ToString`
and hides the entire API. Ask for attributes **by name**. And do not lean on
`getattr(o, name, default)` — it swallows only `AttributeError`, while these DeviceObject properties
throw .NET exceptions (`Operation not allowed on simple types` on `EnumerationValue`/`MinValue` of a
non-enum parameter), which aborts the snapshot instead of skipping one value.

| what | how |
|---|---|
| recognize | `o.is_task_configuration`, `o.is_task`, `o.is_device`, `o.is_application` (markers work even though `dir()` hides them) |
| task settings | `t.priority`, `t.interval`, `t.interval_unit`, `t.event`, `t.external_event` |
| watchdog | `t.watchdog` → `ScriptWatchdog`: `.enabled`, `.time`, `.time_unit`, `.sensitivity` |
| POU calls | **child objects** of the task (type `413e2a7d-…`), and their order IS the execution order — do not sort them |
| device id | `d.get_device_identification()` → `DeviceId`: `.type`, `.id`, `.version` |
| parameters | `d.get_all_parameters()` → `Parameter`: `.Id`, `.VisibleName`, `.Description`, `.Value`, `.DefaultValue`, `.EnumerationValue`, `.Unit`, `.ParamType` |
| I/O mapping | `param.IoMapping` → `.IecAddress` + `.VariableMappings` → each `.Variable`, `.CreateVariable`, `.IsUnusedMapping` |

`export_native` is *not* the route: on a task configuration it exports the container only (5 KB, no
intervals), and on a device it dumps 383 KB of GUID-laden XML per controller.

**Intervals are canonicalized to ms.** One and the same task configuration reports some intervals as
an IEC literal (`t#100ms`) and others as a bare number with the unit in `interval_unit` (`25` + `ms`).
Diffing the raw strings would report a change of editor notation as a change of cycle time, and would
call `25` and `t#25ms` different.

**Every hunk carries its heading trail** (`in: /LMC_A/Plc Logic/Application/Task Configuration >
Sercos`), the way git diff shows the enclosing function. Without it the diff is unreadable in exactly
the cases these files exist for: a project with two controllers shows `- Interval: 10 ms` twice with no
way to tell which controller changed (user remark 2026-08-12), and a changed device parameter sits
dozens of lines below its `## <device path>` heading. Two details that make it correct rather than
decorative: the trail is anchored on the first **changed** line, not on the first line of the hunk
(three lines of leading context reach back into the previous task), and it is suppressed only when a
`##` heading is already in the leading context — testing for *any* heading would suppress it precisely
where a hunk opens with an uninformative `### Sercos`.

Two deliberate limits, both stated in the report: parameters with no value, no default and no mapping
are skipped (containers and online-only diagnostics, empty offline), and the device diff is capped at
400 lines because one inserted I/O module shifts every address behind it.

**Na elke wijziging aan `me_snapshot.py`: één keer echt uitvoeren.** Het script wordt door ME
ge-`execfile()`'d, dus een `compile()`-check vindt alleen syntaxfouten. Een verwijderde constante die
nog gebruikt wordt (`NameError: global name 'TEXTLESS' is not defined`, 2026-08-12) komt pas boven bij
uitvoeren -- en dan is een hele ketenrun al mislukt. De check kost 30 seconden op het open project:

```python
compile(open(SNAP).read(), SNAP, 'exec')     # syntax + non-ASCII
OUT_DIR = r'C:\...\short\smoke'; PROJ = projects.primary
execfile(SNAP)                               # de echte test: NameError, ontbrekende functie, ...
print(_COUNT, _NOTES)
```

**Declared is not resolved.** On a reference obtained from `ref.get_dependencies()`, `name` is the
version the PARENT library declares, not the version in use. The resolved one is `ref.managed_library`:

```
AUT_TPL_PD, 5.0.5.0
     AUT_Motion_PD, 6.0.1.8                       <- ref.name        (declared by AUT_TPL_PD)
     [managed_library: AUT_Motion_PD, 6.0.2.0]    <- ref.managed_library (what ME uses)
```

Reading `name` on dependencies makes a correctly updated project look half-migrated -- it reports old
versions that the Library Manager does not show anywhere, and the same library appears in four
"versions" at once (those are four parents each declaring their own). For anything about which version is
actually used, read `managed_library`; for a placeholder, `effective_resolution`.

**Visualisations** are reported as changed/unchanged only: the exported native visu XML is huge (~6400
lines each), so a line diff is noise. `--full-visu` inlines the diffs anyway.

**A visu is not just the drawing.** Machine Expert stores, inside every visu, a cache of what the visu
*element libraries* provide. Upgrading those libraries (this dossier: `visuelemswincontrols`
3.5.16.30 → 4.4.0.0) rewrites that cache wholesale — so **every** visu differs while nobody touched a
drawing. `me_report.py` parses the visu and drops those sections before comparing:

| dropped | what it is |
|---|---|
| `FbMethods` | framework method registry (name → guid). The newer ME adds `GetElementName` to every visu — the notorious "1-line difference". |
| `TypeNode*` (`TypeNodeAttributes`, `TypeNodeAttributesData`, `TypeNodeType`, `TypeNodeIdLong`, `TypeNodeName`) | cached property *schema* of each element type (`SortFlag`, `Editable`, `Category`, `Storable`, …). Comes from the library, not from the user. |
| `LibraryId` | which element-library version an element came from (already reported under Library references). |
| `Timestamp`, `UniqueIdGenerator` | export moment and an internal counter. |
| the ACL `<Entry>` (`VerbToPermissionId` / `Acl` / `AclEntries`) | per-object access rights — 19 lines, not content. |

GUIDs are tokenized and hashtable `<Entry>` children are sorted, because a .NET Hashtable serializes in
arbitrary order and would otherwise diff as a large reordering.

Effect — this is the difference between a useless report and a usable one:

| library | before | after |
|---|---|---|
| AUT_ATV_PD | 15 of 15 changed | **5 of 15** |
| AUT_Template_PD | 73 of 73 | **16 of 73** |
| AUT_Motion_PD | 14 of 14 | **3 of 14** |
| AUT_Toolbox | 4 of 5 | **1 of 5** |

Verified that this hides nothing: FB_ATV still reports its real edits (a coordinate `53` → `50`, a format
string `%X (hex)` → `%s`, and `fbAxis.i_pstSTAT^.stError.dwErrorNr` → `fbAxis.sErrorNumber` from the error
system).

What remains large (FB_ATV_EXTRA_DIAGNOSTICS: 2056 lines) is genuine content difference, but usually
still upgrade fallout: the newer element library gives a table element a different *property set*
(`AnimationDuration`, `ElementVersion`, `TabOrder`, …), which is real data in the file even though nobody
redesigned the screen. Distinguishing that from a deliberate edit is not something the XML supports.

A text-level fallback (`_normalize_visu_textual`) is kept for exports that will not parse, so one odd
file cannot break a whole dossier run.

> Gotcha worth remembering: the GUID placeholder must not contain `<`. Substituting GUIDs with `<guid>`
> first silently broke the Entry regex (which matches values with `[^<]*`), so the reorder filter matched
> nothing. The placeholder is `~guid~`.

### Type GUID map

`obj.type` returns a GUID; `me_snapshot.py` maps the known ones (POU, DUT, Folder, Action, Method,
Property, Accessor, GVL, Interface, Visualisation, TextList, ProjectInformation, LibraryManager,
ProjectSettings, VisualizationStyle, ImagePool, ExternalFile). Unknown types fall back to the raw GUID,
so they still diff correctly.

## The dossier

`reports/` holds one report per library (official → merged), plus `reports/README.md` as the index.
Generated 2026-07-15 for all 18 merged libraries; `AUT_Error` has none (new library, no predecessor).

## API gotchas found while building this

- `dir()` on a `ScriptObject` **hides** dynamic members — `getattr(o, 'is_pou', False)` silently returns
  `False`. Use `obj.type` (GUID) for the object kind; only `is_folder` is reliably exposed.
- Library references are two different types: `ScriptPlaceholderReference` (use `placeholder_name`,
  `default_resolution`, `effective_resolution`, `is_redirected`) and `ScriptManagedLibraryReference`
  (only `name` is readable — `effective_resolution` **throws**). Branch on `r.is_placeholder`.
- `project.get_project_info()` has **no** `GetValue()`; use attributes `title`, `version`, `company`,
  `default_namespace`, `author`, `released`.
- There is **no** compare/diff API on `projects`/`system`. ME's own command exists in `system.commands`
  (tokens `project compare`) but only opens a modal file picker → unusable from scripting.

## Is this a "hook"?

No — and it is worth being precise, because ME has **no event-callback hooks** at all (see
`codesys-mcp-status.md`). The right shapes are:

1. **An MCP tool** `CompareLibraries(fileA, fileB) → report.md` that performs the open/snapshot/close
   cycle itself. This is the real win: today it takes several manual MCP calls.
2. **A release step**, not an event hook: run it when bumping a library version and paste the result under
   the new ReleaseNotes entry.
