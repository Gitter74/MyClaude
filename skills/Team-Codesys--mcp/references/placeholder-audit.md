# Library-reference placeholder audit (2026-07-14)

> **Since MCP 1.1.2–1.1.3 (2026-09-29) there are tools for this:** `GetLibraries` shows placeholders per manager,
> `GetInstalledLibraryInfo` gives a lib's declared `Placeholder`, and `ConvertReferenceToPlaceholder` /
> `AddPlaceholder` / `SetPlaceholderResolution` do the conversion. The RunScript methods below are the July audit
> as it was done, and remain the fallback.

## Background

From ME2.2.2, library references to **non-forward-compatible** libraries should be added as **placeholders**
(so the version can be re-pinned later in a project), instead of a fixed version. **Forward-compatible** libraries
**cannot** be placeholders — they stay as a fixed reference (and resolve forward automatically).

- A library declares whether it is forward-compatible in its **Project Information** (`ForwardCompatibleLibrary`).
- In the Library Manager a reference shows as a **placeholder** when there is an `=` in the line; in the exported
  XML a `<Library>` element is a placeholder when it has a **`DefaultResolution`** attribute (and its `Name` is the
  placeholder token, e.g. `#SysMem`). A **fixed** reference has `Name="Lib, x.y.z.w (Company)"` and no `DefaultResolution`.

## How to read placeholder status (detection — works via MCP)

`RunScript`: get the `Library Manager` object, `proj.export_xml([lm], path)`, read the file. Each `<Library …>` with
`DefaultResolution=` is a placeholder; without it, a fixed version. The same export's ProjectInformation carries the
lib's own `ForwardCompatibleLibrary` flag. (Reliable signal that a referenced lib is non-forward-compatible: it appears
as a `#…` placeholder in at least one other lib.)

## Conversion IS possible via the MCP (RunScript) — CORRECTED 2026-07-14

