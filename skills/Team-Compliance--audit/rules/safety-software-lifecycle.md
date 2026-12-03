# Safety-related application software — ISO 13849 / IEC 62061

> **Reference file, not a command.** Read by `/Team-Compliance--audit plc`, and **before starting** a project that
> contains safety logic — most of what this asks for cannot be produced afterwards. Legal framing:
> [machinery-regulation](machinery-regulation.md).

> **Requirement vs recommendation.** Only lines marked **[REQUIRED]** are the legal bar — failing
> one is non-compliance. **[WAY]** is a recognised way to satisfy a requirement, substitutable for
> another good one. **[OURS]** is a choice this organisation made, binding by decision, not by law.
> An unmarked line is **[WAY]**. Never quote an unmarked line to a customer, an auditor or a notified
> body as something the law demands.


**[REQUIRED] is the Machinery Regulation's essential health and safety requirements, not this
standard.** ISO 13849 and IEC 62061 are *harmonised standards*: applying them gives a presumption of
conformity, which is why everyone uses them, but they are **voluntary**. Conformity can be
demonstrated another way — it is simply much harder, and a machine builder will almost certainly
insist on the standard route. So treat everything below as **[WAY]**: the accepted path, not the law.

This is the standard your safety logic is judged against, and the evidence the machine builder needs
from you before they can CE-mark. **ISO 13849-1:2023** absorbed the validation requirements that used
to live in ISO 13849-2:2012, so validation is now specified in Part 1 alongside design.
IEC 62061 is the alternative route, more common where the control system is complex or
electronics-heavy; the deliverables below map onto either.

## The trap to know before you write a line: LVL vs FVL

ISO 13849 splits software by the **language** it is written in, and the split changes which
requirements apply:

| Language scope | Typical languages | Requirements that apply |
|---|---|---|
| **LVL** — limited variability | Ladder diagram (LD), function block diagram (FBD) | The **SRASW** measures for safety-related *application* software |
| **FVL** — full variability | Structured Text (ST), and anything general-purpose | The **SRESW** measures for *embedded* software — substantially heavier |

**Writing a safety function in Structured Text because it is more expressive moves you out of the
application-software regime and into the embedded-software one.** That is a real cost — more rigorous
specification, verification and documentation — taken on for a convenience, usually without anyone
deciding it deliberately.

**The rule: safety logic in LD or FBD unless there is a written reason not to.** If ST is genuinely
required for a safety function, record the decision and budget for the SRESW requirements. Standard
(non-safety) code has no such constraint — write it in whatever suits.

## The V-model, and why it is not bureaucracy here

ISO 13849 uses the V-model: specify → design → implement → verify → validate, with each right-hand
activity testing the left-hand artefact at the same level.

The reason it matters practically is not the diagram. It is that **validation evidence must be
traceable to a specification**, so a safety function with no written specification cannot be
validated — you can demonstrate the machine stops, but not that it stops in every case it was
required to. That is the gap a notified body or an accident investigator finds.

## What each safety project must produce

Per machine, per safety function. Produce as you go; none of this is reconstructable at handover.

1. **Safety requirements specification (SRS)** — one entry per safety function: what it does, its
   required performance level (PL_r) or SIL, inputs, outputs, reaction time, behaviour on fault,
   behaviour on power loss and restart, and which operating modes it applies in.
2. **Architecture and the PL/SIL calculation inputs** — category, channel structure, diagnostic
   coverage, common-cause factors, component data (MTTFd/B10d). The machine builder does the
   calculation; you supply what the software contributes and what you assumed.
3. **Software design** — modular structure, clear separation of safety from standard code, defined
   interfaces between them, and named data flows. **Safety and standard logic must be separable on
   inspection**, not interleaved.
4. **Coding guidelines actually applied** — defensive programming, no unbounded loops or dynamic
   behaviour in safety paths, no writing to safety variables from standard code, symbolic naming,
   consistent structure, no magic numbers. Write the guideline down once for the company; reference
   it per project rather than restating.
5. **Verification records** — code review against the guidelines and against the SRS, per safety
   function, with reviewer and date. A review nobody signed did not happen.
6. **Validation records** — the tests that demonstrate each safety function behaves as specified,
   including fault-injection where required, plus the analysis that supplements the testing.
   ISO 13849-1:2023 is explicit that analysis **supplements** the tests rather than replacing them.
7. **Version identification** — project version, checksum or equivalent, controller firmware version,
   and where the archived project lives. This is what makes "the version assessed is the version
   running" checkable later.
8. **Modification record** — every safety-relevant change after handover, tied to the
   substantial-modification assessment in [machinery-regulation](machinery-regulation.md) §2.

## Failure modes seen repeatedly in integrator work

These are the ones that turn a competent job into an indefensible one:

- **No SRS.** The safety functions exist only as implemented code and in the commissioning
  engineer's head. Nothing can be validated against anything.
- **Forces left in the delivered project.** A forced input used during commissioning that ships to
  site defeats the safety function silently. Check for and clear forces before handover; record that
  you did.
- **Safety and standard code interleaved** in the same POU, so no reviewer can tell what is
  safety-relevant, and any later edit is a safety edit.
- **Library drift.** A copied-and-modified safety block that has diverged across ten machines, with
  no version identity, so a defect found on one cannot be traced to the others. If you reuse blocks,
  version them — and read [machinery-regulation](machinery-regulation.md) §1 before *selling* them.
- **The archived project is not the delivered project.** Someone made a change online at 22:00 during
  commissioning and did not archive it. Everything downstream is now fiction.
- **Validation by "we tested it on the day"** with no record of what was tested or what passed.
- **Password-protected project with the password known to one person who has left.** A safety project
  nobody can open cannot be maintained, and the customer's only route is a full re-engineering.

## Cybersecurity now sits inside this

Since Machinery Regulation Annex III 1.1.9, protection of safety software against corruption is a
**safety** requirement, not an IT one. Two consequences for the lifecycle above:

- **Integrity of the delivered software is part of validation.** Version identification (item 7) is
  no longer just good practice; it is how you show the assessed version is the running one.
- **Interventions must leave a trace.** Downloads, online changes, forces and safety-parameter edits
  need to be recorded and reviewable. Design that in at item 3 — retrofitting an audit trail into a
  finished machine is far harder than enabling it at commissioning.

## What to hand over

The machine builder's technical file needs items 1–3, 5–7 and the residual assumptions. Give it to
them as a pack, not as answers to emails eighteen months later. The full handover list is in
[machinery-regulation](machinery-regulation.md) §8.

**Retention: the life of the machine, not the life of the project.** Twenty to thirty years is
normal for machinery, which outlives any laptop, any file share and most employees. Decide where
that lives once, as a company, rather than per project.

## Sources

- EN ISO 13849-1:2023 — safety-related parts of control systems, general principles for design
  (now carrying the validation requirements formerly in ISO 13849-2:2012)
- IEC 62061 — functional safety of safety-related control systems
- Machinery Regulation (EU) 2023/1230 Annex III — see [machinery-regulation](machinery-regulation.md)

**These are paid standards and are not quoted here.** The requirements above are described in
engineering terms from secondary sources; before certifying anything, work from the standard text
itself, and have a safety engineer — not this file — confirm the PL/SIL route for a given machine.

---

*Legal facts here were verified 2026-08-20. Dates, category lists, standards and national positions
move — re-verify against the official source before relying on one, and never quote a date from
memory. See the Freshness section of [eu-regulation-map](eu-regulation-map.md) for what is volatile
and where to check it. If you find something has changed, correct this file in place.*
