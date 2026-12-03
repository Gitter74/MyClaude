# Using the AUT Error System in a Project — User Manual

This manual explains how to **consume and use** the standardized AUT error system (the `AUT_Error` library)
inside a machine project. It is written for the project engineer who has to collect errors from the AUT
libraries, raise the project's own errors, and present them on the HMI / diagnostics — not for the library
author who builds the mechanism into a library (that is [error-system.md](error-system.md)).

Everything below is generic: replace the placeholder names (`<Project>`, `ET_UserError`, `PRG_ErrorHandling`, …)
with your project's own.

---

## 1. What you get

Every AUT library reports **its own** errors through a single, uniform record — `AUT_Error.ST_ErrorInfo`.
Whoever raised the error (a deep motion FB, a communication FB, your own project code) fills in the same fields,
so one central layer in your project can collect them all and show them the same way. Each error carries:

| Field (`ST_ErrorInfo`) | Meaning |
|---|---|
| `uiSourceID` | *Who* raised it — a number from the `AUT_Error.SOURCES` registry (each library and the project have one). |
| `dwErrorNumber` | *What* went wrong — the raiser's error enum value (unique within that source). |
| `sError` | The display text for that error number (from the raiser's text function). |
| `sIdentification` | The instance path of the FB that raised it (so two instances of the same FB are distinguishable). |
| `sInfo` | Free detail string: the *why* — an index, a limit, an axis name, an underlying driver message. |

Plus the raise site records the **POU name** and **position** (`__POUNAME()`, `__POSITION()`), so you can jump
straight to the line that raised it.

The pair `(uiSourceID, dwErrorNumber)` is a globally unique error id across the whole machine — useful as the key
for an error list, a history, or an HMI code. A common convention is `uiSourceID * 100 + dwErrorNumber`.

---

## 2. The two sides

```
  ┌─ AUT library FB ──────────┐        ┌─ Your project ─────────────────────────────┐
  │ fbError.SetError(...)      │  q_st  │  IF fbLib.q_xError THEN                     │
  │ exposes  q_stErrorInfo ────┼───────▶│      ForwardError(..., fbLib.q_stErrorInfo);│
  └───────────────────────────┘ ErrorInf│  END_IF                                    │
                                        │                                            │
  ┌─ Your project code ───────┐         │  central handler:                          │
  │ SetError(ET_UserError.X,…)├────────▶│   • build display string                   │
  └───────────────────────────┘         │   • push to HMI / diagnostics / history    │
                                        │   • stop the machine if needed             │
                                        └────────────────────────────────────────────┘
```

- **Producer** — every FB that detects a fault calls its own `fbError.SetError(...)` and publishes a
  `q_stErrorInfo` output. AUT libraries already do this; your own project code can do it too — **anywhere**.
- **Consumer** — something reads the resulting `ST_ErrorInfo` records and reacts (shows them on the HMI, logs
  them, stops the machine).

**There is no fixed architecture you must follow.** You can instantiate an `fbError` in any FB, program or
action, raise an error right there, and read its `q_stErrorInfo` locally — exactly the way a library FB does it.

**Recommended style: one `fbError` per program component.** Give each meaningful part of the program (each FB /
module) its own `fbError`, just like every library FB owns one. The error is then raised, latched, cleared and
read *where it happens*, close to the code that knows the context. This keeps error handling local and
composable, and it scales without a growing central bottleneck.

A **single central handler** (Section 6) is mostly useful when you *retrofit* the error system into an existing
project that already has its own error flow — you bolt one aggregation point on top instead of touching every
component. That is exactly why the example project is built centrally: the AUT error system was introduced there
later. For a new project, prefer the per-component style.

---

## 3. Prerequisites

1. **Add the `AUT_Error` dependency** to the project (Library Manager → add `AUT_Error`, fixed version).
2. **Reserve a source id for the project itself.** Errors that originate in *project* code (not in a library)
   need their own entry in the `AUT_Error.SOURCES` GVL. By convention the project uses the reserved name
   **`SOURCES._PROGRAM`** (in the "other" range 200–250). Every AUT library already has its own id; you only
   add one for the project. See the SOURCE-ID registry in [error-system.md](error-system.md).

---

## 4. Step 1 — a project error FB (`FB_Error` subclass)

The project defines exactly one FB that extends the library base, the same shape a library uses. It is the
project's `fbError`:

```iecst
{attribute 'reflection'}
FUNCTION_BLOCK FB_UserError EXTENDS AUT_Error.FB_Error IMPLEMENTS AUT_Error.IF_ErrorText
VAR
    {attribute 'instance-path'}
    {attribute 'noinit'}
    sInstancePath : STRING;
END_VAR
```

Body — publish the instance path as the identification, then run the base:

```iecst
SUPER^.i_sIdentification := sInstancePath;
SUPER^();
```

`FB_Init` method — register this FB as its own text provider:

```iecst
SUPER^.i_ifErrorText := THIS^;
```

`GetErrorText` method (from `IF_ErrorText`) — map an error number back to its text, but **only for the
project's own source** (library numbers are resolved by the library that raised them):

```iecst
METHOD GetErrorText : AUT_Error.ERRORSTRING
VAR_INPUT
    i_dwErrorNumber : DWORD;
    i_stSource      : AUT_Error.ST_ErrorSource;
END_VAR
// ---
IF (i_stSource.uiSourceID = SOURCES._PROGRAM.uiSourceID) THEN
    GetErrorText := <YourTranslateFunction>(i_dwErrorNumber);
END_IF
```

---

## 5. Step 2 — the project's error enum + text

Just like a library, the project owns:

- **An enum `ET_UserError`** — one value per distinct project error, e.g. `E039_MotionBlocked_ToolNotUp`.
  Keep the values stable; they become part of the machine-wide error id.
- **A text function** that maps each enum value to a (translatable) display string, e.g. a
  `CASE i_etError OF … END_CASE` returning `FC_TRANS(id, 'English default')`. This is what `GetErrorText`
  above delegates to.

This gives project errors the same "number → text" structure every library has.

---

## 6. Step 3 (optional) — a central error handler

> **This is a pattern, not a rule, and not the recommended default.** For a new project prefer one `fbError` per
> component (Section 2). A central handler mainly earns its place when you *retrofit* the error system into an
> existing project, or when you deliberately want *one* place that owns the HMI message, the error history and the
> machine reaction. Skip this section if each component reads its own `q_stErrorInfo` locally.

A typical central program (e.g. `PRG_ErrorHandling`) acts as a shared sink. It usually offers:

- **`SetError_ErrorInfo(i_stForwardErrorInfo : ST_ErrorInfo)`** — the entry point that takes *any*
  `ST_ErrorInfo` (from a library or from project code) and:
  1. builds a human-readable line, e.g.
     `'<sourceID>.<number> <identification>: <sError> (<sInfo>)'`;
  2. writes it to the HMI status string;
  3. adds/updates it in an active-error list (keyed on `uiSourceID*100+dwErrorNumber`);
  4. appends it to a diagnostics list and a retained error history with a timestamp;
  5. triggers the machine reaction (stop motion, block a mode, …) when appropriate.
- **A reset** (e.g. `ResetLastError`) that clears the active-error list when the operator acknowledges.

If you use this pattern, keeping the *reaction* (what stops, what a warning is vs. an error) in one place is
the whole point of funnelling errors through it.

> An error with `dwErrorNumber = 0` means "no error"; treat it as a clear for that source.

---

## 7. Raising the project's OWN error

Wrap the raise in a small helper on the program that holds the project `fbError`, so call sites stay short:

```iecst
// helper: SetError(i_etError, i_sExtendedMsg, i_sPouName, i_sPosition)
fbError.SetError(
    i_dwErrorNumber := i_etError,          // an ET_UserError value
    i_sInfo         := i_sExtendedMsg,     // the 'why' detail
    i_sPouName      := i_sPouName,
    i_sPosition     := i_sPosition,
    i_stSource      := SOURCES._PROGRAM);  // this project's source id

// The error now lives on fbError.q_stErrorInfo — read it right here, or (optional) hand it to a
// central handler if you use one:
// PRG_ErrorHandling.SetError_ErrorInfo(fbError.q_stErrorInfo);
```

At the actual detection site you then just write:

```iecst
IF (<fault condition>) THEN
    ResetMotionCmd(i);                     // your own safe reaction
    SetError(
        i_etError      := ET_UserError.E039_MotionBlocked_ToolNotUp,
        i_sExtendedMsg := <axis name / index / value>,
        i_sPouName     := __POUNAME(),
        i_sPosition    := __POSITION());
END_IF
```

**Always pass `__POUNAME()` and `__POSITION()`** — they cost nothing and make the error traceable to the line.
Put concrete context in `i_sExtendedMsg` (which axis, which index, which limit) — that is what makes an error
actionable on the shop floor.

---

## 8. Consuming a library FB's error (forward it)

Every AUT library FB that can fail exposes `q_xError` and `q_stErrorInfo` (and usually `q_etError` /
`q_sExtendedError`). Right after you call the FB, forward its error into your handler:

```iecst
G_fbLoader( ... );          // call the library FB

IF (G_fbLoader.q_xError AND <you want to act on it now>) THEN
    ForwardError(
        G_fbLoader.q_etError,
        G_fbLoader.q_sExtendedError,
        __POUNAME(), __POSITION(),
        G_fbLoader.q_stErrorInfo);      // <-- the library's own record, passed through intact
END_IF
```

The `ForwardError` helper hands the record to a project `fbError` (and, if you use a central handler, on to it):

```iecst
// helper: ForwardError(i_etError, i_sExtendedMsg, i_sPouName, i_sPosition, i_stForwardErrorInfo)
fbError.ForwardError(
    i_dwErrorNumber := 0,                       // 0 = keep the original number from the record
    i_stErrorInfo   := i_stForwardErrorInfo,    // the library's ST_ErrorInfo
    i_sPouName      := i_sPouName,
    i_sPosition     := i_sPosition,
    i_stSource      := SOURCES._PROGRAM);

// optional, only if you use a central handler:
// PRG_ErrorHandling.SetError_ErrorInfo(i_stForwardErrorInfo);
```

You don't even need the intermediate `fbError` here: if you only want to react to the library error locally,
just read `fbLib.q_stErrorInfo` directly. `ForwardError` is for **re-raising** it under your own source so it
becomes part of your project's error stream.

**`SetError` vs `ForwardError`:**

- **`SetError`** — the fault *originates here*, in project code. You supply an `ET_UserError` value and
  `SOURCES._PROGRAM`.
- **`ForwardError`** — the fault came from a *deeper AUT library* that already produced an `ST_ErrorInfo`.
  Pass that record through unchanged (number `0` keeps the original source id + number, so the HMI still shows
  *which* library really failed).
- A fault from a **non-AUT** library (e.g. a Schneider driver returning only a numeric code + text) cannot be
  forwarded — raise it as a **new** `SetError` with the translated driver text as `i_sExtendedMsg`.

---

## 9. Wire the feedback each cycle (`LinkFeedback`)

Call the project `fbError` and its `LinkFeedback` **every cycle**, before any Set/Clear runs. `LinkFeedback`
re-publishes the latched state into the outputs you bind:

```iecst
fbError();
fbError.LinkFeedback(i_rxError := 0, i_rsError := 0, i_rstErrorInfo := q_stErrorInfo);
```

- Bind the outputs you actually want. Pass **`0`** for `i_rxError` / `i_rsError` if you only need the full
  record on `q_stErrorInfo` (typical for the project aggregator, which reads the record, not a bare bool).
- ⚠️ If you *do* bind `i_rsError`, its variable must be typed **`AUT_Error.ERRORSTRING`** (a long string), not a
  plain `STRING(80)` — a short string fails to compile ("String variable too short for VAR_IN_OUT parameter").

---

## 10. The latch — and why you MUST clear

> **⚠️ `q_xErrorSet` never becomes TRUE in `AUT_Error` 1.0.1.9 and 1.0.1.10** (source read 2026-10-02:
> `xSetErrorRaised` is never set). A branch on `fbError.q_xErrorSet` never runs, and `NOT fbError.q_xErrorSet`
> is always TRUE, so it gates nothing. This affects the `q_xErrorSet` guard in the code example below. Until
> the library is fixed, gate on a bit of your own or on `fbError.q_xError`; `q_xErrorCleared` does work. Read
> [error-system-core.md](error-system-core.md), section "`q_xErrorSet` wordt nooit TRUE", before you rely on it.

`SetError` / `ForwardError` **latch** in the `FB_Error` base: once an error is active it is **not** overwritten
by a later `SetError`, and `LinkFeedback` re-publishes that latched error to `q_stErrorInfo` **every cycle**.

Consequences you have to design for:

- A bare `q_xError := FALSE` in an idle step masks the bool for one scan only — it does **not** clear the latch.
  `q_stErrorInfo` keeps showing the last error forever until you clear it.
- **Every place that raises through `fbError` must call `fbError.ClearError()` at its reset point.** For the
  project this is normally the operator's error-acknowledge / reset command (the same action that clears the
  active-error list in the handler).
