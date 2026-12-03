# ProjectReplicator — operator guide (for an LLM)

Copies a CODESYS / EcoStruxure Machine Expert project (code, visualisations, libraries,
hardware I/O mappings, and special objects) from one running **Machine Expert MCP** instance
(the native plugin or the desktop app `MachineExpertMCPServer` — same REST API) to another,
purely over the REST API. Bulk data goes machine-to-machine over
HTTP and never passes through the LLM. Version-agnostic (source and target may be
different ME versions).

```
dotnet ProjectReplicator.dll --source <port> --target <port> [flags]
```

De tool staat in `Tools/ProjectReplicator/`. Dat pad is **relatief** tegenover de
`Tools/`-basismap: haal het absolute basispad uit je eigen (persoonlijke/globale)
config, zoek er niet schijf-breed naar.

This guide is written for an LLM driving the tool. It captures the non-obvious things
that make a rebuild succeed or fail — learned the hard way. Read it fully before you
strip or replicate anything.

---

## 1. What it does (flags)

```
--source <port>     REQUIRED. Source MCP instance (e.g. 52301), read-only reference.
--target <port>     REQUIRED. Target MCP instance (e.g. 52302), gets written.
--hardware          Replicate the device tree (adds missing devices). Pulls in --iomap.
--code              Replicate POU/GVL/DUT/Interface (+ actions/methods/properties).
                    Pulls in --special (native import of objects the code API can't enumerate).
--visu              Replicate visualisations.
--libraries         Align library references (add missing / version-align).
--iomap             I/O channel variable mappings (rides --hardware).
--special           Native export/import of special objects (rides --code).
--pool              Force ALL code objects into the POU pool (override per-object placement).
--no-mirror         Do NOT delete target objects that are absent from the source.
--chunk N           Pool objects per PUT batch (default 40).
--dry-run           Report what would happen, change nothing.
--host <name>       Default localhost.
--verbose           Log every request (large; pipe to a file).
```

**With NO category flag, everything is replicated** (hardware + code + visu + libraries +
iomap + special) and **MIRROR is ON**: target objects not present in the source are
DELETED so the target becomes a true copy.

Typical faithful full copy of a project that opens fine on both sides:

```
dotnet ProjectReplicator.dll --source 52301 --target 52302 --verbose > run.log 2>&1
```

---

## 2. Prerequisites — get two MCP instances running FIRST

The tool talks to two live MCP REST endpoints (ports **52301–52320**).
Discover them with the MCP `ListInstances` tool or `curl http://localhost:5230N/api/ping`.
**One server per Machine Expert:** with the native plugin installed, an ME that was also started
with the desktop app's `--runscript` has two ports for the same project — never use both of them
as source and target (that would copy a project onto itself).

If none are running, start Machine Expert the way [[Team-MachineExpert--automation]] describes
(`scripts/Start-MachineExpertMCP.ps1 -Version V2.3`, twice for two instances; each auto-picks the
next free port):

- **Native plugin installed** (the default, `Plugins\Machine Expert MCP\Install.bat`): a plain
  `LogicBuilder.exe --SignatureVerificationWarningLevel=Silent` brings the MCP up by itself.
- **Desktop app only:** launch with the loader runscript —
  `LogicBuilder.exe --runscript="C:\Program Files\...\V2.3\LogicBuilder\Script Commands\Machine Expert MCP.py" --SignatureVerificationWarningLevel=Silent`.
  Success = title bar `Machine Expert MCP Server vX - :52301`.

`--SignatureVerificationWarningLevel=Silent` keeps the modal *"Integrity Verification —
Untrusted Digital Signatures"* dialog away (the MCP DLL is unsigned); without it that dialog
blocks the startup and no port ever listens.

`OpenProject` answers the "Update project" popup itself (Cancel).

---

## 3. The rebuild workflow (source → stripped target)

Goal: prove/produce an identically regenerated project. Two instances:
**source = pristine reference (leave untouched)**, **target = the copy you strip and refill**.

