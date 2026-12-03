# OT security baseline — controllers, networks, remote access

> **Reference file, not a command.** Read by `/Team-Compliance--audit plc`, and when designing a cell network or
> enabling remote access. Legal driver: [machinery-regulation](machinery-regulation.md) §4.

> **Requirement vs recommendation.** Only lines marked **[REQUIRED]** are the legal bar — failing
> one is non-compliance. **[WAY]** is a recognised way to satisfy a requirement, substitutable for
> another good one. **[OURS]** is a choice this organisation made, binding by decision, not by law.
> An unmarked line is **[WAY]**. Never quote an unmarked line to a customer, an auditor or a notified
> body as something the law demands.


Two things make OT security different from the IT rules in
[secure-by-default-product](secure-by-default-product.md), and both are structural rather than a
matter of effort:

1. **The fieldbus protocols have no authentication, by design.** Modbus, EtherNet/IP, Profinet and
   friends assume a trusted network. Anyone who can reach the wire can usually write. **Security is
   therefore segmentation and access control, not crypto** — you cannot fix this at the protocol.
2. **The patch window does not exist.** A machine runs 20–30 years, a line stop costs more per hour
   than the whole security budget, and the controller vendor's fix may require a validated
   re-commissioning. **Compensating controls are the norm, not a failure** — but they have to be
   chosen and written down rather than assumed.

**Almost everything in this file is [WAY], not [REQUIRED].** The only hard legal hooks are Machinery
Regulation Annex III 1.1.9 — safety functions resist corruption, interventions leave a trace,
connections do not create a hazardous situation — and whatever a customer's contract obliges you to.
**IEC 62443 conformity is not a legal requirement**; it is the framework machine builders ask for.
Treat the checklists below as a good baseline you can be held to commercially, not as the law.

## Which standard applies to you

IEC 62443 is the family everyone in industrial automation converges on, and machine builders will
increasingly demand alignment because the CRA pushes it up their own supply chain.

| Part | Who it is for | Relevance to a controls house |
|---|---|---|
| **62443-2-4** | **Service providers / integrators** | **This is the one about you.** Security programme requirements for the party that installs and maintains an automation solution |
| 62443-4-1 | Product developers | Secure development lifecycle. Your controller vendor's obligation; ask for their certification |
| 62443-4-2 | Component requirements | What a controller must offer — capability levels you can select for |
| 62443-3-3 | System requirements | What the integrated system must achieve; the asset owner's target |

If a customer asks "are you 62443 compliant", they usually mean **2-4** — do you have a documented
security programme for the work you do on their plant. Answering with the product parts is a
non-answer they will notice.

## Zones and conduits — do this before the network design, not after

Segment the plant into zones with a defined trust level, and control every conduit between them.
The classic layering is enough for most cells:

- **Cell / control zone** — controllers, drives, safety, HMI. No direct route to or from the internet.
- **Supervisory zone** — SCADA, historians, MES gateways.
- **Enterprise** — the customer's IT network, and everything beyond it.

Rules that carry most of the value:

- **Default-deny between zones**, with an explicit list of what is allowed to cross and why.
- **No flat plant network.** If a machine can reach the office printer, the office printer can reach
  the machine.
- **The machine must not depend on anything outside its zone to be safe.** A safety function that
  needs a supervisory server is a safety function with a network dependency.
- **Document the zones you built** and hand the diagram over. The customer cannot maintain a boundary
  nobody described to them.

## Controller and project hardening (Schneider-flavoured, generic in substance)

Baseline for every delivered controller — the defaults are chosen for commissioning convenience, not
for site life:

- [ ] **Set the controller protection level and a real password.** Not left at default, not shared
      across every machine you deliver, and recorded where the customer can retrieve it.
- [ ] **Enable application and download protection** so the running program cannot be replaced or
      read without authorisation.
- [ ] **Disable unused services and ports** — FTP, HTTP, SNMP, discovery and web servers are commonly
      on by default and rarely needed in production.
- [ ] **Protect the project file**, and make sure the password is held by the *company*, not one
      engineer. A safety project nobody can open is a re-engineering job.
