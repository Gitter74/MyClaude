# EU compliance triage — which rules apply to this software?

> **Requirement vs recommendation.** Only lines marked **[REQUIRED]** are the legal bar — failing
> one is non-compliance. **[WAY]** is a recognised way to satisfy a requirement, substitutable for
> another good one. **[OURS]** is a choice this organisation made, binding by decision, not by law.
> An unmarked line is **[WAY]**. Never quote an unmarked line to a customer, an auditor or a notified
> body as something the law demands.

Answer the conditions below, then read the rule file each one points at. Every rule in this set
is written in one shape: **if the product contains X, then Y is required.**

**For a full audit of an existing product — interview, applicability decision, code scan, prioritised
gap report — run `/Team-Compliance--audit` instead.** This file is the quick lookup: which rules apply, and
where the detail lives.

Not legal advice. It is engineering guidance dense enough to build against, and to tell you when a
lawyer is actually needed.

## Step 0 — Which kind of work is this?

Ask this before anything else. The two branches have different regulations, different audits and
different evidence, and getting it wrong wastes the whole exercise.

| | **A product we place on the market** | **A machine we program for someone else** |
|---|---|---|
| Examples | A product you ship: installer, server, web app, mobile app | PLC and safety logic for a machine builder or factory |
| Primary regimes | CRA, GDPR, ePrivacy, AI Act | **Machinery Regulation 2023/1230**, ISO 13849 / IEC 62061, IEC 62443 |
| Who is the manufacturer | Us | Usually the machine builder — [with three exceptions](machinery-regulation.md) |
| Audit | `/Team-Compliance--audit` | `/Team-Compliance--audit plc` |
| Rules | Step 1 below | [machinery-regulation](machinery-regulation.md) · [safety-software-lifecycle](safety-software-lifecycle.md) · [ot-security-baseline](ot-security-baseline.md) |

Both can be true at once — a product that ships to machine builders is still a product. Run the
branch that matches the artefact in front of you, not the company.

## Step 1 — Product-level triage (once per product, re-run on major change)

| Condition | Regulation | Consequence | Skill |
|---|---|---|---|
| You **sell or supply software** (installer, container, APK, licensed binary, firmware) to customers in the EU, in the course of a commercial activity | **Cyber Resilience Act** (EU) 2024/2847 | You are a **manufacturer**: secure-by-default, vulnerability handling, technical file, CE marking, incident reporting | [cra-conformity-documentation](cra-conformity-documentation.md) |
| You only operate a **service** the customer connects to (pure SaaS, no shipped artifact) | CRA generally **out** (NIS2 may be in) | Still GDPR; still secure-by-default as good practice | — |
| The software **stores or processes data about identifiable people** — usernames, e-mails, IPs, device IDs, video of people, telemetry attributable to an operator | **GDPR** (EU) 2016/679 | Someone is a controller. Usually your **customer**; you are the "producer" (Recital 78) unless you touch their data | [gdpr-personal-data](gdpr-personal-data.md) |
| **You** (the vendor) can reach customer personal data — remote support, crash reports with PII, hosted telemetry | GDPR Art 28 | You are a **processor**. A signed DPA is mandatory *before* first access | [gdpr-personal-data](gdpr-personal-data.md) |
| The product has a **web UI or website** that stores anything on the user's device | **ePrivacy** 2002/58/EC Art 5(3) + GDPR | Prior opt-in consent for anything not strictly necessary | [cookies-and-tracking](cookies-and-tracking.md) |
| The product **views, records or analyses video or audio of people** | GDPR + national camera/workplace law | Legal basis, signage, declaration, retention ceiling, DPIA | [video-and-camera-rules](video-and-camera-rules.md) |
| The product contains **inference, prediction, anomaly detection, scoring, ML, or calls a third-party AI service** | **AI Act** (EU) 2024/1689 | Mandatory triage before implementation; some practices are banned outright | [ai-act-gate](ai-act-gate.md) |
| None of the above, and it never leaves your own machine | — | Nothing here applies | — |

Two CRA scope arguments that get raised and are both wrong:

- *"It is on-premise, we do not host it."* Irrelevant — and backwards. The SaaS carve-out exists for
  *services*. Shipping an installer is precisely what the CRA governs.
- *"Every customer runs their own copy."* Placing a product on the market triggers the regulation,
  not operating it. For on-prem software, **every version supplied to a customer is a placing on the
  market**.

## Step 2 — Feature-level triage (per feature, before implementation)

| If the feature adds… | Then read |
|---|---|
| a user account, login, password, role or permission | [secure-by-default-product](secure-by-default-product.md) + [gdpr-personal-data](gdpr-personal-data.md) |
| a new personal-data field on any record | [gdpr-personal-data](gdpr-personal-data.md) — a field with no written purpose does not ship |
| any cryptographic key, secret, token or API credential | [secure-by-default-product](secure-by-default-product.md) |
| a network listener, port, or externally reachable endpoint | [secure-by-default-product](secure-by-default-product.md) |
| storage of anything on disk that outlives a session | [gdpr-personal-data](gdpr-personal-data.md) (retention) + [secure-by-default-product](secure-by-default-product.md) (encryption at rest) |
| a log line, audit event, or crash report | [secure-by-default-product](secure-by-default-product.md) (logging is a sensitive-data sink) |
| a third-party dependency, SDK or vendor binary | [cra-vulnerability-handling](cra-vulnerability-handling.md) — due diligence on third-party components is a CRA Art 13(5) obligation |
| an update, upgrade or auto-update path | [cra-vulnerability-handling](cra-vulnerability-handling.md) |
| a camera, microphone, or screen recording | [video-and-camera-rules](video-and-camera-rules.md) |
| analytics, usage telemetry, or a tracking pixel | [cookies-and-tracking](cookies-and-tracking.md) |
| anything described as smart, self-learning, predictive, or AI | [ai-act-gate](ai-act-gate.md) — **gate before implementation, not after** |
| an export, backup or data-transfer feature | [gdpr-personal-data](gdpr-personal-data.md) (Art 20 portability, secure transfer) |

