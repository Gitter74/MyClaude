# AI Act gate — run this before implementation, not after

> **Reference file, not a command.** Run this gate before building one specific AI-shaped feature,
> and record the decision. De codebase-brede sweep is `/Team-Compliance--audit ai`.

> **Requirement vs recommendation.** Only lines marked **[REQUIRED]** are the legal bar — failing
> one is non-compliance. **[WAY]** is a recognised way to satisfy a requirement, substitutable for
> another good one. **[OURS]** is a choice this organisation made, binding by decision, not by law.
> An unmarked line is **[WAY]**. Never quote an unmarked line to a customer, an auditor or a notified
> body as something the law demands.


Regulation (EU) 2024/1689. This is a **gate**, not a checklist to write up afterwards: the answer to
Q2 can be "this feature must not be built", and to Q3 "this feature cannot ship until a
conformity-assessment project completes". Discovering that after the sprint is expensive.

Complete it, record the decision in the triage table (§6), then implement. **The record is the
compliance artifact** — a decision nobody wrote down is a decision you cannot evidence.

## When the gate fires

Any feature described with any of these words, in a spec, a ticket, or a sales conversation:

> inference · prediction · forecast · anomaly detection · video analytics · image or person
> recognition · scoring · ranking · recommendation · classification · "self-learning" · "smart" ·
> ML · a model · an LLM · a third-party AI service

**Calling someone else's AI service counts.** The service is the AI system and your product becomes
its **deployer**, which carries its own obligations.

## Q1 — Is it an "AI system" (Art 3(1))?

An AI system infers, from input, how to generate outputs — predictions, content, recommendations,
decisions — that influence physical or virtual environments, with some degree of autonomy.

