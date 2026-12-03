# CRA conformity documentation — scope, class, technical file, DoC, Annex II

> **Reference file, not a command.** Read by the `Team-Compliance--audit` skill, and whenever a feature
> touches this area. To audit a product against these rules, run `/Team-Compliance--audit`.

> **Requirement vs recommendation.** Only lines marked **[REQUIRED]** are the legal bar — failing
> one is non-compliance. **[WAY]** is a recognised way to satisfy a requirement, substitutable for
> another good one. **[OURS]** is a choice this organisation made, binding by decision, not by law.
> An unmarked line is **[WAY]**. Never quote an unmarked line to a customer, an auditor or a notified
> body as something the law demands.


The engineering half of CE marking software. Binding for products placed on the EU market from
**11 Dec 2027**. Do it late and the blocking items turn out to be purchases and lead times, not code.

## Trigger table

| If… | Then |
|---|---|
| you supply software commercially to EU customers | You are a manufacturer. Everything below applies (§1) |
| you are unsure whether you need a notified body | Write a classification memo against Annex III and Annex IV (§2) |
| you are default class | Module A self-assessment (Annex VIII, internal control) — you sign your own DoC (§2) |
| you fall in Annex III or IV | A third-party conformity route; budget months, not weeks (§2) |
| you ship any release | An Annex I mapping updated for that release (§3) and a frozen technical file (§4) |
| you place a product on the market from 11 Dec 2027 | A signed EU DoC and CE marking (§5) |
| a customer installs the product | The nine Annex II items must **accompany** it, not sit in your repo (§6) |
| an authority asks about a 4-year-old release still in support | You must produce that release's file, DoC and SBOM (§4) |
| you add a firewall/IDS/VPN/identity feature, start controlling machinery, add biometrics, or re-market as consumer | Re-run the classification memo (§2) |

## 1. Scope

A "product with digital elements" (Art 3(1)): software made available on the EU market in the course
of a commercial activity, with a data connection. An installer, a Windows service, a web bundle, an
APK — all in.

Out: pure services (NIS2 territory instead), non-commercial software, and products covered by
specified sector regimes (medical devices, motor vehicles, aviation, etc.).

The two wrong arguments — "it is on-premise" and "each customer runs their own copy" — are answered in
[eu-regulation-map](eu-regulation-map.md).

**Every version supplied to a customer is a placing on the market.** A companion mobile app you build,
sign, host and distribute is a product component in its own right and is covered by the same
determination.

**Grandfathering, and its carve-out.** Products already on the market before 11 Dec 2027 are outside
the *conformity* requirements unless substantially modified after that date. **Art 14 reporting is
carved out of that grandfathering** and reaches the entire installed base from 11 Sep 2026.

## 2. Classification memo

**Rule.** A written determination of the product's class, with per-annex reasoning, kept in the
technical file. The class decides whether you may self-assess.

| Class | Route |
|---|---|
| **Default** (most business software) | Module A — internal control, Annex VIII. Self-assessment, no notified body |
| **Important, Annex III Class I / II** | Harmonised-standard route or third-party assessment |
| **Critical, Annex IV** | Third-party, with EU cybersecurity certification where required |

**Write the memo around the near-misses, not the obvious noes.** For each Annex III category state
whether it applies and why not. The categories that catch business software by surprise:

- **"Smart home products with security functionalities, including security cameras and alarm
  systems"** — scoped to *consumer* smart-home products. An industrial camera-monitoring platform
  deployed on factory networks is not one, but this is the category that gets raised, so answer it
  explicitly in writing.
- **Identity management / PAM** — having your own local accounts and roles does not make you an
  identity product *sold to manage other systems*.
- **Network management systems** — managing machines and cameras is not managing network
  infrastructure.
- **SIEM** — operational and diagnostic logging is not security-event collection and correlation.
- **Industrial HMI/PLC/RTU as a product** — *observing* industrial equipment is not controlling it.

**Record what would change the answer** — shipping a firewall/IDS/VPN/network-management capability,
becoming an identity or PAM product, controlling machinery rather than observing it, becoming a safety
component, being re-marketed as a consumer product, or adding biometric identification. Then re-run it
when one happens.

**Re-confirm against the Commission implementing act** listing important/critical categories before
signing the DoC — the published list is the authoritative source at the time of signing.

Reference: `compliance/cra-classification-memo.md`.

## 3. The Annex I risk assessment

**Rule.** A table mapping **every** Annex I Part I requirement (a)–(m) and Part II requirement (1)–(8)
to a concrete control, a gap, or an accepted risk with its compensating control. This is the spine of
the technical file — everything else references it.

**Format that works** (`compliance/cra-annex-i-risk-assessment.md`):

| # | Requirement | Status | Control / gap |
|---|---|---|---|

- Status is **Met / Partial / Gap**, marked against what the code does **today**, not what is planned.
- Quote the requirement's **full text including trailing sub-clauses**, then assess each limb. Six
  requirements here were initially assessed by heading and missed their second half.
- Cite verification: "grep-verified 2026-08-10", a test name, a build log. An uncited claim cannot be
  re-checked and rots first.
- Keep a separate **Accepted risks** section: the risk, why it is accepted, and the compensating
  control. An accepted risk that is written down is a position; an undocumented one is a finding.
- Keep a version table at the bottom recording what each revision changed and why — including
  downgrades. A row that went Met → Partial on a closer read is the most credible thing in the
  document.

Feature-level assessments (a transport, a companion app) can stay as their own documents; the
product-level table **supersedes** them and links to them rather than duplicating.

## 4. The Annex VII technical file

**Rule.** Assemble it, and keep it **with the signed DoC** at the disposal of national authorities for
**10 years after placing on the market, or the support period, whichever is longer** (Annex VIII
Part I(4.2)).

