# GDPR for software that holds personal data

> **Reference file, not a command.** Read by the `Team-Compliance--audit` skill, and whenever a feature
> touches this area. To audit a product against these rules, run `/Team-Compliance--audit`.

> **Requirement vs recommendation.** Only lines marked **[REQUIRED]** are the legal bar — failing
> one is non-compliance. **[WAY]** is a recognised way to satisfy a requirement, substitutable for
> another good one. **[OURS]** is a choice this organisation made, binding by decision, not by law.
> An unmarked line is **[WAY]**. Never quote an unmarked line to a customer, an auditor or a notified
> body as something the law demands.


Condition → requirement. Read the trigger table, then the rule sections it names.

Personal data is anything relating to an identifiable living person: name, e-mail, username, phone,
IP address, device or cookie ID, photo or video showing a person, a machine's telemetry where that
machine has a known operator, and the join of any two fields that together identify someone.
"Pseudonymised" is still personal data. Only genuinely anonymous data is out.

## Trigger table

| If the software… | Then this is required |
|---|---|
| stores **any** field about an identifiable person | A written purpose per field (§1), a lawful basis (§2), and a retention rule (§4) |
| has **user accounts** | Access/portability export (§5), hard erasure (§6), rectification and restriction (§7), audit trail (§8) |
| stores **passwords** | Hash them — never encrypt, never store recoverable. See [secure-by-default-product](secure-by-default-product.md) |
| keeps a field "in case we need it later" | Delete it. No purpose = no lawful basis (Art 5(1)(c)). §3 |
| has a **PII-shaped table nobody writes to** | Delete the table. An empty PII table is itself a minimisation problem (§3) |
| stores **national ID / identity-document / birth date / nationality** | Almost certainly unlawful for a diagnostics, monitoring or productivity tool. §3 |
| stores **biometrics, health, ethnicity, union membership, political/religious belief, sex life** | Art 9 special category: prohibited unless a narrow exception applies. Do not add it without counsel |
| writes **logs containing usernames, IPs or request bodies** | Bounded retention, PII kept out of the audit trail, header redaction (§8, and [secure-by-default-product](secure-by-default-product.md)) |
| retains **anything indefinitely** | Storage limitation: a bounded default plus an automatic purge (§4) |
| lets the **vendor** reach customer data (remote support, crash dumps, hosted telemetry) | An Art 28 DPA signed **before** first access (§9) |
| sends personal data **outside the EEA** (cloud, CDN, support desk, AI API) | Chapter V transfer basis — adequacy decision or SCCs plus a transfer impact assessment (§9) |
| performs **systematic monitoring** of people, or large-scale processing | A DPIA before go-live (§10) |
| is deployed by a customer who is the controller | Ship them the switches *and* the documentation to comply — you are the "producer" (Recital 78) (§9) |
| suffers a **breach** | 72h notification to the supervisory authority; notice to individuals if high risk (§11) |

## 1. Every personal-data field needs a written purpose

**Rule.** Maintain a table: field → is it personal data → the purpose that justifies holding it.
A field without a stated purpose does not ship, and an existing one without a purpose gets removed.

**How.** One markdown file per product, updated in the same commit that adds or removes a field.
Reference implementation: `compliance/data-inventory.md` — stores and paths, per-field purpose on the
user record, other personal data, retention table, and how each data-subject right is served.

This doubles as the customer's Art 30 record input and as the CRA Annex I(2)(g) minimisation
evidence, so it is one artifact serving three obligations.

## 2. Lawful basis

**Rule.** Each purpose needs one basis under Art 6: consent, contract, legal obligation, vital
interests, public task, or legitimate interests. Pick per purpose, not per product.

**How, in a supplier context.** The basis is the *customer's* to establish — but the product must
not make an unlawful basis the only option. Two engineering consequences:

- **Do not build features that only work on employee consent.** In an employment relationship
  consent is generally not freely given, so a design that depends on it is a design that cannot be
  operated lawfully.
- **Legitimate interests needs a balancing test**, which needs the product to be able to state what
  it collects and why — i.e. §1 again.

## 3. Data minimisation — the rule that actually deletes code

**Rule.** Collect only what is adequate, relevant and necessary (Art 5(1)(c)).

Apply it as three concrete checks:

1. **Unused field → remove from the schema**, not from the UI. Hiding a column leaves the data.
2. **Unused PII-shaped table → drop the table.** An empty `Address` table with no UI is a standing
   invitation to start filling it without a purpose. This repo dropped exactly that (0 rows, no UI,
   migration `RemoveCountryAndAddress`).
3. **Field that reads as a proxy for a special category** (nationality → ethnic origin) with no
   stated purpose is the worst of both: no benefit, Art 9-adjacent risk. Remove it.

