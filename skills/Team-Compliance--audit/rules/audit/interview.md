# Interview question bank

One batch of at most four for `AskUserQuestion`; prose questions asked directly in chat. Derive every
answer you can from Phase 0 and put it in the draft profile — the user corrects a table instead of
answering a survey. **This file is what you may ask, not what you should ask.**

## Every question accepts a typed answer

`AskUserQuestion` always adds an **"Other"** choice that takes free text, on single- and multi-select
alike, and the user can attach notes to any selection. **Say so out loud in the first batch** — "pick
the closest option or type your own; none of these lists are exhaustive." Option sets here are
shortcuts, not a menu the user is confined to. If someone types an answer that does not fit the
model, the *option set* was wrong, not the answer: record what they typed verbatim in the profile.

## Three tiers — do not ask all of this

The list below is a **bank, not a script**. Most of it does not decide which rules apply.

| Tier | What it decides | How many | When to ask |
|---|---|---|---|
| **Tier 1 — applicability** | Which regulations apply at all | **one batch, ≤4 questions** | **Always** — but only the ones Phase 0 could not derive |
| **Tier 2 — severity** | How bad each gap is, and what to scan | 0–3 | Only where the scan could not establish it |
| **Tier 3 — colour** | Fills the report, saves scan time | the rest | Only if the user is engaged and the answer changes an outcome |

**Tier 1, the whole set:** A1 (how it is delivered) · A2 (markets) · A3 (commercial?) · A4 (who the
users are) · **A5 (does it perform an Annex III security function?)** · D1 (whose data) · D2 (which
categories) · E2 (can the vendor reach customer data) · E3 (processed outside the EEA) · plus the
three branch triggers: cameras/audio, inference/AI, client-side storage.

**Most of that list is not a question.** Phase 0 derives A1 from the project files, D1–D2 from the
entity fields, and all three branch triggers from the code — put those in the draft profile as
*derived* and let the user correct them. What is genuinely left is A2, A3, A4, A5, E2 and E3, and
several of those the repo hints at too. That is **one `AskUserQuestion` call**, and it is enough to
produce the applicability matrix and the CRA class.

**A four-question audit that gets scanned is worth more than a forty-question one the user abandons
at batch six.**

Escalate to Tier 2 only for the things the code cannot answer — deployment reality, who else has
access, what was decided commercially. Escalate to Tier 3 only when the user is clearly willing.
**Stop as soon as the next answer would not change a verdict.**

Sections A–E and I–J always run *at their Tier 1 questions*. F, G, H run only when their trigger
fired.

---

## A — Product and market *(A1–A5 are Tier 1)*

**A0 (prose).** "Describe the product in two or three sentences: what it does, who buys it, and what a
typical customer deployment looks like."

**A1. How does the product reach the customer?** *(multiSelect)*
- Installer or package the customer runs (`.msi`, `.exe`, `.deb`, `.pkg`)
- Container image or Helm chart the customer deploys
- Mobile app through an app store
- Firmware or an appliance image
- Library / SDK other developers embed
- Hosted service the customer signs into — nothing is shipped

**A2. Where are the customers?** *(multiSelect)* — EU/EEA · UK · US · rest of world · internal use only,
never sold.

**A3. Commercial or not?**
- Sold or licensed commercially
- Free but part of a commercial offering (support, hosting, hardware)
- Genuinely non-commercial open source, no monetisation
*(The CRA turns on "in the course of a commercial activity", and free-but-monetised is inside it.)*

**A4. Who are the users of a deployment?** *(Tier 1)*
- Business users — the customer's own staff
- Consumers / the general public
- Both
- Machines only, no human users

**A5. Does the product perform any of these functions?** *(Tier 1, multiSelect — this decides the CRA
class, and therefore whether you may self-assess)*
- Firewall, IDS/IPS, VPN, or network management
- Identity management, password/secrets management, or privileged access management
- SIEM — security event collection, correlation or alerting
- A consumer smart-home product, security camera or alarm system
- Boot manager, PKI, certificate issuance, or a hypervisor/container runtime
- Industrial HMI/PLC/RTU, or a safety component of machinery
- **None of these** — it observes, records or manages business data, not security infrastructure

> A5 is the question that decides default class versus Annex III "important". Getting it wrong means
> either an unnecessary third-party assessment or an invalid self-assessment. Where an answer is
> arguable — an industrial camera platform against "security cameras", local accounts against
> "identity management" — record the reasoning in the profile rather than the bare answer, because
> that reasoning *is* the classification memo.

> Branch: A1 has no shipped artifact **and** A3 is a service → CRA likely out of scope. Confirm
> explicitly before dropping the whole CRA branch, and record the reason in the profile.

