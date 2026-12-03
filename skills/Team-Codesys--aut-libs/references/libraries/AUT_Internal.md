# AUT_Internal

| | |
|---|---|
| **Namespace / short** | `AUT_Internal` |
| **Error source** | `SOURCES._INTERNAL` = 51 |
| **Merged version** | 2.0.2.0 |
| **Migration type** | Temp-variant merge |

## Purpose

Internal shared objects used by the other AUT libraries (helpers, shared types not exposed to end users).

## Error approach

Carries the new error system (source id 51 — note the GVL entry is `_INTERNAL`).

## Platform: not for M2xx from 2.0.0.7 on

From **2.0.0.7** (also 2.0.2.0) the library contains `Internal;FB_SoftwareLicense_Pacdrive`, which uses
PacDrive system functions (`SystemConfiguration.G_ifController`, `FC_DisplayModeSet`, `FC_CycleCheckTimeSet`,
`FC_GetPacDriveBootState`, …). On an M241 those placeholders resolve to `FeatureNotSupported` → ~73 errors
on a **Clean + Rebuild** (an incremental build can still say "up to date" and hide them). Checked in the
installed `.library` files: 0.0.0.1015 … 2.0.0.6 do not contain the FB.

Who pulls which version: `AUT_Diagnostics` 1.0.0.1004 … 1.0.0.1013 → `AUT_Internal 1.0.0.2` (fine on M2xx);
`AUT_Diagnostics 1.0.3.0` → `AUT_Internal 2.0.2.0` (PacDrive only). So an M2xx project must stay on
`AUT_Diagnostics ≤ 1.0.0.1013` / `AUT_Toolbox ≤ 1.0.0.2005` until the licence FB is split off or guarded.
**Converting the device** in ME (e.g. to another M241 variant) silently upgrades both to the newest
installed versions and triggers this.

**Even with those old versions it can still break**, because all AUT libs are forward-compatible: the
reference `AUT_Internal, 1.0.0.2` inside `AUT_Diagnostics` resolves to the **newest installed**
`AUT_Internal` (the error text shows it as `aut_internal * (automotion nv)`). On a PC with 2.0.0.7/2.0.2.0
installed, an M2xx project then fails on a Clean + Rebuild, while it built fine on a PC without them.
**Fix (verified on an M2xx project: 74 → 0 errors):** add **`AUT_Internal, 1.0.0.2 (Automotion NV)`
as a top-level reference** in the M2xx project's Library Manager — the dependency then uses that version.
(RunScript: `lm.add_library('AUT_Internal, 1.0.0.2 (Automotion NV)')`.)

## Merge notes

Merged from the temp branch (+1 SP).

> Internal-structure detail to be expanded when the library is next opened.