- **Never call `ClearError`/`SetError` cyclically.** Gate them on a state so they run once:

  ```iecst
  IF (<source error>) THEN
      IF (NOT fbError.q_xErrorSet) THEN fbError.SetError(...); END_IF   // once, on the rising edge
  ELSIF (fbError.q_xErrorSet) THEN
      fbError.ClearError();                                            // once, when the source is clear
  END_IF
  ```

  (`q_xErrorSet` is the latch flag; if you linked a bool through `LinkFeedback`, that bool works as the guard
  too.) See the cyclic-clear rules in [error-system.md](error-system.md).

---

## 11. From record to message (display convention)

A readable line that keeps the machine-wide id visible:

```iecst
// error from a library (source <> _PROGRAM): show source, number, identification, text
sMsg := FC_MakeText_EXT4('{1}.{2} {3}: {4}',
            UINT_TO_STRING(st.uiSourceID),
            DWORD_TO_STRING(st.dwErrorNumber),
            st.sIdentification,
            st.sError);

// project's own error (source = _PROGRAM): identification is redundant
sMsg := FC_MakeText_EXT3('{1}.{2}: {3}',
            UINT_TO_STRING(st.uiSourceID),
            DWORD_TO_STRING(st.dwErrorNumber),
            st.sError);

// append the detail when present
IF (st.sInfo <> '') THEN
    sMsg := FC_MakeText_EXT2('{1} ({2})', sMsg, st.sInfo);
END_IF
```

