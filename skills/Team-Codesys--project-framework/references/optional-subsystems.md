# Optional subsystems — only in some projects

Check whether the project has a subsystem before relying on this page (search for `Oee`,
`HardwareStatistics`, `GVL_OPCUA`). Learned on projects with an older template; verify in the project at
hand. The project's own OEE facts (id bases, customer feed, customer rules) belong in its debug folder.

## OEE reason reporting

**What it is.** Every module runs an `Oee` method each scan that determines a non-production reason and
passes it to its neighbours; a reporter module turns one module's reason into the customer's OEE feed.

**Reason encoding.** `udiOeeStateWithId = state × 1_000_000 + oeeId` (state digits then id). The id is
four levels `unit / subunit / component` (two digits each) from `ET_OeeId_PLCx`; each PLC has its own unit
base (`GVL_OEE.Gc_uiStartIndexOeeIdMainModules`). A reason with only a module id (too few digits) is
rewritten to `<module>_UnknownComponent` (`FC_CheckOeeStateWithIdHasFourLevels`). States live in
`ET_OeeState` (e.g. 2 Unknown, 44 Starvation, 45 Blockage, 46 MessageActive, 47 StepByStep, 49 TimeOut,
53 Error, 59 OutOfMaterial) — many exist but are rarely used.

**`Oee` method structure** (machine started, ELSIF chain = priority):
1. own **message active** (checked first — an own message always wins);
2. cycle-waiting reason / step-by-step;
3. waiting on **infeed** → adopt `rstFrom<infeed>.udiOeeState`;
4. waiting on **outfeed** → adopt `rstFrom<outfeed>.udiOeeState`;
5. else → fallback (latched last-known reason or Unknown, depending on version).

Machine stopped: e-stop → adopt a neighbour reason only if it is an **Error**, within a short
"recently stopped" window → after a long stop force `Stopped` → door → stopped latch.

Reasons propagate hop-by-hop **against the wait**: a starved unit takes its infeed's reason, a blocked
unit its outfeed's. Neighbour direction comes from the wiring in `Base_Logic_active`, not from comments.

**Log format** (diag): `OEE from <oldId> to <newId> <StateName> <U.Sub[.Comp]> [<SourceTag>]`. Newer
versions may add a 4th token (`Self`, `NbUp`, `NbDwn`, `NbPrc`, `SfStp`, `NbStp`, `UnkLat`, `StpLat`,
`DorLat`) — printed only on a change, so it shows how a reason was acquired, not how it was held.

**Customer feed.** A project-specific translator FB maps states to the customer's categories and
filters them (jitter filter + minimum dwell). The feed is typically **one module's variable**, not an
aggregate — check which module feeds it (often an action under `MainMachine;IO;OUTPUTS;HWCopy_Outputs`).
A layout that worked: **one package per main module** (`ST_OpcUa_<main>` = `stOee : ST_OeeModuleData` +
`stProcess` …). One chosen unit per main module (the unit that removes rejects, else the process unit) fills
`q_stOeeData` in its own program interface, with its own translator instance in its `Oee` method; the
output action only copies one struct per main module. Only the reporting units get this code.

**Known failure patterns** (check these first when "the dashboard shows the wrong cause"):
self-message preempting the real root; latch echo between two idle neighbours; message id lost during
the message dwell (helper FB raising a message outside the guarded step range); feeders that never
report `OutOfMaterial`; stopped modules self-labelling `Stopped`; the reporter holding a stale label
(jitter freeze); Error being the only state that survives a stop (phantom errors that recirculate).

**Stale anchor (reasons stuck for hours).** A latched fallback (`udiLastGoodReason`, sources
`UnkLat`/`StpLat`/`DorLat`) without an age limit: a unit that is cycling normally but matches none of its
`Oee` wait branches (e.g. a robot mid-trajectory) stays in the fallback and keeps sending its **last**
reason to its neighbours — **also while it is producing**, because neighbours get the non-production
reason (`udiTempNonProductionStateWithId`), not `Running`. One old message then becomes the reason for
every later stop in the section. Recognise it: the unit's own OEE log shows **no change for a long time**;
the reporter keeps sending the same old reason for unrelated stops. **Sending the latched reason while
producing can be intended**: after a stop the chain is empty, and units further down keep blaming the
original cause during the refill — check the project's rules before "fixing" it by dropping stop reasons
from the latch. A fix that worked: **every** latched reason — also the unit's own — gets a maximum age
(e.g. 15 min); the timer restarts whenever the reason changes, and on expiry the latch is overruled (own
Unknown / Stopped / DoorOpen, log token `LatExp`). Local reasons that fire before they are a real problem
(e.g. "camera not responding") are only accepted once the unit's own running timer has run out; neighbour
reasons are taken immediately.

