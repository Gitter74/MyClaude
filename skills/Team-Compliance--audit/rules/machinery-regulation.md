# Machinery Regulation (EU) 2023/1230 — for people who program machines

> **Reference file, not a command.** Read by `/Team-Compliance--audit plc`, and before quoting a price for safety
> logic or a retrofit. Safety-software process: [safety-software-lifecycle](safety-software-lifecycle.md).
> Network and controller hardening: [ot-security-baseline](ot-security-baseline.md).

> **Requirement vs recommendation.** Only lines marked **[REQUIRED]** are the legal bar — failing
> one is non-compliance. **[WAY]** is a recognised way to satisfy a requirement, substitutable for
> another good one. **[OURS]** is a choice this organisation made, binding by decision, not by law.
> An unmarked line is **[WAY]**. Never quote an unmarked line to a customer, an auditor or a notified
> body as something the law demands.


Applies from **20 Jan 2027**, replacing Machinery Directive 2006/42/EC. There is no transition
choice: from that date it is the Regulation.

Written for the position of a **controls house that programs machines it does not sell** — a
Schneider partner writing application and safety logic for machine builders and for factories. That
position looks like "we're just a subcontractor" and mostly is, right up to the three points where it
isn't. Those three are §2, §3 and §4.

**Two changes from the old Directive drive everything below:**

1. **A safety component can now be software.** Art 3's definition expressly covers physical *and*
   digital components, software included. Safety logic is no longer "code inside someone else's
   product" as a matter of law.
2. **Cybersecurity became an essential health and safety requirement.** Annex III adds protection
   against corruption of safety functions, accidental or malicious. Security is now a *safety*
   obligation, assessed with the machine.

## Trigger table

| If you… | Then |
|---|---|
| write application logic for a machine someone else places on the market | You are a supplier, not the manufacturer — but the machine builder cannot CE-mark without evidence **from you** (§1, §8) |
| write or modify **safety-rated** logic | Your work is part of the safety-related control system. It is a safety component in the Regulation's own terms (§1) |
| supply a **reusable** safety function block library, template or safety application as a product | You may be placing a safety component on the market in your own right — with your own CE marking, and a **notified body** (§1) |
| modify an existing machine so a new hazard appears or an existing risk increases | **You may become the manufacturer of the modified machine** (§2) |
| tie several machines into a line for a factory | Someone becomes the manufacturer of the **assembly** — usually the factory, usually without knowing (§3) |
| connect anything to a machine, or enable remote access | Annex III 1.1.9 applies: connections must not create a hazardous situation, and interventions must leave a trace (§4) |
| put machine learning anywhere near a safety function | Annex I Part A **and** AI Act high-risk. Notified body on both routes (§7) |
| ship a machine with digital elements to the EU market | The CRA applies **in parallel** — no automatic presumption either way (§6) |

## 1. Who is the manufacturer — answer this before anything else

Default for your work: **the machine builder places the machine on the market, so they are the
manufacturer** and carry the conformity assessment, technical file, DoC and CE marking. You are a
supplier of a component of their safety-related control system.

That does **not** make your obligations zero. It makes them contractual and evidential: they cannot
sign their DoC without evidence about your software, and if they cannot get it from you they either
stop or sign something they cannot support. See §8.

**Where the line moves — the distinction to get right:**

| What you deliver | Likely position |
|---|---|
| Application logic written for one customer's specific machine, delivered as part of that machine | Component supplied to the manufacturer. Their CE marking, your evidence |
| The same logic, but you also commission and hand over the whole machine under your name | You look like the manufacturer. Whose name is on it matters |
| A **reusable** safety library, template project or standard safety application supplied to multiple customers | This is the one to watch. Software ensuring a safety function, placed on the market separately, carries **its own** manufacturer obligations |

The Regulation lists **software ensuring safety functions** in **Annex I Part A** — the high-risk
categories requiring **notified-body conformity assessment**. Self-assessment is not available there.
So "we productised our safety blocks" is not a small commercial step; it changes the regulatory route.