Use the translation helpers (`FC_TRANS` / `FC_MakeText…`) so the message follows the operator's language — see
the translation skills. The source id + number stay in the text so support can identify an error regardless of
language.

---

## 12. Checklist

- [ ] `AUT_Error` added as a fixed-version dependency.
- [ ] A `SOURCES._PROGRAM` entry exists for the project (range 200–250).
- [ ] One `FB_Error` subclass (`EXTENDS AUT_Error.FB_Error IMPLEMENTS IF_ErrorText`) with `FB_Init` +
      `GetErrorText`.
- [ ] A project `ET_UserError` enum + a text/translate function feeding `GetErrorText`.
- [ ] **Preferred:** an `fbError` in each program component, raising/reading its error locally.
- [ ] *(optional / retrofit)* a central handler (`SetError_ErrorInfo`) that owns the HMI string, the active-error
      list, the history and the machine reaction — mainly when bolting the system onto an existing error flow.
- [ ] Each `fbError()` + its `LinkFeedback(...)` called every cycle before Set/Clear.
- [ ] Own faults raised with `SetError(ET_UserError.X, detail, __POUNAME(), __POSITION())`.
- [ ] Library faults forwarded with `ForwardError(..., fbLib.q_stErrorInfo)` right after the FB call.
- [ ] Non-AUT driver faults re-raised as a new `SetError` with the driver text as detail.
- [ ] `ClearError()` on the operator reset, gated on a state (never cyclic).

---

See also: [error-system.md](error-system.md) (the full library-side mechanism, SOURCE-ID registry, migration
recipes), and the [conventions.md](conventions.md) skill for packaging AUT libraries.
