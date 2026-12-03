# AUT_CustomPage

| | |
|---|---|
| **Namespace / short** | `AUT_CUSTOMPAGE` |
| **Error source** | — (no error raising; not in the `SOURCES` registry) |
| **Merged version** | 0.3.7.0 |
| **Migration type** | Uniform only (no error migration) |

## Purpose

HMI **custom-page framework**: build configurable HMI pages (menus, lines, tabs, extended commands, popups) driven by
setup/HMI structs. `FB_CustomPage` + sub-FBs (`FB_CustomPage_Index/Line/Tabs/ExtCmd/Menu`), the `ST_SetupCustomPage*`
and `ST_HMI_CustomPage*` DUT trees, and helper FCs (`FC_CopyString`, `FC_ClearExtCmdStruct`).

## Error approach

**None migrated** — the library's texts are HMI display strings, not raised errors. It already had a full,
well-formed `ReleaseNotes` POU (dual `//|` + body history) and `Library Information`.

## Changes this round

- Brought to ME2.2.2 (compiler + profile set to 2.2 this round; the source was `_ME20`).
- Appended the `V0.3.7.0` release-notes entry (both the `//|` declaration summary and the `(* *)` body).
- +1 SP (0.3.6.6 → 0.3.7.0). No temp version (uniform-only).
