# The Standardized AUT Error System

The new error system (introduced in the `Temp libs new error system` branch, built around the `AUT_Error` library)
gives every Automotion library a uniform way to report **its own** errors, so a central diagnostics / HMI layer can
consume them consistently — each error carries a **source ID**, an **error number** (enum), a **display text**, a
**detail string**, and the **POU + position** where it was raised.

## Components (per library)

For a library with suffix `<SUFFIX>` (e.g. `PNP`, `SIMPLEROBOT`, `MCR`), the migration adds an **`Errors`** folder
under the library's namespace folder containing:

| Object | Kind | Purpose |
|---|---|---|
| `ET_Error_<SUFFIX>` | DUT (enum, `)DWORD;`) | One value per distinct error, auto-numbered **from 1** (name = the error text with spaces → underscore, made a valid identifier). |
| `FC_GetErrorText_<SUFFIX>` | FUNCTION : STRING | `CASE i_dwErrorNumber OF … END_CASE` mapping each enum value → its original display text. |
| `FB_Error_<SUFFIX>` | FUNCTION_BLOCK | `{attribute 'hide'}` + `FUNCTION_BLOCK INTERNAL FB_Error_<SUFFIX> EXTENDS AUT_ERROR.FB_Error IMPLEMENTS IF_ErrorText`. Two methods: `GetErrorText` (returns `FC_GetErrorText_<SUFFIX>(i_dwErrorNumber)`) and `FB_Init` (does `SUPER^.i_ifErrorText := THIS^;`). |

Plus:

- The library gets an **`AUT_Error` dependency** (`AddLibrary('AUT_Error', <version>)`).
- A **source entry** is added to the `SOURCES` GVL inside `AUT_Error` (see registry below).
- The consuming FB gets an `fbError : FB_Error_<SUFFIX>` instance, a `q_stErrorInfo : AUT_Error.ST_ErrorInfo`
  output, and (usually) two dummy locals used only to satisfy `LinkFeedback` when the real `q_xError`/`q_sError`
  outputs must be preserved.

### Shared `AUT_Error` types

- `ST_ErrorInfo` — the standardized error record propagated between libraries (`q_stErrorInfo`).
- `ST_ErrorSource` — `( uiSourceID : UINT; sSourceName : STRING(29) )`; the elements of the `SOURCES` GVL.
- `ERRORSTRING` — the string type returned by `GetErrorText`.
- `IF_ErrorText` — interface that `FB_Error_<SUFFIX>` implements so the base can call back for text.

## The `fbError` API

> **⚠️ `q_xErrorSet` never becomes TRUE in `AUT_Error` 1.0.1.9 and 1.0.1.10** (source read 2026-10-02:
> `xSetErrorRaised` is never set). A branch on `fbError.q_xErrorSet` never runs, and `NOT fbError.q_xErrorSet`
> is always TRUE, so it gates nothing. This affects the `q_xErrorSet` guard and the code example under "NEVER
> call `ClearError`/`SetError` cyclically" below. Until the library is fixed, gate on a bit of your own or on
> `fbError.q_xError`; `q_xErrorCleared` does work. Read
> [error-system-core.md](error-system-core.md), section "`q_xErrorSet` wordt nooit TRUE", before you rely on it.

```iecst
// Bind the error feedback to the FB's outputs. Run every cycle (or each method call) before Set/Clear.
fbError.LinkFeedback(i_rxError := q_xError, i_rsError := q_sError, i_rstErrorInfo := q_stErrorInfo);

// Raise an OWN error: enum + a detail string with extra context (numbers, names, …).
fbError.SetError(ET_Error_<SUFFIX>.<Value>, <detailString>, __POUNAME(), __POSITION(), SOURCES.<SUFFIX>);

// Forward an error that came from ANOTHER AUT library (which exposes its own ST_ErrorInfo).
fbError.ForwardError(0, <src>.q_stErrorInfo, __POUNAME(), __POSITION(), SOURCES.<SUFFIX>, <level>);

// Clear the error.
fbError.ClearError();
```

- **Input model:** the *enum* selects the error category; the *detail string* carries extra info about *why* it
  happened (e.g. an index, a limit value, an underlying diagnostic text). Keep enums specific enough to be useful —
  do not collapse everything into one generic value unless the architecture forces it (see Bridge variant).
