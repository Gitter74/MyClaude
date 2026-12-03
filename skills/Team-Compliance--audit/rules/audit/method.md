
# Compliance audit — interview, then scan, then rank the gaps

Produces two durable artifacts:

| File | What it is |
|---|---|
| `compliance/audit/profile.md` | The product's compliance profile — the interview answers and the applicability decision derived from them. Re-used on every later run |
| `compliance/audit/gap-report-<YYYY-MM-DD>.md` | Findings, each with evidence, priority, effort, owner, and the rule file that says how to fix it |

Run the five phases in order. **Do not fix anything during the audit** — a finding whose fix is
half-applied is neither a finding nor a fix. Offer the fixes at the end.

## Scope — the argument to `/Team-Compliance--audit`

The skill's argument is a scoped entry point into this method. Every scope runs these phases; it
decides which interview sections and which check domains.

| Invocation | Interview | Scan domains |
|---|---|---|
| `/Team-Compliance--audit` | Tier 1, plus branches that fire | All applicable |
| `/Team-Compliance--audit triage` | Tier 1 only | **None** — stops after Phase 2, writing only the profile |
| `/Team-Compliance--audit gdpr` | A, D, E | 5, 7, and the retention/erasure parts of 4 |
| `/Team-Compliance--audit cra` | A, B, I | 1–4, 6, 8, 9, 10 |
| `/Team-Compliance--audit cra security` | A5, B2 | 1–4, 6, 7 — code-level Annex I Part I |
| `/Team-Compliance--audit cra build` | I | 8, 9 — pipeline, SBOM, scanning, signing, disclosure |
| `/Team-Compliance--audit cra docs` | I4 | 10 — what must exist and what must ship |
| `/Team-Compliance--audit cameras` | A, D, F | 11, plus 5 |
| `/Team-Compliance--audit ai` | G | 12 |
| `/Team-Compliance--audit web` | H | 13 |
| `/Team-Compliance--audit quick` | Tier 1, no follow-ups | High-priority checks only, one pass |

**One profile, many audits.** Every command reads and writes the same
`compliance/audit/profile.md`. A scoped run fills in the sections it needs and leaves the rest; the
next command picks up what is already there. So the cheap sequence is `/Team-Compliance--audit triage` once, then
whichever scoped audits the matrix says are in scope — no question is ever asked twice.

Each scoped run writes its **own dated report**. Do not merge a scoped report into a full one; two
reports with honest scopes beat one that silently mixes a deep GDPR pass with a glance at the build.

A scoped run still writes to `compliance/audit/`, but it **must** state its scope in the report
header and list every domain it did not look at under "Not covered". A narrow report that reads like
a full one is how a gap gets believed to be absent.

A scoped run also **reuses an existing `profile.md` without re-interviewing** where the profile
already answers its questions. If no profile exists, ask that scope's Tier 1 questions only — do not
run the full interview for a camera-only check.

The rules themselves live in the rule files beside this one; this file decides *which* apply and *whether the code
does them*. Read the relevant rule file before judging a check, and cite it in the finding rather
than restating the rule.

[eu-regulation-map](../eu-regulation-map.md) · [gdpr-personal-data](../gdpr-personal-data.md) · [secure-by-default-product](../secure-by-default-product.md) ·
[cra-vulnerability-handling](../cra-vulnerability-handling.md) · [cra-conformity-documentation](../cra-conformity-documentation.md) · [ai-act-gate](../ai-act-gate.md) ·
[video-and-camera-rules](../video-and-camera-rules.md) · [cookies-and-tracking](../cookies-and-tracking.md)

---

## Phase 0 — Recon before you ask anything

**Never ask what the repository can tell you.** An interview that opens by asking whether the product
has user accounts, when `UserController.cs` is sitting there, burns the user's patience on question 1
and makes them distrust the rest.

Spend a few minutes reading first, then use the interview to **confirm and fill gaps**. Collect:

- **Stack and shape** — languages, frameworks, whether there is a server, a desktop app, a web
  frontend, a mobile app, an installer project.
- **Existing compliance artifacts** — `compliance/`, `SECURITY.md`, `.well-known` routes, privacy
  policy, DPA, any `openspec/` change on the subject. If a previous `profile.md` exists, read it.