**The trap that survives its own removal.** Dropping a column does **not** remove the value from
change-history / audit-snapshot tables that froze it as JSON — so the per-subject export re-emits a
field you believe you deleted. Any minimisation migration must also scrub historical snapshots.
Reference: migration `RemoveUserNationality` plus the `RemovedPiiFields` strip in
a dedicated export command handler beside the user/account controller.

**National register numbers** (Belgian rijksregisternummer and equivalents) are prohibited by default
under national law and need a specific authorisation a monitoring product can never justify. Same
class: identity-card number and expiry, place of birth, birth date. If a schema has them, that is the
highest-liability item in it.

## 4. Retention and automatic purge

**Rule.** Storage limitation (Art 5(1)(e)). Every store gets a bounded default and a background
purge that actually runs. "The admin can delete it" is not retention.

**How.**

- Two independent limits per store: **age** and **total size**. Video and telemetry fill at wildly
  different rates, so one shared limit is wrong for both.
- **Bounded by default** — a fresh install must not be "keep forever".
- Where a sub-component defines its own limit, apply the **stricter** of the two, so a per-server
  policy can be tighter than the org policy but never outlive it.
- Enforce in a background service, oldest-first for the size budget; make the purge best-effort so it
  never aborts the thing it is pruning.
- **[OURS]** No manual "delete footage from X to Y" button. Nothing in the GDPR forbids one — a
  manual delete that is right-gated and audited is perfectly lawful, and for some controllers it is
  the only way to serve an erasure request. This product's position is that an unaudited bulk-removal
  path is worse than the problem it solves, and that retention already does the job. Another product
  may decide otherwise without being non-compliant.

Reference: `RtspRecordingHostedService` (video prune), `DataLineConsumer` (index retention),
Serilog rolling retention for logs — operational 14–30 days, security-audit trail 730 days.

Typical defaults worth copying: telemetry 14 days, video 14 days + a total GB cap, error logs 365
days, security audit 2 years.

## 5. Access and portability — the per-subject export (Arts 15, 20)

**Rule.** An administrator must be able to export everything the install holds about **one named
person**, in a structured machine-readable form. A whole-database or whole-org export does not
satisfy this and is itself a disclosure risk.

**How.**

- Output structured JSON (or CSV) keyed by the subject, covering: their record, role, account
  metadata, their filters/saved searches/UI state, and their change-history rows.
- **Never export the password hash.** It is useless to the subject and creates offline-cracking
  exposure.
- **Read every field with an explicit database projection, not a mapped DTO navigation.** An
  unloaded ORM navigation can map to a *blank placeholder* (`Guid.Empty`, not `null`) and you
  silently export empty references. This bit both the config export and, before it was fixed, would
  have hit the subject export here.
- **Strip fields removed for minimisation** on the way out (see §3).
- Audit the export (§8), then hand it over. Delivery is over HTTPS; once the file is on the
  operator's disk it is unprotected — state that as a decision, not an omission.

Reference: `ExportUserDataCommandHandler.cs`.

**Deadline: one month** from receipt of the request (Art 12(3)), extendable by two months for
complexity if you tell the subject within the first month. The clock starts on receipt, not on
identity verification.

## 6. Erasure (Art 17) — hard delete, not soft delete

**Rule.** A soft delete leaves every PII column in place and therefore cannot satisfy an erasure
request. The product needs a **separate, irreversible** erase action.

**How.**

- **Right-gate it and offer a dry run** that reports what will be removed, since it is irreversible.
- **Order deletions against the live database's actual FK constraints**, verified at runtime
  (`PRAGMA foreign_key_list` or the equivalent) — ORM config and migration history both drift from
  the real schema.
- **Ignore the soft-delete query filter in every query** (`IgnoreQueryFilters()`), or "delete, then
  erase" leaves the PII behind — the most common way this feature ships broken.
