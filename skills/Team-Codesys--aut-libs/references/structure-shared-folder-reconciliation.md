# Making `AUT_Motion` / `AUT_ATV` truly shared between PD and M2xx

Status: **DONE — both M2xx libraries generated and verified byte-identical** (2026-08-05).

## Outcome (2026-08-05)

Both `AUT_Motion_M2xx_V6.0.2.0` and `AUT_ATV_M2xx_V6.0.2.0` were produced, build clean (0 errors), and are
installed in the repo. The user rejected the "clone PD" route (it would drag PD's library manager into M2xx);
the chosen method keeps **M2xx as the base** (its library manager + addon preserved) and copies **PD's shared
`hoofdcode`** into it.

**Method (cross-project, via `RunScript` scripting API — MCP has no move/copy tool):**
1. In merged PD: make the shared folder self-contained, then `proj.export_native(<all objects under the
   folder>, path)`. Note: `export_native` does **not** recurse — pass the flattened descendant list, not just
   the folder. `obj.move(newParent)` reparents objects (used to pull the root GVLs into the shared folder).
2. Open official M2xx (newest: Motion 6.0.0.3, ATV 6.0.0.5). Delete its drifted shared folder
   (`obj.remove()`), `proj.import_native(path)` (imports the whole subtree, reconstructs the tree; on a
   name/GUID clash with an existing folder it MERGES — so delete first).
3. Library manager: keep M2xx's platform libs; only bump the AUT_* refs to the merged versions
   (`UpdateLibraryVersion`) and **add `AUT_Error 1.0.1.9`** (required by the new error system — the one
   unavoidable library-manager change). Then `proj.update_project()` upgrades ME2.0→ME2.2.2 and resolves the
   SE/system libs. Set version 6.0.2.0, append ReleaseNotes, `SaveProjectAs` to New libs, install.
4. Verify: snapshot both libs (`me_snapshot.py`), `diff -rq` the shared subtree; `.st` must be empty,
   `.visu.xml` diffs must vanish under `me_report.normalize_visu` (visu cache drift).

**Verification results:**
- **AUT_Motion:** 164/164 `.st` byte-identical; 13/14 visus identical, 1 (`FR_AXIS_EXTRA_DIAGNOSTICS`) differs
  only in one project-local textlist ID (2118 vs 2008 — same text, benign).
- **AUT_ATV:** 106/106 `.st` byte-identical; 15/15 visus identical after normalisation. Fully clean.

**Two ATV-only reconciliations (Motion needed none of these):**
- Dead line `pAxis_ATV_EIPSlaveDiag^._sIPAddress;` in `FB_ATV_BASE/WriteParameter` (a bare field read, no
  effect) compiles on PD (real EIP type) but FAILS on M2xx (its EIP alias points to a dummy without
  `_sIPAddress`). Removed in **both** PD and M2xx (identical neutral comment) so the folders stay identical.
- The shared `FB_ATV_Sercos` reads `PRG_IFSercos.State`, a program that lives in the **PD addon**; M2xx's addon
  lacked it. Added a minimal **dummy `PRG_IFSercos`** (`VAR State: INT;`) to `ADDON_ATV_M2xx/Dummies/PDL` —
  exactly the addon's purpose (stub missing hardware). Only `.State` (read, compared to 0/11) is used.

**FB_BASE (Motion) reconciliation:** merged PD's `FB_BASE` used `pAxis_EIPSlaveDiag`/`pfbGetAttribute`/
`itfEIPService`/`pfbSetAttribute` in Read/WriteParameter (guarded by `{IF defined(EIPS_Scanner)}`) but never
declared them. Added the 4 declarations **unguarded** (M2xx's style — `{IF defined}` is NOT allowed in the
declaration part; the implementation guards stay). Also folded M2xx's `'BRAKEENABLE'` fix into
`FB_AXIS/AllCodeForDebug`. The `FB_AXIS_LXM` annotation-style difference (E) was moot — M2xx inherits PD's copy.

---

_Original plan below (superseded by the outcome above)._

Status when written: **analysis done, decisions taken, implementation pending** (2026-07-15).

## Decisions (user, 2026-07-15)

1. **DriveParameters: both lines go to the new system.** M2xx adopts PD's
   `Tools/AUT_DriveParameters/FB_DriveParameters` (which carries the error system); the old
   `Internal/Extra/FB_DriveParameters` goes. This settles group C as well (take PD's drive-parameter hooks).
2. **The shared folder becomes self-contained.** The three GVLs move into `AUT_Motion/Data Types`
   (M2xx's placement) — for PD that means moving them off the project root. A shared folder must not
   depend on objects outside itself.

Follow-on choices, unchanged from the recommendation: **D** take PD, **E**/**F** take M2xx, **A**/**B**
unify with the existing `{IF defined (…)}` pragmas.

## Why this exists

The intent of the library layout is: the `AUT_Motion` (resp. `AUT_ATV`) folder holds the code that is the
same for both controller families, and the difference lives in `AddOn_Motion_PD` / `AddOn_Motion_M2xx`.

That intent is **not what the current official libraries actually contain**. Comparing the two official
libraries *at the same version* (PD 6.0.0.3 vs M2xx 6.0.0.3 — so version drift is excluded):

| | AUT_Motion | AUT_ATV |
|---|---|---|
| objects that differ in content | **9** | **2** |
| objects only in PD | 20 | 0 |
| objects only in M2xx | 8 | 0 |

Reports: `reports/shared-reconciliation/` (local working folder of the original reconciliation, not in the repo).

So the M2xx libraries cannot be produced by dropping the merged `AUT_Motion` folder into the M2xx
library — that would silently delete M2xx code from `FB_AXIS` and `FB_BASE`. The shared folder has to be
reconciled first (user decision 2026-07-15).

## What actually differs — and it is mostly drift, not platform

The important finding: **only `FB_BASE` (+ its Read/WriteParameter) is genuinely platform-specific.**
Everything else is the two lines having drifted apart, and **drift goes both ways** — M2xx is ahead on
three items.

> **The raw diff sizes are misleading — measure them folded.** M2xx re-declared its POUs at some point:
> alignment was stripped and per-variable `{attribute 'conditionalshow' := ''}` + `///` doc comments were
> added. Folding that away (`normalize_st` + ignoring those annotations) shrinks the problem drastically:
>
> | object | raw diff | real functional diff |
> |---|---:|---:|
> | `FB_BASE` | 431 | **91** — and ~85 of those are comments/dead code M2xx removed |
> | `FB_AXIS_LXM` | 38 | **0** |
> | `FB_AXIS` | 6 | **3** |
>
> So `FB_BASE` is **not** 431 lines of platform code. Its genuine content delta is: 4 EtherNetIP
> declarations (`pAxis_EIPSlaveDiag`, `pfbGetAttribute`, `itfEIPService`, `pfbSetAttribute`) that M2xx
> declares and PD keeps behind `{IF defined (variable:EIPS_Scanner)}`; `DATE_AND_TIME` vs `DT` (**the same
> type** — `DT` is the alias); and `xReadStopFaultOk` sitting in a different place.

| # | Object(s) | Lines (raw / real) | Nature | Who is ahead |
|---|---|---:|---|---|
| A | `Internal/Base/FB_BASE` | 431 / **91** | Mostly comments + dead commented-out code that M2xx removed. Real delta: 4 EtherNetIP declarations, a `DATE_AND_TIME`/`DT` alias, one moved variable | mixed |
| B | `FB_BASE/ReadParameter`, `FB_BASE/WriteParameter` | 2 + 2 | Only the `{IF defined (variable:EIPS_Scanner)}` / `{END_IF}` lines themselves | — |
| C | `FB_AXIS/Update`, `FB_AXIS/Private/VirtualAxis`, `FB_AXIS/Private/HandleUpdate` | 31 + 4 + 3 | PD's drive-parameter backup/restore feature (`i_pstPARAM^.q_xParametersError`, `xDriveParametersBusy`) | PD |
| D | `Internal/Base/FB_AXIS` (declaration) | 6 | PD has extra `{attribute 'conditionalshow'}` and the vars `iUpdate`, `rPosDiff`, `udiCounterUpdateViaFB` | PD |
| E | `Function BLocks/Axes/FB_AXIS_LXM` | 38 | Annotation style only — same variables. M2xx uses per-variable `{attribute 'conditionalshow' := ''}` + `///` doc comments; PD uses one `conditionalshow_all_locals` | **M2xx** |
| F | `FB_AXIS/AllCodeForDebug` | 1 | M2xx tolerates the misspelling `'BRAKEENABLE'`; **PD does not have this line** | **M2xx** |

### Structural differences

| # | Item | PD | M2xx |
|---|---|---|---|
| G | The three GVLs (`GCL_Aut_Motion`, `GPL_Aut_Motion`, `GVL_Aut_Motion`) | at the **project root** | inside **`AUT_Motion/Data Types`** |
| H | DriveParameters | new `Tools/AUT_DriveParameters/FB_DriveParameters` (16 objects, carries the error system) **and** keeps `Internal/Extra/FB_DriveParameters_old` | only `Internal/Extra/FB_DriveParameters` — the old implementation, under the old name |

H is what most of the 20/8 one-sided objects are: PD modernised DriveParameters and moved it to `Tools/`,
M2xx never followed.

## Decisions needed

1. **G — GVL location.** A shared folder that depends on root-level objects is not self-contained;
   M2xx's `AUT_Motion/Data Types` placement is the one that makes the folder portable.
2. **H — DriveParameters.** Adopt PD's new implementation for both (M2xx gains the error system and loses
   the old FB), or keep M2xx on the old one? This is a functional decision, not a cleanup.
3. **A/B — `FB_BASE`.** Unify into one file using `{IF defined (…)}` pragmas — the mechanism PD already
   uses. This is the only genuinely hard part (431 lines).
4. **C — drive-parameter hooks.** Follows from H: if M2xx adopts PD's DriveParameters, take PD's code.
5. **D — `FB_AXIS` declaration.** Take PD (it is simply newer).
6. **E/F — `FB_AXIS_LXM`, `AllCodeForDebug`.** Take M2xx. **Note F is a fix PD is missing**, independent of
   this whole exercise.

## `EIPS_Scanner` — how the pragma actually works

`{IF defined (variable:EIPS_Scanner)}` tests whether a **variable of that name exists**. `EIPS_Scanner` is
declared **nowhere in the library** — not even in the PD one. It comes from the *consuming application*
(a project that has an EtherNetIP scanner). So the pragma is a **project-level** switch, not a PD-vs-M2xx
switch: on a controller without the scanner the block simply compiles out.

That is what makes the unification safe: one shared `FB_BASE` can carry the EIP code for both lines, and
it disappears by itself where the marker is absent. It also means the mechanism needs no invention — the
codebase already uses it.

## Implementation plan

1. Start from the **merged PD `AUT_Motion`** (6.0.2.0) — it already has the error system and the `Errors`
   folder inside the shared folder.
2. Fold back the two places M2xx is ahead: **E** (`FB_AXIS_LXM` annotation style) and **F**
   (`AllCodeForDebug` `'BRAKEENABLE'`). F is a genuine fix PD is missing.
3. Unify `FB_BASE` (+ Read/WriteParameter): keep PD's pragma-guarded structure, add M2xx's 4 EIP
   declarations inside the guard, settle `DATE_AND_TIME`/`DT`.
4. Move the three GVLs into `AUT_Motion/Data Types` (decision 2) — in **both** libraries.
5. Give M2xx the new `Tools/AUT_DriveParameters` (decision 1) and drop its old
   `Internal/Extra/FB_DriveParameters`.
6. Build both, save, install, snapshot, report.
7. **Verify the folders are byte-identical afterwards** — that is the whole point, and it is checkable:
   snapshot both libraries and diff their `AUT_Motion` folders; the result must be empty.

## Method note

The comparison was done at **equal versions** on purpose. Comparing PD 6.0.0.4 against M2xx 6.0.0.3 shows
the same 9 differing objects, which proves they are not version drift between releases but a real
divergence between the two lines.