- **Delivery** — CI config, installer projects, release triggers, publish targets, app-store manifests.
- **Auth and data** — user/account entities, password handling, session tokens, roles.
- **Personal-data shapes** — entity fields that look like PII, media storage paths, log sinks.
- **Outbound calls** — HTTP clients, SDKs, analytics, crash reporters, cloud endpoints.
- **Anything camera-, audio-, ML- or LLM-shaped.**

**Phase 0 ends in a draft profile, not a paragraph.** Fill in every field of `profile.md` the code
supports, each marked *derived* with the file that shows it, and leave only the genuinely unknowable
fields blank. Show that table **before** the first question. What the user corrects is worth more
than what they would have answered, and the blanks that remain are your question list — if that list
is longer than four items, you stopped scanning too early.

If the repo has a `CLAUDE.md` topic tree or equivalent, read the security/data topics first — that is
usually the fastest route to the non-obvious parts.

### Re-verify the volatile facts before using them

The rule files carry a verification date. **Any date, threshold or category list that will decide
a finding's priority gets re-checked against the official source at the start of the audit**, not
recalled from the file and not recalled from training — a model's own memory of a deadline is
typically *older* than the file it is reading.

Search for the current position on, at minimum: the CRA application dates and the Commission
implementing act on important/critical categories; the AI Act application dates (amended once
already); and any national-law point the profile turns out to need. [eu-regulation-map](../eu-regulation-map.md) lists what
is volatile and where each authority publishes.

Put the verification date next to any date used in the report. Where you could not verify one, mark
the finding that depends on it **Unverified** and say which fact is missing — a stale deadline
produces a confidently wrong critical path, which is worse than an admitted gap.

## Phase 1 — Interview

Full question bank, with the branch conditions, tiers and ready-made option sets:
**`interview.md`**. Rules for running it:

- **Open with what you already know, before any question.** Put the Phase 0 conclusions in a compact
  table — shape, auth, personal-data fields, outbound calls, storage, cameras, AI, pipeline — and ask
  the user to correct what is wrong. A correction costs them one line; a blind question costs them a
  whole train of thought. Most of the interview should die here.
- **One batch is the default.** A single `AskUserQuestion` call, **at most four questions**, holding
  only what the codebase physically cannot contain: market and commercial status, who the users are,
  the Annex III security function, whether support can reach customer data, non-EEA processing, the
  promised support period. A second batch **only** when an answer opens a branch that was not visible
  in the code (there turn out to be cameras, an AI service, a mobile companion) — never to collect
  detail that merely colours the report.
- **Ask Tier 1 only, unless something forces more.** Everything beyond it is severity and colour —
  ask it only where Phase 0 could not establish it *and* the answer would change a verdict. A short
  audit that gets finished beats a thorough one abandoned at batch six.
- Use `multiSelect` where answers are not exclusive. Pre-select the option the evidence points at and
  say what pointed there; where you genuinely do not know, do not pre-load a recommendation.
- **Tell the user, in the first batch, that every question takes a typed answer.** The tool always
  offers "Other" with free text, on multi-select too. If a typed answer does not fit your option set,
  the option set was wrong: record what they said verbatim.
- **Ask open questions in prose**, not as multiple choice: "describe the product in two sentences",
  "which cloud services does it call, and what does it send them". Multiple choice on an open question
  produces a wrong answer that then poisons the profile.
- **Pre-fill from Phase 0 and ask for confirmation**: "I can see X in the code — is that right, and is
  it enabled in a customer deployment?" Deployment reality is the part the code cannot tell you.
- **Branch.** Sections F (cameras), G (AI), H (web/telemetry) and J (mobile) are skipped entirely
  unless a trigger fired. Do not ask about camera retention in a product with no camera.
- **Follow the thread.** If they mention a subcontractor, a partner portal, an offshore support desk
  or a "we sometimes take a database copy to debug it", stop and drill in. That last one is a
  processor relationship nobody has papered, and it never comes out of a fixed question list.
- **Stop when the answer stops changing the outcome.** The point is applicability, not a survey.
  One batch is normal, two is the exception, three means you are surveying — go back to the code.

**The answers that change the most downstream, so get them right:**

1. **Is a product supplied to customers, or is it a service you operate?** Decides whether the CRA
   applies at all.
2. **Does the vendor ever touch customer personal data?** Decides processor vs producer, and whether a
   DPA is mandatory.
3. **What is the network position of the deployment?** Decides how severe every auth and listener
   finding is. The same missing rate limit is High on an internet-facing box and Medium on an
   air-gapped one.