**Outside the definition** (Recital 12 and the Commission's Feb 2025 guidelines): basic data
processing, classical heuristics, deterministic rules written by people, simple statistical
prediction, mathematical optimisation, and plain data visualisation.

- **Not an AI system** → record the reasoning against Art 3(1) and Recital 12, and stop. That is a
  complete and valid outcome; most features land here.
- **Is an AI system** → Q2.

Voorbeeld (fictief, geen bevinding over een bestaand product): telemetry ingestion, charting,
threshold alerting, full-text search and video record/playback are all deterministic processing or
visualisation, so a product made only of those contains no AI system. The gate exists so that stays a
deliberate, documented position rather than something that quietly stops being true.

## Q2 — Prohibited practice (Art 5)? **HARD STOP**

If any of these is true, **the feature must not be built.** Penalty tier: €35M / 7% of global
turnover.

- ❌ Infers **emotions of people in the workplace** — stress, fatigue-as-emotion, attentiveness,
  engagement, frustration (Art 5(1)(f)). The medical/safety carve-out is narrow: treat it as a red
  line, not a loophole.
- ❌ **Biometric categorisation** inferring race, political opinions, trade-union membership,
  religious or philosophical beliefs, sex life, or sexual orientation (Art 5(1)(g)).
- ❌ **Real-time remote biometric identification** in publicly accessible spaces (Art 5(1)(h)) — not
  lawful for a private vendor.
- ❌ Building a **facial-recognition database** by scraping footage or images (Art 5(1)(e)).
- ❌ **Subliminal, manipulative or vulnerability-exploiting** techniques (Art 5(1)(a)–(b)).
- ❌ **Social scoring** of people leading to detrimental treatment (Art 5(1)(c)).

These have applied since **2 Feb 2025**. There is no transition left to rely on.

## Q3 — High-risk (Art 6)?

**Annex III — standalone use cases.** The ones that catch industrial and business software:

- **Annex III(1) Biometrics** — remote biometric identification, biometric categorisation, or emotion
  recognition that is not already prohibited. Almost certainly high-risk.
- **Annex III(4) Employment and worker management** — *the sleeper risk.* AI used to monitor or
  evaluate **people**: performance or behaviour monitoring, task allocation, promotion or termination
  decisions. An anomaly detector aimed at *operators* rather than *machines* lands here.
- **Annex III(2) Critical infrastructure** — AI as a safety component in managing utilities, water,
  gas, heat, electricity, or road traffic.

**Annex I — the regulated-product (machinery) route.** Art 6(1) plus the Machinery Regulation
(EU) 2023/1230, which applies from **20 Jan 2027**: an AI feature that is a **safety component of
machinery** is automatically high-risk and pulls the product into notified-body conformity
assessment. The Machinery Regulation specifically flags self-evolving / ML behaviour for the enhanced
procedure.

*Scope limiter:* purely **informative** analytics that advise a human and are not wired into a safety
function do not trigger this. "Our anomaly detector trips the machine's safety stop" does.

**If any box is ticked, the feature does not ship** until the full high-risk obligations are met —
risk management system, data governance, logging, human oversight, technical documentation,
conformity assessment, registration. Escalate to the AI Act owner. This is a project, not a sprint
task.

## Q4 — Transparency duties (Art 50)?

Applies from **2 Aug 2026**, to non-high-risk systems too. It was **not** deferred by the Digital
Omnibus.

- Generates or manipulates content → disclose that the output is AI-generated (machine-readable
  marking for synthetic media).
- Interacts directly with people (chatbot-shaped) → tell them they are talking to an AI.
- Emotion-recognition or biometric-categorisation system → inform the exposed persons.

## Q5 — Which hat are you wearing?

| Role | When | Carries |
|---|---|---|
| **Provider** | You develop the AI system, or put your name on one | The heavy obligations |
| **Deployer** | You use an AI system under your authority — including calling someone's API | Use per instructions, human oversight, inform affected people |

If AI is ever added to a product sold to customers: **the vendor is the provider and each customer is
a deployer.** Allocate those obligations contractually in advance, not after a customer's DPO asks.

**Art 4 (AI literacy)** starts applying the day the team first ships an AI feature or adopts an AI
tool — "support the development of AI literacy among staff". Cheap to satisfy, easy to forget.

## Standing product guardrails

Bake these into any analytics design so the gate is rarely the thing that catches a problem:

1. **Video analytics targets machines, scenes, safety zones and non-biometric events — never people's
   identity, emotions, or protected characteristics.**
2. **Facial recognition and biometric identification are not implemented and are off by default.**
   Beyond the AI Act, enabling them turns ordinary recorded video into GDPR Art 9 special-category
   data, which needs a separate lawful basis.
3. **Predictive and anomaly features stay advisory to a human and decoupled from machinery safety
   functions**, keeping them off the Art 6(1) machinery route.
4. **AI applied to telemetry must not be repurposed to monitor, evaluate or rank workers** — that
   flips it into Annex III(4) high-risk. Keep the subject a machine or an asset.

## Timeline

| Date | What applies |
|---|---|
| 2 Feb 2025 | Art 5 prohibitions; Art 4 AI-literacy obligation |
| 2 Aug 2025 | GPAI models, governance, most penalties |
| **2 Aug 2026** | **Art 50 transparency obligations** |
| 20 Jan 2027 | Machinery Regulation (EU) 2023/1230 applies |
| 2 Dec 2027 | Annex III standalone high-risk obligations |
| 2 Aug 2028 | Annex I embedded-product high-risk obligations (machinery route) |

The high-risk dates reflect the deferral in the Digital Omnibus on AI, Regulation (EU) 2026/1744,
in force 27 Jul 2026.

## 6. Record of triage decisions

Append one row per triaged feature to the product's own gate file — for this repo,
`compliance/ai-act-triage.md`.

| Date | Feature | Q1 AI system? | Q2 prohibited? | Q3 high-risk? | Q4 transparency? | Decision | Decided by |
|---|---|---|---|---|---|---|---|

A row reading "No — deterministic processing, no inference (Art 3(1) / Recital 12) → out of scope"
is a perfectly good outcome and takes two minutes. Not having the row is the problem.

**Owner actions:** assign a named owner for triage decisions, and decide in advance how the
provider/deployer split will be handled contractually if AI is ever added.

---

*Legal facts here were verified 2026-08-20. Dates, category lists, standards and national
positions move — re-verify against the official source before relying on one, and never quote a date
from memory. See the Freshness section of [eu-regulation-map](eu-regulation-map.md) for what is volatile and where to
check it. If you find something has changed, correct this file in place.*