- [ ] **Record firmware versions** at handover, and check them against the vendor's advisories
      periodically — Schneider publishes security notifications per product line, and controllers do
      get CVEs.
- [ ] **Follow the vendor hardening guide** and record which version of it you applied. For Schneider
      that is *Cybersecurity Guidelines for EcoStruxure Machine Expert, Modicon and PacDrive
      Controllers and Associated Equipment* — cite the document and date in the handover.
- [ ] **Log safety-relevant interventions** — downloads, online changes, forces, mode switches. This
      is now a Machinery Regulation requirement, not a nicety
      ([machinery-regulation](machinery-regulation.md) §4).

## Remote access — the highest-value control you own

Remote support is the thing you actually do, and it is the most likely route into a customer's plant.

- **No standing VPN into a cell.** Access is requested, granted, time-boxed and closed.
- **Brokered through the customer's own access solution** where they have one. Your convenience does
  not outrank their control of their own network.
- **MFA on anything that reaches an OT zone**, without exception.
- **Logged, with who and when**, and reviewable by the customer.
- **Named individual accounts.** A shared `automotion` login destroys attributability, which is
  precisely what the customer needs when something changes unexpectedly.
- **Assume the session is auditable** and behave accordingly — if you change safety logic during
  remote support, that is a safety modification and needs the §2 assessment, not a quick fix.

## The engineering workstation is the crown jewel

It holds every project, every controller password, and has write access to every machine you have
ever commissioned. It is also a laptop that goes to site, joins customer networks, and gets used for
email.

- Full-disk encryption, kept patched, no shared local admin.
- **Project archive kept off the laptop** — versioned, backed up, restorable, retained for the
  machine's life.
- Separate the engineering environment from general office use where you can.
- **Assume it is the infection vector.** Most OT incidents that begin outside the plant arrive on
  an integrator's laptop or USB stick.

## Backups you can actually restore

- Archive the **delivered** project version, not the last one somebody happened to save.
- Store controller configuration, firmware version and network parameters with it.
- **Test a restore.** An archive nobody has restored is a belief, not a backup.
- Retention matches the machine's life. See [safety-software-lifecycle](safety-software-lifecycle.md).

## What to hand the customer

- Network diagram with zones and conduits, and what crosses each boundary.
- Asset list: controllers, HMIs, drives, firmware versions.
- Accounts created, what they are for, and how to rotate the credentials.
- Hardening applied, and which vendor guide version it followed.
- Remote-access arrangement, in writing.
- Residual risks with their compensating controls — unauthenticated fieldbus, unpatched firmware,
  physical access assumptions. **Write these down rather than leaving them implicit**; they are the
  inputs the customer's own risk assessment needs, and stating them is what makes them the
  customer's accepted risk rather than your undisclosed defect.

## Evidence to keep

Per project: the network diagram, the hardening record, the account list, the remote-access
agreement, firmware versions at handover, and the signed handover itself. Company-wide: your
62443-2-4-shaped security programme, the engineering-workstation policy, and the archive location.

## Sources

- IEC 62443 series, in particular **62443-2-4** (service providers), 4-1, 4-2, 3-3
- Schneider Electric, *Cybersecurity Guidelines for EcoStruxure Machine Expert, Modicon and PacDrive
  Controllers and Associated Equipment* —
  [se.com EIO0000004242](https://www.se.com/us/en/download/document/EIO0000004242/)
- Schneider Electric security notifications, and CISA ICS advisories for Modicon controllers —
  [CISA ICS advisories](https://www.cisa.gov/news-events/ics-advisories)

**Product-specific settings change between firmware and tool versions.** Treat the checklist above as
the shape of the work and confirm each item against the current vendor guide for the hardware you are
actually delivering.

---

*Legal facts here were verified 2026-08-20. Dates, category lists, standards and national positions
move — re-verify against the official source before relying on one, and never quote a date from
memory. See the Freshness section of [eu-regulation-map](eu-regulation-map.md) for what is volatile
and where to check it. If you find something has changed, correct this file in place.*