4. **Are there cameras or people-facing analytics?** Pulls in a whole national-law and AI-Act layer.
5. **Who are the data subjects — staff, customers, the public, minors?** Decides DPIA and special
   categories.

## Phase 2 — Write the profile and the applicability decision

Write `compliance/audit/profile.md` (template: `report-template.md` §1). It contains:

- The product description, delivery model, deployment model, and market.
- Every answer, grouped by section.
- **The applicability matrix**: for each regulation, In scope / Out of scope / Conditional, with the
  one-line reason and the answer it came from.
- **The role determination**: controller / processor / producer, and what would change it.
- **The CRA class** (default / important / critical) with the reasoning, if the CRA applies.
- **Open questions the user could not answer** — these are findings in their own right. "Nobody knows
  whether support staff can reach customer data" is a High finding, not a blank field.

Show the matrix to the user and get confirmation before scanning. A wrong applicability decision
makes every finding below it wrong, and it is cheap to correct here.

## Phase 3 — Scan for evidence

Check catalogue, organised by domain, with the concrete greps and what a hit or a miss means:
**`code-checks.md`**. Run only the domains the profile marked applicable.

Non-negotiable rules for this phase:

- **Every verdict needs evidence.** A finding cites `file.cs:123`, a CI config line, a build log, or
  an explicit "grep-verified, no hits, pattern `X`, scanned `Y`". A verdict with no evidence is an
  opinion.
- **Never mark something Met because it is plausible.** If you could not verify it, the status is
  **Unverified** and it appears in the report as such, with what would settle it. Unverified is an
  honest and useful outcome; a wrong Met is the one that gets someone in trouble.
- **A feature existing is not a feature working.** A retention setting with no background job that
  reads it is a Gap. A `[JsonIgnore]` from the wrong library is inert. Check the wiring, not the
  declaration.
- **Check both directions on anything that has two write paths.** A field protected on the upload
  path and unprotected on the generic CRUD path is unprotected.
- **Read the deployment, not just the code.** Installer scripts, firewall rules, service accounts, ACLs
  and seeded data decide what a customer actually runs.
- **Confirm negatives before reporting them.** "There is no brute-force protection" means you grepped
  for lockout, throttle, rate-limit, attempt counters and the auth path, and found none — say which.

Timebox it. A first pass covering every applicable domain shallowly beats one domain audited to
exhaustion, because the priority ranking is the deliverable and you cannot rank what you did not look
at.

## Phase 4 — Rank and report

Write `compliance/audit/gap-report-<date>.md` from `report-template.md` §2.

### Before assigning any priority — is it actually a requirement?