- Rows the schema would `SET NULL` (the subject's own filters, saved searches, UI state) must be
  **deleted**, not nulled — they are the subject's data.
- Handle the acting account safely: no orphaned references that break authentication.
- Write an audit entry naming actor, subject and a summary of what was removed (§8).

Reference: `EraseUserDataCommandHandler.cs`.

**Where erasure is not possible, say so.** Footage is not indexed by person, so "erase all video of
X" cannot be executed directly. Do not pretend otherwise: document that footage erasure is handled
by camera + time range or by letting retention expire it, and let the controller pick.

## 7. Rectification (Art 16) and restriction (Art 18)

**Rectification** is normally satisfied by the ordinary edit form. Record that you assessed it.

**Restriction is a distinct feature and is usually missing.** The subject asks that their data be
*kept but not used* — typically while an accuracy dispute or an objection is resolved.

- **Deactivating an account is not restriction.** It blocks sign-in while the person's data
  continues to be searched, displayed and exported.
- **Soft delete is not restriction** either.
- Implement it as: record retained intact, excluded from searches, exports and operational views,
  visibly flagged with a reason, and reversible — with both the application and the lifting audited.

## 8. Audit trail for access to personal data

**Rule.** Log who did what to whose data (Art 5(2) accountability, Art 32 security). Entity change
history is **not** enough: it records field changes and therefore cannot capture a *read*, and a
read (an export, a footage view) is exactly what a controller must be able to account for.

**How.**

- A **dedicated sink** with its own retention (2 years), separate from operational logs (14–30 days).
  An audit trail that rolls off in two weeks cannot support a breach investigation.
- **Pin its level** so raising the global log level cannot silently disable it.
- Record: authentication success/failure, throttling and lockout, password change, admin password
  reset, PII export, PII erasure, restriction applied/lifted, footage playback/download, installation
  reset.
- **Log identifiers only — never the personal data itself.** Writing PII into the audit file
  relocates the problem the trail exists to control.
- Enforce the enabled/disabled check in one accessor, not per method, so a method added later cannot
  forget it.

Reference: the codebase's central security-audit service, if it has one.

**CRA tension, deliberately unresolved by the product:** CRA Annex I(2)(l) requires an *opt-out* from
activity logging for the user, while GDPR accountability pushes the controller to keep it. Resolve it
by letting the deploying customer decide, defaulting to on, and **writing the disable event to the
trail before logging stops** — a silent gap is indistinguishable from tampering.

## 9. Roles, DPAs and transfers

**Rule.** Establish who is controller and who is processor, in writing, before anyone touches data.

For shipped on-prem software the normal split is: **customer = controller** (decides purposes and
means), **vendor = software supplier / "producer"** under Recital 78 — *not* a processor, because a
supplier who never processes personal data on the controller's behalf is not one.

**You become a processor the moment any of these is true**, and then an Art 28 DPA is mandatory —
its absence is an infringement for *both* parties:

- a technician performs remote support or diagnostics with access to live data;
- the product sends telemetry, crash reports or usage data containing personal data to you;
- an installer, update or export routes customer data through your infrastructure.

**Transfers outside the EEA** (a US-hosted crash reporter, a support desk, an AI API) need a
Chapter V basis: an adequacy decision or SCCs, plus a transfer impact assessment. The cheapest
compliance move in a desktop product is not to make the transfer at all.

**What you owe the customer as producer** — ship these, not just build them: role statement, data
inventory, DPIA helper, any national-law guide, and the DPA template. References:
`compliance/gdpr-roles-and-responsibilities.md`, `compliance/dpa-template.md`.

## 10. DPIA (Art 35)

**Rule.** The *controller* produces it, but they cannot without product facts, so the vendor should
ship a helper.

Required where processing is likely high risk. Practical triggers:

| Situation | DPIA? |
|---|---|
| Cameras systematically monitoring **workers** | Yes — imbalance of power; on most national blacklists |
| Cameras covering a **publicly accessible** area | Yes — Art 35(3)(c) |
| Cameras pointed only at machines, people incidental | Probably not — but document the assessment |
| Telemetry only, no attribution to individuals | Normally not |

A short DPIA concluding "risk acceptable" is cheap; an absent one is an infringement in itself.

**State residual risks honestly** in the helper — unencrypted footage at rest, LAN-reachable
service, unsigned installer, footage not indexed by person, recording gaps. Reference:
`compliance/dpia-helper.md`.

## 11. Breach notification

| Duty | Clock | Trigger |
|---|---|---|
| Notify the supervisory authority (Art 33) | **72 hours** from becoming aware | Unless unlikely to result in a risk |
| Notify affected individuals (Art 34) | Without undue delay | Only if **high risk** to their rights |
| Notify the controller (processors, Art 33(2)) | Without undue delay | Always, if you are the processor |

**The engineering lever:** Art 34(3)(a) removes the duty to notify individuals where the data was
rendered unintelligible to unauthorised parties. Full-disk encryption plus encrypted stores is what
makes that argument available for a lost or stolen machine — which is why "enable BitLocker before
commissioning" belongs in the shipped instructions as a **requirement**, not advice.

This is separate from CRA Art 14 incident reporting, which has its own 24h/72h cascade to ENISA —
see [cra-vulnerability-handling](cra-vulnerability-handling.md). One event can trigger both.

## Anti-patterns

- Exporting the password hash "for completeness".
- A delete that flips `IsDeleted` and is called erasure.
- `Deactivate` offered as the answer to a restriction request.
- Retention configurable but not enforced by anything.
- PII written into the audit log so the trail "has context".
- A minimisation migration that drops the column and leaves the history JSON.
- A whole-organisation export handed over in response to one person's access request.
- Collecting a field because the old HR-derived schema had it.

---

*Legal facts here were verified 2026-08-20. Dates, category lists, standards and national
positions move — re-verify against the official source before relying on one, and never quote a date
from memory. See the Freshness section of [eu-regulation-map](eu-regulation-map.md) for what is volatile and where to
check it. If you find something has changed, correct this file in place.*