- **`SetError` vs `ForwardError`:** raise a **new** error with `SetError`; **forward** an error that originated in a
  deeper AUT library (which provides an `ST_ErrorInfo`) with `ForwardError`. Errors coming from a *non-AUT* deeper
  library (e.g. a Schneider driver that only returns a numeric code + text) cannot be forwarded — surface them as a
  new `SetError` with the translated text as the detail.
- **`LinkFeedback` with dummies:** when a library already has string-based `q_xError`/`q_sError` outputs that must
  keep their existing (specific) text, link *dummy* locals for `i_rxError`/`i_rsError` and only the real
  `q_stErrorInfo` for `i_rstErrorInfo`. Then `SetError` populates `q_stErrorInfo` without overwriting the existing
  outputs. (Used by Trajectories' `FB_Execute.Update`.)
- **⚠️ `LinkFeedback` argument types (build-verified 2026-07-13).** The method signature is
  `LinkFeedback(i_rxError : REFERENCE TO BOOL; i_rsError : REFERENCE TO ERRORSTRING; i_rstErrorInfo : REFERENCE TO ST_ErrorInfo)`.
  Because `i_rsError` is a **`REFERENCE TO AUT_Error.ERRORSTRING`** (`STRING(GPL_ErrorHandling.Gp_uiErrorStringsMaxLength)`,
  a *long* string), the variable you pass for it must be **`AUT_Error.ERRORSTRING`** (or a string at least that long).
  A plain `STRING` (STRING(80)) fails to compile: *"String variable '…' too short for the VAR_IN_OUT parameter
  'i_rsError' of 'LinkFeedback'"*. So both the **dummy** (`sDummyErr`) and any **real `q_sError` output** you link
  must be typed `AUT_Error.ERRORSTRING`. (`DIAGSTRING` is usually long enough; a bare `STRING` is not.) This was fixed
  in Trajectories/MultiCarrier (dummies) and SimpleRobot/Template_M2xx (real `q_sError` outputs).
- **⚠️ `SetError` LATCHES until `ClearError` — every fbError-raising FB must clear at an appropriate point
  (reviewed 2026-07-14).** The `FB_Error` base latches the error (an already-active error is NOT overwritten by a
  later `SetError`), and `LinkFeedback` republishes that latched state to `q_xError`/`q_stErrorInfo` every cycle. So a
  plain `q_xError:=FALSE` in an idle step only masks the boolean for that scan — it does NOT clear the latch, and
  `q_stErrorInfo` keeps showing the last error forever. **Each FB that calls `fbError.SetError`/`ForwardError` must call
  `fbError.ClearError()` at its natural reset point.** That point differs per FB — pick the reachable one:
  - **Sequence FB whose error-step returns to idle** (e.g. `FB_DriveParameters(_TPL)`, step 9999 → step 0): clear in
    the **idle step**, guarded — `IF (q_xError) THEN fbError.ClearError(); END_IF`.
  - **Sequence FB whose error-step is TERMINAL** (e.g. `FB_TranslationManager`, step 9999 never returns to 0): clear in
    the **disable/reset path** (`IF i_xEnable=FALSE THEN … fbError.ClearError();`), the only reachable recovery.
  - **Cyclic (non-state-machine) FB** (e.g. `FB_AnalogSensor` config error, `FB_ModbusClient` comm error): clear in the
    **success / condition-valid branch** (values valid again, or `ReadVar.Done`/`WriteVar.Done`).
  - **Inheritance:** a derived FB that shares the base's `fbError` inherits the base's clear (e.g. `FB_AUT_AXIS_TPL_LXM32S`
    via `FB_AUT_AXIS_TPL.ResetError`) — no separate clear needed.
  A full sweep of all New libs (2026-07-14) found 5 FBs that raised without clearing; all fixed (see status doc).

- **⚠️ NEVER call `ClearError`/`SetError` cyclically — gate them on a state variable (user rule 2026-07-15).**
  An unconditional `fbError.ClearError();` in an idle step or in an `ELSE` branch runs *every scan* while
  nothing is wrong: pure load for nothing. **Make it depend on a variable so it runs once.**
  - **The bit linked through `LinkFeedback` is that variable.** Where the FB links `i_rxError:=q_xError`,
    `q_xError` shows the latched state, so `IF (q_xError) THEN fbError.ClearError();END_IF` self-terminates:
    after the clear, `LinkFeedback` republishes `q_xError:=FALSE` and the branch stops firing.
  - **Where no bool is linked** (`i_rxError:=0`, or only a dummy), use **`fbError.q_xErrorSet`**.
  - **The same applies to `SetError`.** It latches, so re-calling it every cycle while an error is active
    changes nothing and costs load. Mirror-image pattern for a bridge that follows an external error bit:
    ```iecst
    IF (<source error>) THEN
        IF (NOT fbError.q_xErrorSet) THEN fbError.SetError(...); END_IF   //once, on the rising edge
    ELSIF (fbError.q_xErrorSet) THEN
        fbError.ClearError();                                            //once, when the source is clear
    END_IF
    ```
  - **Already fine, do not "fix":** a `ClearError` inside a `ResetError*` method (called on command), behind an
    edge (`rTrig_Start.Q`, `trigDiagQuit.Q`), on a step *entry* that immediately moves on, or already behind an
    error-state check (`FB_DiagServer`). "Unguarded" is not the same as "cyclic" — read the context.

  Sweep 2026-07-15: of 36 `ClearError` call sites, **5 were genuinely cyclic** and were fixed —
  `FB_DiagToFile` (idle step), `FB_RecipeManager` (idle step), `FB_PnP/AutoCyclus_active` (wait step), and the two
  consolidated `Update` points written during this merge, `FB_AUT_ROBOT/Output_active` and `FB_Execute/Update`, which cleared on *every*
  cycle in the normal no-error state. A sixth, `FB_SimpleRobot`, was cyclic for a different reason: its condition
  read `IF (i_xResetErrors:=TRUE)` — an assignment, always true (see status doc).

## SOURCE-ID registry (`AUT_Error.SOURCES` GVL)

The `SOURCES` GVL is `{attribute 'qualified_only'}`; every element is a `ST_ErrorSource`. Ranges:

- **1–20** — reserved, mirror `TPL.ET_ExceptionSource` (`SE_*` Schneider module sources).
- **21–49** — gap for future `TPL.ET_ExceptionSource` expansion.
- **50–99** — **Automotion libraries** (the ones this project maintains).
- **100–149** — Schneider libraries (`APL`, `GD`, `RM`, `ROB`, `TPL`, `ATV_LIB`, `SE_GMC`, `SE_GCM`).
- **150–199** — hardware (`LXM32`, `SD3`, `ILX1/2`, `ATV`).
- **200–250** — other (`_PROGRAM`, `COMMON`).

Automotion range (50–99), current assignments:

| ID | GVL name (`SOURCES.<name>`) | sSourceName | Library |
|---|---|---|---|
| 50 | DIAGNOSTICS | AUT_DIAG | AUT_Diagnostics |
| 51 | _INTERNAL | AUT_Internal | AUT_Internal |
| 52 | MBTCP | AUT_MBTCP | AUT_ModbusTCP_PD |
| 53 | MOTIONSHARED | AUT_MOTION_SHARED | AUT_Motion_Shared |
| 54 | MOTION | AUT_Motion | AUT_Motion_PD |
| 55 | PD3CTRL | AUT_PD3CTRL | AUT_PD3Control |
| 56 | RECIPES | AUT_Recipes | AUT_Recipes |
| 57 | SIII | AUT_SIIIComm | AUT_SercosIIIComm |
| 58 | TOOLBOX | AUT_TBX | AUT_Toolbox |
| 59 | TPL_PD | AUT_TPL_PD | AUT_Template_PD |
| 60 | TRANSLATIONS | AUT_TRANS | AUT_Translation |
| 61 | PNP | AUT_PNP | AUT_PnP_PD |
| 62 | SIMPLEROBOT | AUT_SIMPLE_ROBOT | AUT_SimpleRobot_PD |
| 63 | TPL_M2XX | AUT_TPL_M2xx | AUT_Template_M2xx |
| 64 | TRAJ | AUT_TRAJ | AUT_Trajectories_PD |
| 65 | MCR | AUT_MCR | AUT_MultiCarrier |

> A new source ID is only needed for a library that raises errors through `fbError` (`SetError`/`ForwardError`).
> Libraries that use the method-return variant (see below, e.g. `AUT_MPF`) do **not** get a source ID.

## Migration variants

Not every library fits the same shape. Three patterns were used:

### 1. Full migration (FB-instance errors)
The library has one or more FBs that raise errors and expose `q_xError`/`q_sError` outputs (or set them on a STAT
struct). Create the mechanism, add `fbError` + `q_stErrorInfo`, `LinkFeedback` in the cyclic body, and replace each
error site with `fbError.SetError(...)` / `ClearError()`. Old string-only error helpers (e.g. a `SetError(sMsg)`
method that only sets `q_sError`/`q_xError`/`fbDiag`) are **removed**. Where a rich helper does more than raise text
(HMI error list, TPL exception), keep it and add `fbError.SetError` **alongside** it (coexistence, like `fbDiag`).
Examples: `AUT_PnP_PD`, `AUT_SimpleRobot_PD`, `AUT_MultiCarrier`, `AUT_Template_M2xx`.

### 2. Bridge (large / high-risk internal error propagation)
When a library has a huge, intricate internal error mechanism (many FBs, accumulators, pointer-registered outputs)
that is too risky to rewrite, do **not** migrate every site. Instead: add `q_stErrorInfo` to the public struct, create
the mechanism, and wire `fbError` at the **single central consolidation point** so that when the existing `q_xError`
becomes true, `fbError.SetError(<generic enum>, <existing error text>, …)` populates `q_stErrorInfo`. Use dummy
locals in `LinkFeedback` so the existing outputs are preserved. The existing texts are untouched (they become the
detail). This was used as an **interim** step on `AUT_Trajectories_PD` (only `ST_Trajectory.q_stErrorInfo` +
`FB_Execute.Update` were touched, wired through the same `RegisterOutput`/`UpdatePointers` pointer mechanism), which
was **then taken to a full per-error enum** — so no shipped AUT_* lib currently ships a pure bridge.

### 3. Method-return errors (no `fbError`)
Some libraries report errors as **method outputs** (`q_etError : ET_Error_<SUFFIX>` and `q_sError` are `VAR_OUTPUT`
of a *method*, returned per call — not persistent FB state). The `FB_Error`/`fbError`/`ST_ErrorInfo`/`SOURCES`
machinery (which is FB-instance-based + `LinkFeedback` binds FB outputs) does **not** fit. Instead: extend the enum
and add `FC_GetErrorText_<SUFFIX>` as the central text source, and set `q_etError := ET_Error_<SUFFIX>.X;
q_sError := FC_GetErrorText_<SUFFIX>(q_etError)` (+ detail) at each site. No `FB_Error`, no `SOURCES`, no dependency.
Example: `AUT_MPF` (kept its existing 0-based, PascalCase enum and its `q_etError` return pattern).

## Migration recipe (full variant, step by step)

1. Create the `Errors` folder under the namespace folder; verify placement (CreateCode can spawn a stray duplicate).
2. Create `ET_Error_<SUFFIX>` (enum from 1), `FC_GetErrorText_<SUFFIX>` (CASE → original texts),
   `FB_Error_<SUFFIX>` (create with a plain `FUNCTION_BLOCK … EXTENDS … IMPLEMENTS …` decl first, then set the
   `{attribute 'hide'}` + `INTERNAL` decl via scripting — CreateCode rejects the attribute/INTERNAL prefix).
3. Create the `GetErrorText` and `FB_Init` methods on `FB_Error_<SUFFIX>`.
4. `AddLibrary('AUT_Error', <version>)`.
5. Add a source entry to `AUT_Error.SOURCES`.
6. On the consuming FB: add `fbError : FB_Error_<SUFFIX>`, `q_stErrorInfo : AUT_Error.ST_ErrorInfo` output
   (and dummy locals if needed), `LinkFeedback` in the cyclic body.
7. Replace each error site with `SetError` / `ForwardError` / `ClearError`.
8. Save the temp version (base version), then apply release-notes + version bump and save the New libs version.

## Coexistence

The new error system sits **beside** existing diagnostics, it does not replace them:

- `fbDiag` (AUT_Diagnostics) keeps logging to the diagnostics list; the reference pattern forwards a `fbDiag`
  error into `fbError` via `ForwardError` where relevant.
- `AddToErrorList` (HMI error list) and `TPL.FC_SetException` (Schneider exception system) are kept; `fbError.SetError`
  is added alongside.