## B — Delivery, deployment and updates *(Tier 2 — ask B2 first; the rest is usually readable from the repo)*

**B1. Where does it run?** *(multiSelect)*
- On the customer's own hardware, on their network (on-prem)
- In the customer's own cloud tenant
- In your cloud, multi-tenant
- On an isolated or air-gapped network
- On end-user laptops/desktops

**B2. What is the network position of the server or main process?**
- Loopback / same machine only
- Reachable on the customer's LAN
- Reachable from the internet (directly or via a reverse proxy)
- Air-gapped, no network
*(This modifier changes the priority of every auth, listener and rate-limit finding.)*

**B3. How do updates reach a deployment?**
- Operator runs a new installer manually
- Automatic in-product update
- Package manager or app store
- You deploy it for them
- No update mechanism exists

**B4. Are the shipped artifacts signed?**
- Yes — code-signed, and the certificate is in a service or HSM
- Yes — app-store signing only
- No signing anywhere
- Not sure

**B5 (prose).** "What does installation change on the machine — services created, firewall ports
opened, folders created, accounts created, ACLs set? And is any account created with a default or
documented password?"

**B6. Is there a declared support period?**
- Yes, published with month and year
- Decided internally, not published
- Not decided
*(CRA Art 13(8): at least 5 years unless the expected use time is genuinely shorter.)*

## C — Identity and access *(Tier 2/3 — the scan answers C1–C3; C4 it cannot)*

**C1. How do users authenticate?** *(multiSelect)* — local accounts with passwords · SSO/OIDC/SAML ·
API keys or service tokens · client certificates · no authentication at all.

**C2. If passwords are stored, how?**
- Hashed with a modern KDF (PBKDF2 ≥600k / Argon2id / bcrypt / scrypt)
- Hashed with something older (SHA-1, MD5, low iteration count)
- Encrypted or reversible
- No passwords stored
- Not sure — check the code

**C3. Which of these exist?** *(multiSelect)*
- Roles and per-permission checks
- Multi-tenancy with per-tenant data isolation
- Failed-login throttling or lockout
- Multi-factor authentication
- Server-side session revocation ("sign out everywhere")
- An admin bypass that skips permission checks

**C4 (prose).** "Who can reach a production deployment besides the customer's own admins — your
support staff, an integrator, a hosting provider, a subcontractor? Through what route?"

## D — Personal data *(D1–D2 Tier 1; D3–D6 Tier 2)*

**D1. Whose data does it hold?** *(multiSelect)* — the customer's staff · the customer's customers ·
members of the public · patients, minors or other vulnerable groups · nobody, machine data only.

**D2. Which categories are stored?** *(multiSelect)*
- Names, e-mails, phone numbers, usernames
- IP addresses, device IDs, MAC addresses
- Location or movement data
- Photos, video or audio containing people
- Government identifiers — national number, ID card, passport, social security
- Special categories — health, biometrics, ethnicity, religion, union membership, sexual orientation
- Criminal-conviction data
- Free-text notes about people
- None of these

**D3. Does every stored personal-data field have a written purpose?**
- Yes — documented per field, kept current
- Partly — some fields, no maintained document
- No — the schema grew and nobody has audited it
- Not sure

**D4. What data-subject facilities exist today?** *(multiSelect)*
- Export everything about one named person
- Permanent (hard) erasure of one person
- Ordinary edit for correction
- Restriction of processing — retained but excluded from use
- None of these

**D5. Retention.**
- Bounded defaults, automatically enforced by a background job
- Configurable but enforced only if the operator acts
- Nothing is ever deleted
- Varies per store — describe it

**D6 (prose).** "Where does data physically live — databases, media folders, search indexes, logs,
exports, backups? And what is the largest realistic volume: tens of people, thousands, millions?"

## E — Third parties and data flows *(E2–E3 Tier 1; E1 and E4 Tier 2)*

**E1. Which of these leave the deployment?** *(multiSelect)*
- Nothing — no outbound calls at all
- Crash reports
- Usage or product telemetry
- Licence or activation checks
- Update checks
- Customer business data sent to a cloud API
- Logs shipped to a hosted service

**E2. Can your organisation reach customer personal data?** *(multiSelect)*
- Remote support sessions into a customer's system
- Customers send us database copies, exports or logs to debug
- We host part of it
- Telemetry or crash reports that may contain personal data
- No — we never see customer data

**E3. Is any of it processed outside the EEA?**
- No, everything stays in the EU/EEA
- Yes — a US or non-EEA provider is involved
- Not sure which regions our providers use