**This is a legal judgement, not an engineering one.** Get it decided once, in writing, for your
standard delivery model — and re-decide it the day someone proposes selling a library.

## 2. Substantial modification — the retrofit trap (Art 18)

A change made **after** a machine is placed on the market, which the original manufacturer did not
foresee, and which either creates a new hazard or increases an existing risk such that new protective
measures or a change to the safety control system are needed, is a **substantial modification** —
and the person making it **becomes the manufacturer of the modified machine**.

The full package lands on them: risk assessment, conformity assessment, technical file, EU
Declaration of Conformity, CE marking, product liability.

**Why this is the finding that matters most for a controls house:** retrofits, upgrades, "can you add
a station", "can you make it run faster", and re-programming a safety function are exactly the work
you are asked to do, and the Regulation is explicit that modification can be **digital**, not just
physical. A software change alone can be a substantial modification.

Practical rules:

- **Decide and record, per job, whether the change is substantial** — before the work, not after.
  A one-page assessment referencing the original risk assessment is enough, and its absence is what
  makes the question unanswerable two years later.
- **A change inside the original manufacturer's foreseen envelope is not substantial.** Parameter
  changes, recipes, and modifications the OEM documented as intended are ordinary work. The trigger is
  new-hazard or increased-risk.
- **Say so in the quote.** If a job is a substantial modification, someone is becoming a
  manufacturer. If the customer expects that to be you, price it; if it should be them, tell them
  before you start.
- Non-professional users modifying their own machinery are exempt. That never applies to your work.

## 3. Assemblies of machinery — the factory customer's blind spot

Tie machines together so they function as an integrated whole and you have created an **assembly of
machinery**, which is itself machinery. Someone must CE-mark the assembly — the individual CE marks
on each machine do not cover the interactions between them, which is precisely where line-level
hazards live.

For a factory customer this is usually **their** obligation, and usually a surprise. You are the
party who can see it. Raising it early is both a liability shield and, honestly, a service: the
alternative is discovering it during an inspection or after an incident.

## 4. Annex III 1.1.9 — protection against corruption

The cybersecurity essential requirement. What it asks for, in build terms:

- **Hardware and software components affecting safety must resist accidental and intentional
  corruption.** Someone must not be able to alter a safety function by ordinary means.
- **Interventions must leave a trace.** The machine must record evidence of legitimate *and*
  illegitimate intervention on safety-relevant software or configuration. Practically: an audit trail
  of downloads, forces, online changes, mode switches and parameter edits, that a person can read
  afterwards and that a person cannot quietly erase.
- **Connections must not create a hazardous situation.** Anything wired or wireless — remote access,
  a plant network, a diagnostics link — must not be able to put the machine into an unsafe state.
- **Safety-relevant software and data must be identified and protected**, so the version that was
  assessed for conformity is the version that runs, and a change to it is visible.

Concrete controls, in the order they usually get skipped: controller protection level and password
set (not left at default) · application and download protection enabled · unused services and ports
off · project source archived and version-identified · forces and online changes logged and reviewed
· remote access brokered and time-boxed rather than standing · engineering workstation treated as a
trusted asset, not a laptop. Detail: [ot-security-baseline](ot-security-baseline.md).

Section 1.2.1 (safety and reliability of control systems) sits alongside 1.1.9 — a control system
that can be corrupted is not reliable, and the two are assessed together.

## 5. What this does to the safety file

Because software is now explicitly in scope, the machine builder's technical file must contain
evidence about **your** software, not just their hardware. That evidence is produced during
development or not at all — it cannot be reconstructed afterwards for a machine already running.
[safety-software-lifecycle](safety-software-lifecycle.md) covers what to produce and when.

## 6. The CRA applies in parallel — no automatic presumption

A machine with digital elements can be **both** a product with digital elements under the CRA and
machinery under 2023/1230, and both conformity procedures apply. Complying with the CRA's Annex I
"could facilitate" compliance with the machinery cybersecurity requirements, but it does **not**
automatically satisfy them: separate risk assessments, separate conformity documentation.

