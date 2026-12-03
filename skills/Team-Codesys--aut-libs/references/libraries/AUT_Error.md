# AUT_Error

| | |
|---|---|
| **Namespace** | `AUT_ERROR` |
| **Merged version** | 1.0.1.9 (kept — no official counterpart) |
| **Role** | Core of the standardized error system + the source-ID registry |
| **Depends on** | — (TPL for `ET_ExceptionSource` alignment) |

## Purpose

`AUT_Error` defines the shared building blocks every other AUT library uses to report its own errors in a uniform
way, plus the central registry of **error sources** (which library/module an error came from). It is the one library
that new source IDs are added to whenever another library adopts the error system.

## Key objects

| Object | Kind | Purpose |
|---|---|---|
| `FB_Error` | FUNCTION_BLOCK | Base error FB. Per-lib `FB_Error_<SUFFIX>` EXTENDS this and IMPLEMENTS `IF_ErrorText`. Provides `SetError` / `ForwardError` / `LinkFeedback` / `ClearError`. |
| `IF_ErrorText` | INTERFACE | Callback so the base can fetch the display text (`GetErrorText`) from the derived FB. |
| `ST_ErrorInfo` | DUT | The standardized error record propagated between libraries (a library exposes it as `q_stErrorInfo`). |
| `ST_ErrorSource` | DUT | `( uiSourceID : UINT; sSourceName : STRING(29) )` — one element per source in `SOURCES`. |
| `ERRORSTRING` | DUT (alias) | String type returned by `GetErrorText`. |
| `SOURCES` | GVL (`qualified_only`) | The source-ID registry — see below. |

## The `SOURCES` GVL

`{attribute 'qualified_only'}` global list of `ST_ErrorSource` constants, referenced as `SOURCES.<name>`. Ranges:
`1–20` TPL/`SE_*`, `21–49` reserved gap, `50–99` Automotion libraries, `100–149` Schneider libs, `150–199` hardware,
`200–250` other. The full assignment table is in [../error-system.md](../error-system.md#source-id-registry-aut_errorsources-gvl).

Automotion IDs assigned so far: 50 DIAGNOSTICS … 60 TRANSLATIONS, then **61 PNP, 62 SIMPLEROBOT, 63 TPL_M2XX,
64 TRAJ, 65 MCR** (added this round). A library only needs a source ID if it raises errors through `fbError`
(the method-return variant, e.g. `AUT_MPF`, does not).

## Changes this round

- Added `SOURCES` entries **61 PNP, 62 SIMPLEROBOT, 63 TPL_M2XX, 64 TRAJ, 65 MCR** (aligned to the existing column
  layout). Version kept at 1.0.1.9.

## Open items

- **Version bump + cross-ref reconciliation is deferred to the coordinated final pass.** All migrated libs currently
  reference `AUT_Error 1.0.1.9`; bumping it cascades to every dependent library, so it is done once, together, after
  the New libs are installed. Until then the `SOURCES.<X>` references in the migrated libs are provisional.

## To edit `SOURCES` (mechanics)

Open `AUT_Error`, find the `SOURCES` GVL, edit its `textual_declaration` via `RunScript` (insert a new
`ST_ErrorSource` line after the last Automotion entry, keeping the tab alignment), save. See
[[Team-Codesys--mcp]] → references/codesys-mcp-workflow.md.
