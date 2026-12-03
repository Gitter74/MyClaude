# Machine-project audit — method

Driven by `/Team-Compliance--audit plc`. Structurally different from the software-product audit in
[../audit/method.md](../audit/method.md), in three ways that matter:

| | Software product | Machine project |
|---|---|---|
| Audit unit | A codebase | **One machine or line**, per project |
| Evidence | Code scan | **Documents and configuration** — there is usually nothing to grep |
| Question it answers | Are we compliant as a manufacturer? | **Who is the manufacturer, and can they prove it?** |

**Be honest about the evidence base.** Schneider projects live in EcoStruxure tooling, often outside
git, frequently only on an engineering laptop. A report that implies code was inspected when it was
not is worse than one that says plainly it is interview-based. Mark every finding with how it was
established: **Seen** (an artefact was produced and read), **Stated** (someone said so), or
**Missing**.

**A finding may only be raised against a [REQUIRED] line**, same as the software audit — see
[../audit/method.md](../audit/method.md), "is it actually a requirement?". This matters more here,
not less: much of `ot-security-baseline.md` is IEC 62443 practice, and **IEC 62443 alignment is not
itself a legal obligation** — it is what machine builders increasingly ask for contractually. Report
those as recommendations unless a clause of the Machinery Regulation or the CRA is actually engaged.

Rules: [machinery-regulation](../machinery-regulation.md) ·
[safety-software-lifecycle](../safety-software-lifecycle.md) ·
[ot-security-baseline](../ot-security-baseline.md) · [ai-act-gate](../ai-act-gate.md)

Output: `compliance/audit/machines/<project>/audit-<YYYY-MM-DD>.md`. One folder per machine, because
findings, evidence and retention all follow the machine, not the year.

---

## Phase 0 — What is this machine, and what did we do to it?

Ask up front, in prose. Everything downstream depends on it:

1. **What is the machine, and who is the customer** — a machine builder who sells it on, or a factory
   that will operate it?
2. **What did we deliver** — new application logic, a retrofit to an existing machine, a line
   integration, a commissioning, a modification to someone else's program?
3. **Is there safety-rated logic in our scope?** If yes, which safety functions.
4. **Was the machine already in service** when we touched it?
5. **What platform and tooling** — controller family, safety controller, tool version.

Question 4 is the one people answer casually and shouldn't: it decides whether
[machinery-regulation](../machinery-regulation.md) §2 applies at all.

## Phase 1 — Determine the roles

Before any checklist, settle in writing:

- **Who placed (or will place) this machine on the market?**
- **Are we a component supplier, or did our work make us the manufacturer?** Run §1 and §2 of
  [machinery-regulation](../machinery-regulation.md).
- **If it is a line for a factory: does an assembly of machinery exist, and does the customer know
  they are the manufacturer of it?** (§3)

Record the reasoning, not just the answer. Everything else in the report is conditional on this, and
in two years the reasoning is what someone will need.

**If the answer is "we may have become the manufacturer", stop and say so immediately.** Do not
bury it in a report. That finding changes commercial exposure and needs a person, not a document.

## Phase 2 — Safety software evidence

Only if safety logic is in scope. Work through
[safety-software-lifecycle](../safety-software-lifecycle.md) and mark each Seen / Stated / Missing:

- [ ] Safety requirements specification exists, per safety function, with PL_r or SIL
- [ ] Safety logic is written in **LD or FBD** — if Structured Text, is the SRESW decision recorded?
- [ ] Safety and standard code separable on inspection
- [ ] Coding guidelines exist and were applied
- [ ] Verification (review) records, signed and dated
- [ ] Validation records, including fault injection where required
- [ ] **No forces left in the delivered project** — and evidence that this was checked
- [ ] Delivered version identified (project version, checksum, firmware) and archived
- [ ] Archived project matches what is running on the machine
- [ ] Modification record since handover

The two that fail most often, and are cheapest to fix going forward: **the SRS** and **the archive
matching what runs**.

## Phase 3 — Cyber and network evidence

From [ot-security-baseline](../ot-security-baseline.md):

- [ ] Zones and conduits designed and documented; no flat plant network
- [ ] Controller protection level set, password not default and not shared across machines
- [ ] Application/download protection enabled
- [ ] Unused services and ports disabled
- [ ] Vendor hardening guide applied, version recorded
- [ ] Safety-relevant interventions logged (Machinery Regulation Annex III 1.1.9)
- [ ] Remote access brokered, time-boxed, MFA, named accounts, logged
- [ ] Project archive off the engineering laptop, versioned, restore tested
- [ ] Firmware versions recorded and checked against vendor advisories

## Phase 4 — AI check

One question: **does anything in this machine learn, adapt, or infer?** Vision-guided picking,
adaptive tuning, anomaly detection, a model of any kind.

If yes → [ai-act-gate](../ai-act-gate.md), and specifically whether the behaviour can influence a
safety function. That combination is Machinery Regulation Annex I Part A **and** AI Act high-risk,
both requiring a notified body. It is a programme, not a feature, and finding it late is expensive.

If no → record it as a checked negative. An undocumented "no AI" is indistinguishable from an
unasked question.

## Phase 5 — Handover pack

Against [machinery-regulation](../machinery-regulation.md) §8: was the pack produced, and does the
customer actually have it? A pack that exists on your file share and never reached the machine
builder has not discharged anything.

## Phase 6 — Report

Same priority model as the software audit — High / Medium / Low / Optional, assigned by consequence,
with Engineering separated from Owner action. Two additions specific to machine work:

- **Every finding carries its evidence basis**: Seen / Stated / Missing.
- **Flag anything that is a live liability question**, not just a documentation gap. "We may be the
  manufacturer of this machine" and "safety logic was changed during remote support without an
  assessment" belong at the top regardless of how tidy the rest is.

Close with what was not covered — and be specific: which artefacts you could not see, which parts of
the machine were out of scope, and what would settle each open item.

## Re-running

Re-audit a machine when it is modified, not on a calendar. The modification is the trigger, and the
previous report is the baseline the new one diffs against.