Relevant to what you buy rather than what you write: **PLCs, DCS, CNC and SCADA are CRA Annex III
Class I** — important products — and **Class II where intended for NIS2 essential entities**. That
is your controller vendor's obligation, not yours. Two consequences that are yours:

- Prefer controllers whose manufacturer can produce that conformity evidence, because your customer's
  machine builder will eventually ask for it.
- Component conformity does not travel upward. A CRA-compliant PLC does not make the machine
  compliant, and it says nothing about your application code.

Deadlines to hold together: **11 Sep 2026** CRA reporting · **20 Jan 2027** Machinery Regulation ·
**11 Dec 2027** CRA full conformity. See [eu-regulation-map](eu-regulation-map.md).

## 7. Machine learning near a safety function — the hard line

**Annex I Part A** includes safety components with fully or partially **self-evolving behaviour using
machine learning** ensuring safety functions. That means notified-body assessment under the Machinery
Regulation, **and** it is the Art 6(1) route to high-risk under the AI Act — obligations there apply
from **2 Aug 2028**.

Read together: a vision-guided pick that adapts its own behaviour and is wired into a safety function
is a high-risk AI system in a high-risk machine, with third-party assessment on both regimes. That is
a programme, not a feature.

**The design rule that keeps you out of it:** keep learned behaviour **advisory and outside the
safety function**. A model that suggests a grip point while a deterministic, assessed safety function
governs stopping, guarding and speed is an ordinary machine. The moment model output can influence
the safety function, both routes open. Run [ai-act-gate](ai-act-gate.md) before writing the code, not
after the demo.

## 8. The handover pack — what the machine builder needs from you

Assume they will ask, and that they will ask late. Produce as you go:

- [ ] **Safety functions implemented**, each with its required performance/integrity level and how
      the software contributes.
- [ ] **Safety software documentation** — specification, structure, and the verification and
      validation records ([safety-software-lifecycle](safety-software-lifecycle.md)).
- [ ] **Version identification**: which project version is installed, its checksum or equivalent, and
      where the archived source lives.
- [ ] **Configuration record**: controller protection settings, enabled services, network parameters,
      accounts.
- [ ] **Change log** for safety-relevant modifications, tied to the substantial-modification
      assessments in §2.
- [ ] **Residual risks and assumptions** you are relying on — guarding, external safety devices,
      network segmentation, physical access. What you assumed is what their risk assessment must
      confirm.
- [ ] **Instructions for safe modification**: what may be changed without re-assessment and what may
      not. This is the document that stops a customer's own maintenance team quietly performing a
      substantial modification.

## Evidence to keep on your side

Per project: the substantial-modification assessment, the safety software V&V records, the archived
project version, the configuration record, and the signed handover. Retention should match the
machine's life, not your project life — 20–30 years is realistic for machinery, and it outlives any
laptop, file share or employee.

## Sources and what still needs confirming

- Regulation (EU) 2023/1230 — [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2023/1230/oj/eng)
- CRA ↔ Machinery interplay — [ORC WG CRA FAQ](https://cra.orcwg.org/faq/official/faq_2-4-1/)
- CRA Annex III classification of IACS — [cyberresilienceact.eu](https://www.cyberresilienceact.eu/explained.html)

**Article and annex numbers above come from secondary sources, not from a read of the Official
Journal text** — EUR-Lex did not render for direct verification when this was written. The substance
is well corroborated; the numbering is not something to quote at a customer or a notified body
without checking the OJ text. Two points specifically warrant a lawyer before you rely on them
commercially: whether your standard delivery model puts safety software "on the market separately"
(§1), and where the substantial-modification line falls for your typical retrofit (§2).

---

*Legal facts here were verified 2026-08-20. Dates, category lists, standards and national
positions move — re-verify against the official source before relying on one, and never quote a date
from memory. See the Freshness section of [eu-regulation-map](eu-regulation-map.md) for what is volatile and where to
check it. If you find something has changed, correct this file in place.*