## Step 3 — Deadlines that decide priority

| Date | What becomes binding |
|---|---|
| now | GDPR; ePrivacy consent; AI Act Art 5 prohibited practices (since 2 Feb 2025) |
| **2 Aug 2026** | AI Act Art 50 transparency duties |
| **11 Sep 2026** | **CRA Art 14/16 reporting operational** — 24h/72h cascade to ENISA + national CSIRT. Applies to the **whole installed base**, including versions shipped years ago |
| **11 Dec 2027** | **CRA full conformity** — Annex I essential requirements, Annex VII technical file, signed EU DoC, CE marking, published support period |
| 2 Dec 2027 | AI Act Annex III standalone high-risk obligations (deferred by the 2026 Digital Omnibus, Reg. (EU) 2026/1744) |
| 2 Aug 2028 | AI Act Annex I embedded high-risk obligations (machinery route) |

Penalty ceilings, for calibration: CRA €15M / 2.5% of global turnover; GDPR €20M / 4%; AI Act
prohibited practices €35M / 7%.

## Step 4 — The three artifacts every product needs, whatever it does

1. **A data inventory** — every store, every personal-data field, its purpose, its retention.
   Without it you cannot answer a DPO, a DPIA, or an Art 30 record.
2. **A risk assessment mapped to CRA Annex I** — each requirement (a)–(m) → control, gap, or
   accepted risk, marked honestly. This is the spine of the technical file.
3. **A vulnerability-handling process** — SBOM, dependency gates, disclosure policy, advisory
   route, reporting runbook with a named owner.

Everything else in these rule files feeds one of those three.

## Worked example in this repo

A project's own set lives in its `compliance/` folder (see its `compliance/README.md`): classification memo,
Annex I assessment, Annex VII index, data inventory, DPIA helper, incident runbook, camera guide,
AI triage gate. Read them for the shape of a filled-in answer — including the rows marked **Gap**,
which is what an honest one looks like.

## Freshness — what in these rule files goes stale, and how to check it

**Legal facts in these rule files were verified on 2026-08-20.** They are a snapshot, and two things
are true about any model reading them:

1. Its training has a cutoff, so its own recollection of a date may be *older* than these files.
2. These files do not update themselves, so they will eventually be *older* than reality.

The split that keeps this usable: **the structure is durable, the facts are not.** Which conditions
trigger which obligations, and how to implement a control, change on the scale of years. Dates,
thresholds, category lists and national positions change on the scale of months — the AI Act's
high-risk dates already moved once, after these rules were written the first time.

**Re-verify before relying on any of these. Never quote one from memory.**

| Volatile | Why it moves | Authoritative source |
|---|---|---|
| CRA important/critical category lists | The Commission implementing act is the authority at the time of signing, not the Annex III text you read last year | https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act |
| CRA harmonised standards | CEN/CENELEC work was still in progress; the technical file must list what was applied | Commission standardisation request, CEN/CENELEC |
| ENISA single reporting platform — URL, registration, process | Operational from 11 Sep 2026; ENISA asked manufacturers not to pre-register | ENISA CRA pages; national CSIRT (Belgium: https://ccb.belgium.be) |
| AI Act application dates | Amended by the Digital Omnibus on AI, Reg. (EU) 2026/1744; further amendment is possible | https://eur-lex.europa.eu (consolidated text of 2024/1689) |
| AI Act "AI system" definition guidance | Commission guidelines interpret Art 3(1) and Recital 12 | Commission AI Act guidelines |
| Analytics-consent and cookie positions | National DPA practice diverges and shifts; the ePrivacy Regulation is still pending | EDPB guidelines; your national DPA |
| Adequacy decisions and transfer mechanisms | Adequacy has been struck down before and is litigated again | https://commission.europa.eu adequacy decisions page |
| National camera, workplace and works-council law | Purely national, and none of it is harmonised | The national DPA and national labour law |
| KDF parameters, cipher choices | Guidance strengthens over time | OWASP, national cyber agencies |

**Practical rule when a date or threshold decides something:** search the official source before
stating it, and put the verification date next to the fact. If you cannot verify, say the fact is
unverified rather than asserting it — an invented article number or a stale deadline is worse than an
acknowledged gap. `/Team-Compliance--audit` does this automatically in its Phase 0.

**When you do verify something and it has moved, report it — do not edit this skill yourself.**
Tell the user which sentence is outdated, what the current position is, and the official source with
its verification date. Change the file only after the user agrees (see `Rules/Werkafspraken.md` in
the repo root: propose the text first, change it after confirmation). When it is changed, correct the
sentence in place and update the stamp — do not leave the wrong version standing with a note under
it.

## House rules for all of these

- **Mark status honestly: Met / Partial / Gap.** A document claiming conformity the code does not
  have is worse than no document — it is evidence you knew and shipped anyway.
- **Assess sub-clauses, not headings.** Re-reading Annex I line by line found six missed limbs in
  this repo's own first draft: reset-to-original-state, update notification, corruption reporting,
  DoS mitigation, logging opt-out, and security/feature update separation.
- **One fact, one file.** Cross-link, never restate — two copies drift, and then someone has to
  adjudicate which is true.
- **A document that must reach someone is not done when written.** A technical file nobody can
  produce, a DPA nobody signed, a runbook nobody can find at 02:00 — none of those is compliance.
- **Verification beats recollection.** Every claim in these files should be checkable by grep,
  a build log, or a screenshot. "We think it does that" is a gap, not a control.