1. **Make the target on disk** as a plain file copy of the source `.project` (avoids a
   two-instance file lock), open source in one instance and the copy in the other.
2. **Strip the target** — delete what the replicator can rebuild, KEEP what it can't
   (see §4 and §5).
3. **SAVE + REOPEN the target** — MANDATORY, see §4. This is the single most important step.
4. **Run the replicator.** Skip `--hardware` if the hardware can't/shouldn't be wiped
   (see §5): `--code --visu --libraries` regenerates code + special + visu + libraries.
5. **Diff and gap-fill** the objects the replicator doesn't discover (see §6).
6. **Verify** by object-tree diff and compile-error-SET diff (see §7).

Safety net: keep the source file pristine. If a run goes wrong, re-copy the source file over
the target and reopen — you lose nothing.

---

## 4. CRITICAL gotcha — a scripting strip needs SAVE + REOPEN before replicating

> **Desktop app only.** The native plugin rebuilds its object model from ME on every request
> and has no such cache — against the plugin a scripting strip needs no reopen. Saving the
> stripped target before the run stays wise (it is your restore point). Find out which server
> a port is with `curl http://localhost:<port>/api/ping`: the plugin answers
> `"server": "MachineExpertMCP.plugin"`.

The desktop app's `PUT /api/code` create path checks cached `_logicBuilder.POUs/GVLs/DUTs` collections
that are populated at **project load**. Deleting objects with a RunScript `obj.remove()`
(and even `proj.save()`) updates the live tree and `GET /api/code`, but does **NOT** refresh
those cached collections.

Symptom if you skip the reopen: the replicator logs `devices … created=0 failed=0` for every
device object (they are silently counted as "skipped"), and `PUT /api/code` returns
`500 "POU already exists: <name> at <path>"` for objects that no longer exist. The Application
ends up empty; special import then fails with `NOPARENT`.

**Fix:** after stripping via scripting, `SaveProject` then **CloseProject + OpenProject** the
target so the MCP reloads the caches from the stripped file. Verify with one throwaway
`curl -X PUT /api/code` of a stripped object → expect `"OK"`, not "already exists". Then the
device pass creates everything (`devices … created=99` per 100).

(If you strip via the MCP's own `DELETE /api/code` instead of scripting, the cache stays
consistent and no reopen is needed — but folder-level deletes are easier via scripting, hence
the reopen rule.)

Also: **do not send other MCP calls while a replicator run is active** — the pool batch runs on
the ME UI thread and interleaving can wedge it. RunScript returns `_mcp_out` in `Output` and
`_mcp_data` in `Data` (see [[Team-Codesys--mcp]] → RunScript); a big result (an object-tree dump)
still goes to a file that you Read.

---

## 5. Hardware often CANNOT be wiped (embedded slots)

Onboard channels of a controller are **embedded and non-removable**. Example (LMC_PacDrive):
`Sercos_Master` (with all drives, TM5 I/O couplers, MC tracks/segments), `DQG_DigitalOut`,
`DIG_DigitalIn`, `TPG_TPIn`, `AI/AQ_*` all reject `remove()` →
`"Cannot remove 'X' from '<controller>'"`. Only *added* devices are removable (e.g.
EtherNet/IP scanners, carrier pools, logical encoders).

Consequences:
- You cannot fully "delete all hardware and regenerate" for such a controller.
- The replicator's `--hardware` add/mirror also can't touch embedded slots.
- Since a fresh target copy already has identical hardware, **keep hardware and run the
  replicator WITHOUT `--hardware`** (`--code --visu --libraries`). Hardware stays identical;
  I/O mappings on the kept channels still resolve to the regenerated variable names.
- Only use `--hardware`/`--iomap` when the target genuinely lacks devices the source has and
  those devices are addable under an existing parent.

Never delete the root controller, `Plc Logic`, or the `Application` shell — the replicator
places device code *into* an existing Application; it does not recreate the controller.

---

## 6. The replicator does NOT discover every special object — diff and native-import the rest

