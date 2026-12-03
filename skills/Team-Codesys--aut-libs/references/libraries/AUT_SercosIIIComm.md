# AUT_SercosIIIComm

| | |
|---|---|
| **Namespace / short** | `AUT_SIIIComm` |
| **Error source** | `SOURCES.SIII` = 57 (present in the registry; not raised by this lib yet) |
| **Merged version** | 0.1.3.0 |
| **Migration type** | Uniform only (no error migration) |

## Purpose

Sercos III asynchronous service-data communication: `FB_SercosReadServiceDataAsync` /
`FB_SercosWriteServiceDataAsync` (read/write Sercos parameters by IDN), plus the supporting DUTs
(`ET_Sercos3CmdType`, `ET_Sercos3IDNType`, `ST_SercosCommFeedback`, …) under the `AUT_SercosComm` namespace folder.

## Error approach

**None migrated** — the FBs report via `q_sStatus`; there is no own error-raising to migrate. `SOURCES.SIII` (57)
already exists in the registry for future use.

## Changes this round

- Brought to ME2.2.2 + uniform (opened from `_ME2.2`, already compiler 2.2 / profile OK).
- Migrated the release-notes history from the attached `ReleaseNotes.txt` into the ReleaseNotes POU + removed the file.
- +1 SP (0.1.2.1 → 0.1.3.0).

## Open item

⚠️ **Missing `Library Information`** — flagged to the user to add via the ME UI (see
[../conventions-background.md](../conventions-background.md#library-information)).