The `AddLibrary` **tool** always adds a fixed version (can't make placeholders). BUT the library-manager scripting
object exposes `add_placeholder` directly. Verified working method (RunScript):

```python
lm = <the 'Library Manager' object from proj.get_children()>
lm.add_placeholder(placeholder_name, 'Lib, x.y.z.w (Company)')   # creates the #placeholder
lm.remove_library('Lib, x.y.z.w (Company)')                       # removes the old fixed ref (FULL name!)
```

`lm.add_placeholder/add_library/remove_library/get_libraries` are callable directly on the object;
`get_references` is not (use export_xml to read status). Parameters on the ref (e.g. Toolbox's GC_UIMAXAVGESMPL)
survive the conversion. Compile after — the placeholder resolves. (`RemoveLibrary`+`AddLibrary` **tools** do NOT work —
AddLibrary re-adds fixed.)

## ⭐ Definitive forward-compatible / placeholder determination (RunScript, 2026-07-14)

The `ForwardCompatibleLibrary` flag is NOT in the compiled-library metadata, and the empirical "add placeholder +
compile" test is NOT a discriminator (both types resolve). **The reliable source is the installed library's
`Placeholder` ProjectInfo value** — if a lib defines a placeholder it is meant to be referenced by it (non-forward-
compatible); if the value is null it is forward-compatible → keep fixed. Bonus: the value IS the exact placeholder name.

```python
allml = list(librarymanager.get_all_libraries(True))   # global 'librarymanager' repository
# for a lib with matching .title:
mlib = managedlib.GetType().GetField('_library', NonPublic|Instance).GetValue(managedlib)  # IManagedLibrary
pi   = <invoke get_ProjectInfo on mlib via its interface>                                   # ProjectInfoObject
ph   = pi.GetValue('Placeholder')     # None => forward-compatible (keep fixed); else the placeholder name
```

**Determined placeholder names (drive conversions with these):** Standard→`Standard`, SysMem→`SysMem`,
SystemConfiguration→`SystemConfiguration`, SystemConfigurationItf→`SystemConfigurationItf`,
SystemInterface→`SystemInterface`, CAA File→`CAA File`, CAA Mathematics→`CAA Mathematics`, CAA Memory→`CAA Memory`,
SysFile→`SysFile`, SysTimeRtc→`SysTimeRtc`, Toolbox(SE)→`SE_Toolbox`, **CAA Real Time Clock Extern→`CAA RTCLK`**,
**PLCCommunication→`SE_PLCCommunication`**, **VisuSymbols→`VisuSymbols`**, **SystemUserFunctionsItf→`SystemUserFunctionsItf`**.
**Placeholder=None (keep fixed):** all `AUT_*`, ApplicationLogger, PD_*, GMC Independent *, Robotic(+Module/Parameters/
Toolbox), CommonToolbox, Multicarrier, Mathematics, GeoMath, TcpUdpCommunication, SercosCommunication, IoDrvEthernet
Interfaces.

## Findings

**All AUT deliverable libs are `ForwardCompatibleLibrary=true`** → every reference to an AUT sibling correctly stays a
**fixed** version (and old pinned versions like `AUT_Toolbox 1.0.0.2004` are fine — forward-compat resolves them). Do
NOT convert AUT refs.

**Already fully correct** (all system libs already placeholders): PD3Control, Motion_PD, ATV_PD, Motion_Shared,
Diagnostics, Toolbox, Translation, Internal, ModbusTCP_PD, Recipes, Error, Template_PD, SercosIIIComm.

**STATUS 2026-07-14: DONE.** All conversions below were applied via RunScript `lm.add_placeholder` (definitive
`Placeholder`-value source), plus every lib's AUT sibling refs bumped to the merged versions (forward-compat, cosmetic),
0 errors, saved + installed. The **CAA File** placeholder (namespace FILE, needed where AUT_Diagnostics 1.0.3.0's file
code is pulled) was set by the user in the UI for the two libs that needed it: **AUT_Motion_Shared** and
**AUT_ModbusTCP_PD** (→ 4.0.0.1). All other libs either already had it or don't pull the file code.

**Converted (fixed system/CAA/SE libs → placeholders):**

| Library | Fixed refs to convert to placeholder |
|---|---|
| **AUT_Template_M2xx** | Standard, SysMem, Toolbox (Schneider → `#SE_Toolbox`) |
| **AUT_Trajectories_PD** | Standard, SystemConfiguration, SystemConfigurationItf, SystemInterface |
| **AUT_SimpleRobot_PD** | CAA Mathematics, CAA Memory, Standard, SystemConfiguration, SystemConfigurationItf, SystemInterface |
| **AUT_MultiCarrier** | Toolbox (SE), CAA File, Standard, SystemConfiguration, SystemConfigurationItf, SystemInterface |
| **AUT_PnP_PD** | SystemConfiguration, Toolbox (SE) |
| **AUT_CustomPage** | Standard, SysMem, SystemInterface |

**Uncertain — verify forward-compatibility before converting** (these never appear as a placeholder in any lib, so they
may themselves be forward-compatible → leave as fixed): CAA Real Time Clock Extern & PLCCommunication (Template_M2xx),
SystemUserFunctionsItf (MultiCarrier), VisuSymbols & Mathematics (PnP_PD), TcpUdpCommunication (ModbusTCP_PD),
SercosCommunication (SercosIIIComm / Template_M2xx stack).

## Separate observation (NOT placeholder-related): stale AUT version refs

Many non-PD libs still reference OLD AUT versions (e.g. `AUT_Toolbox 1.0.0.2004`/`1.0.1.7`, `AUT_Diagnostics 1.0.2.8`,
`AUT_Translation 1.1.1.7`, `AUT_Internal 2.0.1.8`, `AUT_Motion_shared 6.0.1.4`). Because AUT libs are
forward-compatible these still resolve/build fine, so this is not a defect — but if uniformity is wanted, they could be
re-pinned to the merged versions (the cross-ref reconciliation earlier only covered the PD-motion stack).

## Placeholder EFFECTIVE resolution / redirection (RunScript, 2026-07-14)

Beyond the placeholder *definition* there is the *effective version selection* per placeholder. Access it via
**`lm.references`** (the IScriptLibraryReferences collection — surfaced directly on the Library Manager object, unlike
`get_references`). Each item is an `IScriptLibraryReference`; placeholder items also implement `IScriptPlaceholderReference`
whose methods must be invoked via the interface type (explicit impl): `get_placeholder_name`, `get_default_resolution`,
`get_effective_resolution`, `get_is_redirected`, `get_redirection`, **`set_redirection(str)`**, `set_default_resolution(str)`.
A working (resolved) placeholder has `is_redirected=True` with an explicit installed version (e.g. Standard → default
`Standard, * (System)`, redirected `Standard, 3.5.18.0`).

## ⚠️ The FILE namespace = the **"CAA File"** placeholder (not a "FILE" placeholder)

The `FILE.*` API (FILE.Open/Read/Write/Close, .hFile/.xDone/.eError) used by AUT_Diagnostics' file code (DiagToFile,
introduced in **AUT_Diagnostics 1.0.3.0**) is namespace **`FILE`**, provided by a placeholder whose **name is `CAA File`**
(the CAA File library declares default namespace FILE). In a working lib (PD3Control): namespace `FILE`, placeholder
name `CAA File`, default `CAA File, * (CAA Technical Workgroup)`, effective/redirected `CAA File, 4.0.0.1`. Do NOT create
a placeholder literally named `FILE` — that mis-resolves and leaves `FILE.*` bound to `aut_internal` (137 errors:
"aut_internal … contains no definition for xDone/hFile/eError").

**Scripting RECIPE — CAN be done after all (2026-07-14).** `lm.add_placeholder('CAA File', 'CAA File, 4.0.0.1 …')`
fails because it validates the placeholder's declared default **4.0.0.0** (not installed). **Work-around: add with a
DIFFERENT *installed* version, then redirect to the target:**

```python
lm.add_placeholder('CAA File', 'CAA File, 3.5.19.0 (CAA Technical Workgroup)')   # 3.5.19.0 IS installed → succeeds
# then find it in lm.references and redirect to the desired version:
for r in list(lm.references):
    if <r is placeholder> and <IScriptPlaceholderReference.get_placeholder_name(r) == 'CAA File'>:
        <IScriptPlaceholderReference.set_redirection(r, 'CAA File, 4.0.0.1 (CAA Technical Workgroup)')>
```

This produces a top-level `#CAA File` placeholder (namespace FILE) redirected/effective at 4.0.0.1 — the exact working
config PD3Control has. Validated: creates the placeholder, `set_redirection` takes effect (eff=4.0.0.1, redirected=True),
0 errors. (The pure unresolved→resolved case wasn't re-tested for lack of an unresolved test lib, but PD3Control's
equivalent top-level-CAA-File-→-4.0.0.1 config proves the output resolves FILE.) **So future CAA File placeholder
needs are scriptable — no UI required.**

**Storage note:** the per-project placeholder resolutions live in the Library Manager object's native serialization
under `<Dictionary Name="PlaceholderRedirectionTable">` (Key = placeholder name, Value = `Lib, ver (Company)`),
confirming they're per-project (not repository). `import_native` of an edited table does NOT write it back (ignored/
merged) — use the `add_placeholder`+`set_redirection` recipe above instead.

**BUT it's cosmetic:** AUT_Diagnostics is forward-compatible (`Placeholder=None`), so a leaf lib's fixed ref to
`AUT_Diagnostics 1.0.2.8` already resolves FORWARD to the installed 1.0.3.0 at build time (that's why the FILE code /
137 errors appear even at 1.0.2.8). `AUT_Motion_Shared` (and the other leaf libs) therefore cannot build 0 errors
STANDALONE (the CAA File placeholder is set by the consuming application, e.g. ATV_PD builds clean). Bumping the
Diagnostics ref number in the leaf libs adds nothing functional. **Recommendation: leave AUT_Diagnostics at 1.0.2.8 in
Motion_Shared/Toolbox/Translation/ModbusTCP/Recipes** (forward-compat makes it 1.0.3.0), unless the user sets the
CAA File placeholder in the UI for them.

> Last updated: 2026-07-14.