Contents:

1. **General description** — purpose, intended use, versions, photographs/screenshots of external
   features, and the **Annex II user information** (Annex VII(1)(d) asks for that specifically).
2. **Design, development, production** — architecture overview *written for an assessor*, not a
   developer wiki; the vulnerability-handling process; the SBOM; the CVD policy; how updates are
   distributed; the build/production process.
3. **Cybersecurity risk assessment** — §3 above, plus feature-level assessments and accepted risks.
4. **Support period** and the reasoning behind it.
5. **Harmonised standards** applied in full or in part — or a statement that conformity is
   demonstrated directly against Annex I where standards are not yet available.
6. **Test reports** verifying conformity with Annex I — CI gates count; a security test plan mapped to
   Annex I requirements is what an assessor expects; an external penetration test is the strongest.
7. **The signed EU Declaration of Conformity.**
8. **The SBOM, producible on reasoned request** from a market surveillance authority.

**The retention obligation is the one that quietly fails.** It is to produce *the file as it stood for
a given release*, years later. A commit hash is not that — it needs the repo to still exist and
someone to know which hash. Each release must emit a **frozen, dated bundle** in durable storage,
independent of build-artifact retention policy, with a named owner. A still-supported release must
not outlive the evidence of its own conformity.

Reference: `compliance/cra-technical-documentation.md`.

## 5. Declaration of Conformity and CE marking

**Rule.** Before placing on the market (from 11 Dec 2027), draw up and sign an EU DoC stating the
product meets the Annex I essential requirements, and affix CE marking — for software, on the DoC or
the accompanying website.

- **All eight Annex V fields** must be present.
- Where the **Annex VI simplified** form is used, its prescribed wording must be reproduced
  **verbatim** and the full text made available at the stated internet address.
- **Do not sign while a requirement is knowingly unmet.** The DoC is a declaration on your sole
  responsibility that *every* essential requirement is satisfied. Signing with a known Part II(7) gap
  (unsigned updates, say) is not an optimistic estimate; it is a false declaration.
- Practical consequence: the DoC URL cannot go into Annex II section 6 until the DoC exists, which is
  blocked on closing the gaps. Sequence the work accordingly.

Reference: `compliance/eu-declaration-of-conformity-template.md`.

## 6. Annex II — the information that must accompany the product

**Rule.** Nine items must **accompany the product** — reach the operator, in a form matching the
version they run. Existing internally does not discharge it.

1. Manufacturer identity: name, registered trade name, postal address, e-mail, website.
2. **Single point of contact for vulnerability reporting**, and where the CVD policy is found.
3. Product identification: name, type, components, and how to identify the version.
4. Intended purpose, **security environment provided by the manufacturer** (the conditions the
   operator must provide), essential functionality, and security properties.
5. **Known or foreseeable circumstances leading to significant cybersecurity risk.**
6. Internet address of the EU Declaration of Conformity.
7. Type of technical security support, and the **support-period end date (month + year)**.
8. Detailed instructions: (a) commissioning and lifetime measures; (b) how changes affect data
   security; (c) how to install security-relevant updates; (d) secure decommissioning including how
   user data is removed; (e) how to turn off automatic security updates; (f) integrator information.
9. Where the SBOM can be obtained — **only if** you choose to make it available to users.

**Section 5 is the honest one, and the one people sanitise.** Its purpose is to let an operator deploy
safely, so concealing a known weakness defeats it. Things that belong there, from this product:
ports opened to the LAN and what happens if they are forwarded to the internet; a seeded account with
a known first-login password and why `MustChange` does not protect it; an unsigned installer; that
losing the machine-bound database key means losing the database; secrets still shared across installs;
recordings unencrypted at rest; lockout state held in memory; unencrypted media transport where the
source cannot do TLS.

**How to ship it so it cannot drift:**

- **Serve it from the application** — embed the markdown as a build resource and expose it at
  `/.well-known/product-information`. One source file, one copy, and it travels with the version.
- **Never keep a second copy** in code or on a website. The two will drift; here a `const string`
  copy already had.
- **These files become customer-facing** — internal status notes, task numbers and `[OWNER]`
  placeholders get served. Render unfilled placeholders as "not yet published" and **log a warning at
  startup naming each section still carrying one**, so an incomplete document cannot rot silently. A
  release must not ship while one is outstanding.
- If the markdown source path or resource name is part of the build, renaming the file breaks the
  build (good) but changing only the logical name fails at **first request**, not startup (bad) —
  keep the mapping in one place.

Reference: `compliance/annex-ii-user-information.md`, `Services/Compliance/ComplianceDocument.cs`.

## 7. Sequencing — what blocks what

1. Close Annex I gaps that are **purchases with lead times** first: code-signing certificate
   (identity validation takes days to weeks), penetration test booking.
2. Decide the **support period** — it gates Annex II section 7, the DoC, and file retention.
3. Close the technical Annex I gaps.
4. Complete Annex II and ship it with the product.
5. Assemble the technical file and give it a durable home with a named owner.
6. Sign the DoC, affix CE marking, publish the DoC URL, backfill Annex II section 6.

Owner actions no engineer can do: signing, CE marking, ENISA/EU Login registration, the named
incident owner, purchasing the certificate, and legal review of the customer-facing documents.
Track them as tasks with names against them, not as a wish list.

---

*Legal facts here were verified 2026-08-20. Dates, category lists, standards and national
positions move — re-verify against the official source before relying on one, and never quote a date
from memory. See the Freshness section of [eu-regulation-map](eu-regulation-map.md) for what is volatile and where to
check it. If you find something has changed, correct this file in place.*
