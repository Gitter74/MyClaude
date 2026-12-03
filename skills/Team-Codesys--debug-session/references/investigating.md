# Investigating a problem

One file per problem: `investigations\YYYY-MM-DD_<topic>.md`, updated as a running log (newest at the
bottom, each update dated). Sections:

```markdown
# <topic>
## Complaint        who, when (local time + UTC), what exactly, source (mail, call, screenshot)
## Evidence         log extracts with query + time window, code excerpts with POU path
## Analysis         mechanism, what's verified vs inferred
## Root cause
## Fix plan         POUs (base or user code?), changes, risk, how to verify
## Status           proposed / agreed / applied (version) / verified on the line
## Open
```

## The loop
1. **Pin the time.** Reports are in local time; logs are usually UTC. Convert and write both down.
2. **Look at what the machine said** (if logs exist): the module's own stream first, then its
   neighbours over the same window, lined up by timestamp. Step numbers tell you which branch of the
   code was active.
   **A step log that compares at the end of the cycle hides intermediate steps.** With
   `IF uiStepNr<>uiPrevStepNr THEN log…` after the `CASE`, a step that is set and executed and left in the
   same cycle never appears (e.g. a command bit sets `uiStepNr := 4000` before the `CASE`, step 4000 sets
   4010 → the log shows `0 TO 4010`). The same goes for every `xRedo` chain. Its status text does show up,
   which proves the step ran.
3. **Map it onto the code**: which step, which condition, which neighbour signal.
4. **Form a hypothesis and check it both ways** — does the code allow it, and do the logs show it?
   A timing coincidence is a hypothesis, not a finding: say so, and don't build the next step on it
   until the code or the log confirms it (or the user, who knows the machine).
5. **Check independent channels** (diag/status, operator messages, OEE if present): a problem can be
   loud in one and silent in another.
6. First suspects for crashes/freezes: implicit-check PRGs (CheckBounds etc.) and log floods that may
   have overwritten the cause. **A PLC that stops at boot** (e.g. after a program swap): ask for the
   **call stack** (Online → Call stack) and the Device **Log** tab before anything is reset — they point to
   the POU and line. Never Reset cold/origin (wipes retain). When socket structs changed, one PLC can't be
   rolled back alone: fix forward, rebuild that PLC's app, restart it.
7. **No logs for what you need?** Propose a temporary diag line (one line per change, no spam, with a
   searchable anchor word) — as a plan, agreed before it goes in. Remove it afterwards.
8. Write the result in the investigation file; if the machine map was wrong or incomplete, fix
   `MachineDoc` too.
9. **Close with a status per reported item** in the investigation file (a small table: item as the
   customer saw it → cause → verified / fixed / pending / open), so the answer to the customer follows
   directly from it.

## "The robot did something strange" (operator report)
- The operator's time can be a minute or more off — search a few minutes around it and match on what happened.
- Read the unit's step + breakpoint + break-step lines **together with** its `<module> TRAJ …` lines and the gripper
  cylinder's lines: TRAJ shows where the robot was (e.g. above the tray) and `Abort robot` / `Reset all`.
- Find the branch in `ExecuteBreakpoint` that logged the text, then **count how often it fires over a day** — a
  once-off vs 29×/day is a different problem.
- Use the unit's **own startup check** as an independent channel: a retry "product still there" followed 1.5 s later by
  "Startup without product" proves the retry was a false positive.
- Sensor timing: have the user switch on `xLoggingActive` for the sensors involved (a setting, no code — see
  [[Team-Codesys--project-framework]] → references/sensors-and-axis-moves.md), then line the edges up against the
  breakpoints per cycle. The cause can be mechanical (e.g. a misaligned sensor) — say so, the user/operator can
  check it on the machine.
- The user knows the design intent ("this routine throws a failed pick away"): check the code does what was intended
  and whether its **trigger** is true, before calling the behaviour wrong.

## Answering the customer
When the complaint came from the customer, offer a short report at the end, in the customer's language
(recorded in `00_ProjectRules.md` — ask once if it is not), addressed by name, **a few lines per reported
item**: cause, what the customer saw and why, action + when (done today / next download / their side).
No internal code names beyond what the customer already sees (unit and sensor tags are fine). Mark
anything not verified as presumed (*vermoedelijk*). Save it as
`investigations\YYYY-MM-DD_reply_<customer>_<topic>.md` and give it inline so the user can paste it into
a mail; the user checks and sends it.
**The contact person in the text is the one the user names, not the account owner or the session user.** Ask once who the customer
should contact and record it in `00_ProjectRules.md`. **A generated file sent to a customer gets clean document properties:** author =
our company, and no generator description or default title. Check the properties before handing the file over.