The special-object discovery (`DiscoverNativeImportObjectsAsync`) is a curated set, not
universal. It takes whole, by path: `PersistentVars`, `RecipeManager`, `Task Configuration`,
`Library Manager`, `z_ImplicitChecks`, interfaces owning methods, POUs owning sub-folders or
PROPERTY children, and empty organisational folders.

It will MISS, among others:
- an implicit-check folder named anything other than **`z_ImplicitChecks`** (e.g.
  `z_CheckBounds`) → its special `Check*` POUs are not recreated;
- **`MulticarrierConfiguration`** special objects (type GUID `8cbeba32…`);
- **trace** objects (type GUID `f7aa3620…`) nested inside code folders (e.g. `TraceTestRobot`);
- and in general any device-level special object type the `/api/code` pass can't enumerate
  (Symbol Configuration, Application Logger, Visualization Manager, `__VisualizationStyle`,
  `GlobalTextList`, `SafetyProjectContainer`, `TemplateGeneratorData`/`TemplateBase`,
  `JobParentObject`). KEEP those in the target during the strip rather than relying on the
  replicator to rebuild them.

After the run, find the gaps with a full object-tree diff (walk `get_children` on both,
compare sorted `;`-joined paths), then for each missing path: on the source
`export_native([obj]+all descendants, file)`; on the target navigate to the parent by path and
`parent.import_native(file)`, then save. A clean rebuild reaches **0 missing, 0 extra**.

---

## 7. How to VERIFY equivalence (especially when the source itself won't compile clean)

1. **Object-tree diff** — enumerate every node (name + path) on source and target, sort, diff.
   Target must equal source: 0 missing, 0 extra.
2. **Libraries** — `GetLibraries` on both must match (count, versions, order).
3. **Compile-error SET diff, not counts.** A large project may not compile cleanly in the
   current ME install (e.g. a custom library like `AUT_MultipickerFramework` whose types don't
   resolve → cascades of `Unknown type: …` and `… is no structured variable`). In that case
   the source ALSO fails. Compile both, extract the distinct `[Error] …` lines, sort-unique,
   and diff the two SETS. **Identical error sets (0 different either way) proves the rebuild is
   faithful** even though neither compiles clean. Comparing raw counts is unreliable because the
   compiler bails at "More than 500 errors".
4. Compiling reaches a codegen popup *"The following persistent variables changed their type …
   continue?"* — dismiss with **Yes** (offline compile, harmless). An unanswered dialog makes the
   call fail after ~20 s with its title, buttons and hwnd (answer it with `GetPopup` + `FormInfoMCP`,
   or pre-answer it with `SetPromptAnswers`). For a very slow compile use `StartBuildJob(kind='compile')`
   + `GetBuildJob(jobId, waitSeconds=600)` so the result does not get lost to the request timeout.

If both source and target show the identical error set, the remaining errors are an
environment/library-resolution problem (install/resolve the offending library package for that
ME version), NOT a defect of the regeneration.

---

## 8. Quick reference — reading the run summary

```
objects : created=335 skipped=240 failed=48   ← device shells + pool objects
subcomp : created=517 failed=13               ← actions/methods/properties
visu    : created/updated=42
libs    : added=0 version-aligned=0 skipped(match)=45 missing=0
special : copied=93 failed=0
iomap   : devices=0 elements=0 failed=0 node-renames=0
```

- `objects created=0` with everything skipped ⇒ (desktop app) you forgot the SAVE+REOPEN after a
  scripting strip (§4).
- `special … NOPARENT` / `subcomp failed=<big>` ⇒ the device shells weren't created, so their
  parents don't exist ⇒ same §4 cause.
- Pool `skipped`/`failed` for objects that legitimately live in a kept pool (e.g. `TemplateBase`)
  is expected and harmless ("already exists").
- `missing` libraries ⇒ install them in the target's repository first.
- Always confirm success with §7, not with the summary counters alone.

---

Overzicht van alle tools: [[Team-Codesys--tools]].
