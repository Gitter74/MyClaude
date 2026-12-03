# Minimum checklist — what an application must have

> **Reference file, not a command.** The short version: every other rule file explains *when* a rule
> applies and *how* to build it. This one is the flat list of what must exist. Use it for a release
> gate, a PR review, or answering "what do we actually need to build".

**F** = a feature in the product · **P** = a process or document outside the code.
Skip any line whose subject the product does not have — no cameras, no camera line.

**This file is the [REQUIRED] layer — the bar, and nothing above it.** The other rule files add
recognised ways to meet each line and this organisation's own choices; those are marked **[WAY]** and
**[OURS]** there and are *not* compliance obligations. If a rule file and this file disagree about
what is mandatory, **this file wins**. Where a requirement is outcome-based, the wording says so —
several clauses accept any route that achieves the result, and a documented alternative satisfies
them.

---

## CRA Annex I Part I — the product itself

Regulation (EU) 2024/2847. Binding from **11 Dec 2027**.

| | Requirement | Minimum to satisfy it |
|---|---|---|
| (a) | No known exploitable vulnerabilities at release | **F/P** Dependency scan in CI that **fails the build**; vendor binaries scanned too; any accepted CVE has written evidence why it is not exploitable |
| (b) | Secure by default, and can be reset to original state | **F** No shared default password; secure defaults out of the box; an operator-facing **factory reset** |
| (c) | Vulnerabilities fixable by update, with **notification of available updates** | **F** An update mechanism, and the product **tells the operator an update exists**. Disableable for air-gapped installs |
| (d) | Protection from unauthorised access, **and report on possible unauthorised access** | **F** Authentication; passwords hashed with a modern KDF (PBKDF2-SHA256 ≥600k / Argon2id); **lockout on repeated failures**; failures visible to an operator, not only in a log file |
| (e) | Confidentiality of data at rest and in transit | **F** Encrypted in transit; stored data protected by encryption **or other technical means** — the clause says "such as by encrypting", so a documented alternative (restricted file permissions plus required full-disk encryption) also satisfies it. Where a key must be shared across installs by design, record it as an accepted risk with its compensating control |
| (f) | Integrity of data, config and programs, **and report on corruptions** | **F** Stored data and configuration protected from unauthorised modification; **corruption detected and surfaced** where the product reads back what it wrote |
| (g) | Data minimisation | **F/P** Only fields with a written purpose; unused PII fields and tables removed from the schema |
| (h) | Availability, **including DoS mitigation** | **F** Rate limits on authenticated endpoints too, not just anonymous ones; request-size ceiling; connection limits on every listener |
| (i) | Do not harm other devices' availability | **F** No unbounded polling or permanently held connections to external equipment |
| (j) | Limited attack surface | **F** Minimum ports and endpoints; anonymous routes read-only and rate-limited; nothing exposed that is not needed |
| (k) | Reduce impact of incidents | **F** No unsafe deserialization or dynamic code execution on input; parameterised queries; path containment on any file path from user input; service runs least-privilege |
| (l) | Record and monitor internal activity, **with an opt-out** | **F** Security-audit log — sign-in success/failure, privilege change, personal-data access, export, erasure — with its own retention, **and a way for the deploying customer to turn it off** |
| (m) | Securely delete all data and settings, **and secure transfer** | **F** Permanent wipe of everything on decommission; where data can be moved to another product, it moves protected |

## CRA Annex I Part II — vulnerability handling

| | Requirement | Minimum to satisfy it |
|---|---|---|
| (1) | Identify and document components — **SBOM** | **P** CycloneDX or SPDX per shipped artifact, generated in CI, retained with the release |
| (2) | Remediate without delay; security updates separate from feature updates where feasible | **P** A route to ship a security fix without bundling unrelated features — or a written justification why not |
| (3) | Regular security testing | **P** A recurring cadence, written down |
| (4) | Publicly disclose fixed vulnerabilities with severity | **P** An advisory naming **affected version ranges**, not only the fixed version |
| (5) | Coordinated vulnerability disclosure policy | **P** `SECURITY.md`, published |
| (6) | Facilitate reporting | **F** `/.well-known/security.txt` (RFC 9116) with a **monitored** contact and a future `Expires` date |
| (7) | Secure update distribution | **P** Updates signed (Authenticode or platform equivalent), timestamped, thumbprint published |
| (8) | Updates without delay, free of charge, separable | **P** A commercial commitment, stated |

Plus **Art 13(8)**: a **support period**, at least 5 years, stated as month + year, visible **at the
point of purchase**.

Plus **Art 14** (from **11 Sep 2026**, covering every version already shipped): a **named owner and
backup**, and a route to report an actively exploited vulnerability or severe incident — early
warning **24h**, notification **72h**, final report **14 days** (exploited vuln) or **1 month**
(incident), to ENISA and the national CSIRT, plus informing affected users.