**E4 (prose).** "List every third-party service the product or your support process touches, and what
each one receives — cloud APIs, analytics, crash reporting, e-mail, storage, AI services, remote
support tools."

> Any hit in E2 other than "we never see customer data" → an Art 28 DPA is mandatory before that
> access happens. Its absence is a High finding for both parties.

## F — Cameras, video and audio *(only if video/audio/imaging surfaced)*

**F1. What do the cameras point at?** *(multiSelect)* — employees at work · publicly accessible areas ·
machines and equipment, people incidental · private premises with no staff.

**F2. What is recorded?** *(multiSelect)* — continuous video · video only while someone is watching ·
audio · still images on an event · nothing is recorded, live view only.

**F3. Retention of footage.** — bounded and automatic · configurable only · unlimited · not sure.

**F4 (prose).** "Which countries are these deployed in, and has the customer been given guidance on
declaration, signage and works-council information for each?"

> Trigger [video-and-camera-rules](../video-and-camera-rules.md) and the biometric red lines in [ai-act-gate](../ai-act-gate.md).

## G — AI, analytics and inference *(only if any inference-shaped feature surfaced)*

**G1. Which of these exist or are planned?** *(multiSelect)* — anomaly detection · prediction or
forecasting · image/person recognition · scoring or ranking · recommendations · an LLM or a
third-party AI API · none, everything is deterministic rules and statistics.

**G2. What is the subject of the analysis?** — machines and equipment · processes and scenes · **people**
· both people and machines.

**G3. Is any output wired into a safety function, or into a decision about a person?** — no, advisory
to a human only · it triggers a machine safety action · it feeds an HR, access or performance decision.

> Any "people" answer → run the full [ai-act-gate](../ai-act-gate.md) before anything else. Q2 answers can end the
> feature.

## H — Web UI, cookies and telemetry *(only if there is a browser UI, a website, or client-side storage)*

**H1. What is stored on the user's device?** *(multiSelect)* — session/auth cookie or token · UI
preferences · analytics identifiers · third-party advertising or marketing cookies · nothing.

**H2. Is there analytics?** — none · self-hosted · a third-party product · not sure.

**H3. Are third-party assets loaded at runtime?** *(multiSelect)* — fonts from a CDN · maps or tiles ·
video embeds · chat or support widget · scripts from a CDN · none, everything is bundled.

**H4. Is there a consent mechanism?** — a CMP or banner with granular opt-in · a notice-only banner ·
nothing · not applicable.

## I — Build, security process and existing artifacts *(Tier 3 — the scan answers I1–I2; ask I3, I4, I5)*

**I1. What runs in CI today?** *(multiSelect)* — dependency vulnerability scan · a scan that **fails**
the release build · SBOM generation · SAST/linting for security · secret scanning · automated tests ·
none of these.

**I2. Does the product ship third-party binaries a package manager cannot see?** — yes, vendor SDKs or
native libraries · yes, but they are all managed packages · no · not sure.

**I3. Which of these exist?** *(multiSelect)*
- A published vulnerability disclosure policy (`SECURITY.md` or equivalent)
- A `security.txt` served by the product or the website
- A monitored security contact inbox
- Published security advisories for past fixes
- A named person accountable for incident reporting
- A penetration test in the last two years

**I4. Which compliance documents already exist?** *(multiSelect)* — data inventory / ROPA · DPIA ·
DPA template · CRA classification memo · Annex I risk assessment · Annex VII technical file ·
signed EU Declaration of Conformity · user-facing security documentation shipped with the product ·
privacy notice · none.

**I5 (prose).** "Are there known security or privacy issues the team already knows about and has not
fixed? Listing them here saves the scan finding them and calling them news."

## J — Mobile or companion components *(Tier 2, only if one exists)*

**J1.** Is it built, signed and distributed by you, or by the customer?
**J2.** Does it have its own SBOM and dependency scanning?
**J3 (prose).** "What does it send, to whom, and does it talk to the main product or to your servers?"

---

## Closing questions *(Z1 is Tier 1 — it shapes the whole report; Z2–Z3 Tier 2)*

**Z1. What is the audit for?** — preparing for CE marking / the 2027 deadline · answering a customer's
security or DPO questionnaire · a general health check · a specific incident or complaint · preparing
for a certification or tender.
*(Changes the report's emphasis, and which findings are worth escalating.)*

**Z2. Is there a decision already taken that I should treat as fixed** rather than re-litigate — an
accepted risk, a deliberate design choice, a commercial constraint?

**Z3 (prose).** "Anything I have not asked about that you would want an auditor to know?"