**Message lag.** The base code builds `q_stGeneralState.xMessage` from the previous cycle's accumulation,
so on the cycle a message is answered `xMessage` is still TRUE while the source flag is already FALSE →
the `Oee` fallback reports the unit's own id (`Msg <unit>.Unknwn`), which then latches. Fix: hold the last
attributed message reason for as long as `xMessage` stays TRUE.

**One FB for the general part.** A project can have moved the general part of every `Oee` method (the
priority chain, timers, latch, log) into one FB (e.g. `FB_OeeReason`); each `Oee` then only fills
candidates (neighbour error, drive error, message source, local reason, wait on a neighbour — `VAR_INST`,
reset every cycle) and calls it. Check which form the project has: if it has the FB, change OEE behaviour
there. Converting another project the same way is a bulk change ([[Team-Codesys--debug-session]] → references/bulk-and-interface-changes.md).

**Invisible stall.** A unit that retries forever without raising a message (e.g. a robot re-placing
because a sensor never confirms) produces **no** OEE reason of its own; if it also counts each attempt
as a good product it looks `Running`. Only the step/breakpoint log shows it.

**Section isolation.** Lines split into sections (per PLC group) can cut the propagation at a section
border and substitute `ProblemSection<n>` for the neighbour's reason. At the border unit, check that
the substitution is written into the **reported** reason variable, in the running branches as well as
the stopped branch — a write into the wrong variable silently loses it.

**How to trace a reason to its origin:** query the reason's dotted path (e.g. `*<sub>_<n>*`) over a wide
window and find the **first `Self`** — that is where and when it was raised; every later `Nb*` line is
a copy. Then check the anchor unit's OEE log for how long it held it. The customer-side label comes
from the customer's own id→name table — a wrong name there is not a PLC bug (compare with
`FC_OeeIdToString_PLCx`).

Counters (good/bad) are usually reported through events (`ReportEQEvent(Count_GOODPRODUCT)`) into
`G_stRetains.…stParetoCounters`; check *where* the event fires — counting inside a scheduling query has
miscounted. The generated count in `Program_Active` step 50000 is often unreachable: 1000 → 1100 sits
behind `IF FALSE THEN (*Change to start condtions...*)`. Check how a counting step is entered before relying on it.
Count once per hand-over, multiplied by what is handed over (e.g. `GC_uiProductsPerPH`), and set `uiProductsPerCycle`
in the user LinkConfig to the same multiplier, so the OEE "running" window fits.
**Which products count as bad is a customer rule** — look it up in the project's `00_ProjectRules.md` (ask if
it is not there). Per-reason reject counts are usually keyed on the product's `etFailPos` at removal — check
that enum first (duplicates, per-PLC copies).

## HardwareStatistics

Per-axis / per-cylinder / per-robot condition data (`TemplateBase;MainMachine_Base;TOOLS;HardwareStatistics`):
entity FBs `FB_HardwareStatisticsAxis/Cylinder/Robot` (declared in each unit's `_Base`, called every
cycle from `Base_Logic_active`), registered with a global manager
(`FB_HardwareStatisticsGlobalManager`, `Register*` + `Calculate*OeeData` methods), constants in
`GVL_HardwareStatistics`. A robot is one entity; its drives are sampled inside `FB_HardwareStatisticsRobot`.
Interfaces `IF_HardwareStatistics*` — methods/properties of interfaces may not be reachable through the
MCP; create them in the IDE.

## OPC UA

Exposed data sits in `Application;GVL;OPCUA;GVL_OPCUA` (often only an OEE struct; namespace `ns=2`,
NodeId = symbol path `Application.GVL_OPCUA.<struct>.<tag>`). Reading a live production line over
OPC UA: **batched reads only** (~20 nodes per request, pauses in between), never per-node attribute
loops; on dropped sessions stop and wait instead of retrying harder.

Starting the server: `PRG_OpcUa` (Schneider `SystemInterface.FC_OpcUaStart`, opens firewall port 4840, raises the
cycle check time once) in its own task, plus a Symbol Configuration that publishes only `GVL_OPCUA` (device-level, done
in the IDE). Process data per product: one set per product holder with the PH id, the values + limits and the same
2 s `xNewData` pulse as the hardware statistics; take the value at the moment it is made (the PH's `adwProcessData`
is overwritten module after module).