## CRA Annex II — what must ship with the product

Nine items that must **reach the operator**, not merely exist internally. Simplest way to satisfy it:
one markdown file embedded in the build and served by the app.

- [ ] Manufacturer name, address, e-mail, website
- [ ] Single point of contact for vulnerability reporting
- [ ] Product identification, and how to tell which version is running
- [ ] Intended purpose, essential functionality, security properties, and the **security environment
      the operator must provide**
- [ ] **Known circumstances that create significant risk** — stated honestly, including the
      unflattering ones
- [ ] Internet address of the EU Declaration of Conformity
- [ ] Type of security support, and the **support-period end date (month + year)**
- [ ] Instructions: commissioning, how changes affect security, installing updates, secure
      decommissioning, turning off automatic updates, integrator information
- [ ] Where the SBOM can be obtained — only if you choose to offer it

## CRA — conformity, before placing on the market

- [ ] **P** Classification memo: default class, or Annex III important / Annex IV critical
- [ ] **P** Risk assessment mapping **every** Annex I requirement → control, gap or accepted risk
- [ ] **P** Annex VII technical file, retained **10 years** or the support period, whichever is longer
- [ ] **P** Signed EU Declaration of Conformity + CE marking — **do not sign while a requirement is
      knowingly unmet**

---

## GDPR — what the application must be able to do

Regulation (EU) 2016/679. In force. Only applies if the product holds data about identifiable people
— which includes usernames, e-mail addresses, IP addresses, device IDs, video of people, and
telemetry attributable to a known operator.

| | The app must | Article |
|---|---|---|
| 1 | Hold **only fields with a written purpose** — and the purposes are documented per field | Art 5(1)(c) |
| 2 | **Export everything about one named person**, structured and machine-readable. Never the password hash | Arts 15, 20 |
| 3 | **Permanently erase one person** and their linked data — a soft delete does not count | Art 17 |
| 4 | Let an administrator **correct** a person's data | Art 16 |
| 5 | **Restrict processing**: keep the record but exclude it from searches, exports and operational views, reversibly. Deactivating an account is *not* this | Art 18 |
| 6 | **Delete old data automatically** — bounded defaults, enforced by a background job, not by an admin remembering | Art 5(1)(e) |
| 7 | **Log who accessed, exported or erased personal data**, and sign-in success/failure — identifiers only, never the personal data itself | Arts 5(2), 32 |
| 8 | **Protect it**: hashed passwords, role-based access control, encryption in transit and at rest, per-tenant isolation | Art 32 |
| 9 | Not collect **special-category data** (health, biometrics, ethnicity, union membership, beliefs, sex life) or national ID numbers without a specific legal basis | Art 9 |
| 10 | Ask for **consent before storing anything non-essential** on the user's device — analytics, trackers, third-party scripts | ePrivacy Art 5(3) |

**Deadline the product shapes:** a data-subject request must be answered within **one month**. Items
2, 3 and 5 are what make that possible without engineering work per request.

## GDPR — the paperwork that goes with it

- [ ] **P** Data inventory: every store, every personal-data field, purpose, retention
- [ ] **P** Lawful basis recorded per purpose
- [ ] **P** Art 28 **DPA signed before** anyone at the vendor can reach customer data — remote
      support and "send us your database to debug" both count
- [ ] **P** Transfer basis (adequacy or SCCs) if any personal data leaves the EEA
- [ ] **P** DPIA where processing is high risk — systematic monitoring of workers or public space
      usually is
- [ ] **P** Breach process: **72 hours** to the supervisory authority; notify individuals if high risk
- [ ] **P** Privacy notice, and a role statement saying who is controller and who is processor

---

## If you can only do a few things

The subset that closes the most exposure per unit of effort, in order:

1. **Hash passwords properly and lock out brute force** — (d), Art 32.
2. **TLS only, and encrypt secrets at rest with per-install keys** — (e).
3. **Per-subject export and permanent erasure** — Arts 15/17/20; without these the customer cannot
   answer a legal request at all.
4. **Automatic retention purge with bounded defaults** — (g), Art 5(1)(e).
5. **A security-audit log with its own retention** — (l), Art 5(2).
6. **A dependency scan that fails the release build** — (a).
7. **A published SECURITY.md and a monitored contact** — Part II(5)(6), and it is nearly free.
8. **A named incident owner** — Art 14; a decision, not a project, and unmeetable without it.

---

*Legal facts here were verified 2026-08-20. Dates, category lists, standards and national positions
move — re-verify against the official source before relying on one, and never quote a date from
memory. See the Freshness section of [eu-regulation-map](eu-regulation-map.md) for what is volatile
and where to check it. If you find something has changed, correct this file in place.*