**A finding may only be raised against a requirement.** The layers are **[REQUIRED]** (the legal
bar), **[WAY]** (a recognised way to meet it) and **[OURS]** (this organisation's choice). Falling
short of a **[WAY]** or an **[OURS]** is **not non-compliance** and must not be reported as a gap.

Few lines in the rule files carry an explicit **[REQUIRED]** marker, so do not rely on the markers
alone. The requirement layer is, in this order:

1. A row of [minimum-checklist](../minimum-checklist.md) — it declares itself the [REQUIRED] layer
   for the CRA and the GDPR, and wins where a rule file disagrees.
2. A line explicitly marked **[REQUIRED]** in a rule file.
3. For what the checklist does not cover (AI Act, cameras, ePrivacy, Machinery Regulation): a line
   that names the clause it implements (article, annex, paragraph). A line without a named clause is
   [WAY] — the boilerplate at the top of each rule file says the same.

For each candidate finding, answer in this order:

1. **Which clause does it breach?** Name it. If you cannot name one, it is not a compliance finding.
2. **Does the clause allow another route?** Several are outcome-based — (e) says *"such as by
   encrypting … and by using other technical means"*, (c) says *"where applicable"*. If the product
   took a different route and **documented it**, the requirement is met. A different implementation
   from the one this rule file suggests is not a gap.
3. **Is there a compensating control, and is it written down?** An accepted risk with a stated
   compensating control is a compliant position. The same risk undocumented is a finding — the defect
   is the silence, not the design.

Anything that survives all three is a finding. Anything that does not, and is still worth saying,
goes in a separate **Recommendations** section, clearly outside the compliance findings, and never
carries a High/Medium/Low compliance priority.

**Two failure modes, and the first is worse.** Reporting a recommendation as non-compliance inflates
the apparent cost of compliance and gets the whole report discounted once someone checks one item.
Missing a real breach is the other. Both come from the same root: not naming the clause.

### Priority model

Assign by consequence, not by how hard it is to fix.

| Priority | Criteria — any one qualifies |
|---|---|
| **High** | Unlawful processing happening today (no basis, prohibited data, prohibited AI practice) · an exploitable defect reachable in the real deployment model · a data-subject right the controller is legally obliged to serve and cannot (access, erasure) · an obligation with a **hard deadline whose remedy has lead time** (certificate purchase, identity validation, external registration, legal review) · an essential requirement that blocks signing the Declaration of Conformity · no named owner or route for incident reporting |
| **Medium** | An unmet obligation with no current exploit path and no near deadline · shipped user documentation (Annex II) incomplete · retention or minimisation gaps that increase exposure but are bounded · a right that is unimplemented but rarely exercised (restriction of processing) · a limb of a requirement missed while the main limb is met |
| **Low** | Substance is met but the artifact is missing or thin — architecture overview for an assessor, screenshots, harmonised-standards list, a testing cadence · hardening beyond what the requirement asks |
| **Optional** | Only required if you elect it — SBOM published to users, a security-only patch line where the single stream is justified, features your profile does not trigger. List them so the choice is visible, and mark the choice, not the gap |

**Two modifiers that change the ordering more than the base priority does:**

- **Lead time.** A €400 certificate whose identity validation takes up to 20 business days outranks a
  fortnight of code, because the code can start any Monday and the certificate cannot. Sort High
  findings by *when work must start*, not by severity.
- **Blocking chains.** Say what each finding blocks. "Cannot sign the DoC" and "blocks the Annex II
  DoC URL" turn a list into a critical path.

### Every finding carries

`ID` · `Title` · `Priority` · `Requirement` (the exact clause, e.g. CRA Annex I Part II(7), GDPR
Art 17) · `Status` (Gap / Partial / Unverified) · `Evidence` (file:line or the grep that found
nothing) · `Impact` (what actually goes wrong, in one sentence — not a restatement of the clause) ·
`Fix` (two or three lines, concrete) · `Effort` (S / M / L) · `Type` (**Engineering** or **Owner
action**) · `Blocks` · `See` (the rule file covering the how).

**Separate Engineering from Owner action in the summary.** They have different lead times and
different people, and mixing them produces a list nobody owns. Owner actions are typically: buying a
certificate, naming an incident owner, registering with an authority, deciding the support period,
signing the DoC, legal review, executing a DPA.

### Also report what is Met

A short "verified present" list is what makes the gap list credible, and it is what a customer's DPO
or an auditor actually asks for. Keep it to one line per control with its evidence.

## Phase 5 — Hand over

1. Present the summary in chat: counts by priority, the critical path, and the three things to start
   this week.
2. Offer, and do not do unprompted:
   - fixing specific findings (start with the High engineering ones);
   - creating an OpenSpec change or tickets from the report;
   - updating the project's own `compliance/` documents with what the scan verified;
   - publishing the report as an artifact for sharing with a DPO, auditor or customer.
3. Say plainly what the audit did **not** cover — domains skipped, code not read, anything Unverified.

## Re-running

If `compliance/audit/profile.md` exists:

1. Read it and show the user a summary of the recorded profile.
2. Ask what has changed since its date — new features, new integrations, a new market, a new delivery
   model — instead of re-running the whole interview. Re-ask a section only when a trigger changed.
3. Re-run the scan in full. Code moves; the profile usually does not.
4. Produce a **new dated report**, and open it with a diff against the previous one: what closed, what
   regressed, what is new. Do not overwrite the old report — the sequence is the evidence that the
   process runs.

## Standing rules

- **Not legal advice.** State it once in the report. The audit finds engineering gaps and names the
  obligations they map to; a lawyer decides the rest.
- **Honesty over comfort.** A report that marks everything green is worthless. This repo's own Annex I
  assessment downgraded three rows on a second read; that is what a real one looks like.
- **Never invent a citation.** If unsure whether a clause says what you think, say so and mark the
  finding Unverified rather than inventing an article number.
- **Do not report a gap the profile made inapplicable.** A camera finding in a product with no camera
  is noise, and noise is what makes the next report get skimmed.
