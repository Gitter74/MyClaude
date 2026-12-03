# Video and audio of people

> **Reference file, not a command.** Read by the `Team-Compliance--audit` skill, and whenever a feature
> touches this area. To audit a product against these rules, run `/Team-Compliance--audit`.

> **Requirement vs recommendation.** Only lines marked **[REQUIRED]** are the legal bar — failing
> one is non-compliance. **[WAY]** is a recognised way to satisfy a requirement, substitutable for
> another good one. **[OURS]** is a choice this organisation made, binding by decision, not by law.
> An unmarked line is **[WAY]**. Never quote an unmarked line to a customer, an auditor or a notified
> body as something the law demands.


Camera features are a legal risk before they are a technical one: filming workers or public space
without the right basis breaches national camera law regardless of how securely the product is
configured. Split the responsibility explicitly — the vendor supplies the switches and the guidance,
the **customer is the controller** and owns the obligations.

## Trigger table

| If the software… | Then this is required |
|---|---|
| shows or records video that can contain people | GDPR applies in full: lawful basis, transparency, retention, DSR handling (§1–§5) |
| records **workers** at their workplace | Workplace-specific regime: closed list of purposes, works-council information, no hidden cameras (§2) |
| records a **publicly accessible** area | Camera-law regime: declaration, mandatory pictogram, register, statutory retention ceiling (§3) |
| stores footage | Bounded, automatically enforced retention with an operator-visible setting (§4) |
| allows playback, download or export | Every access audited: actor, camera, time range, action (§5) |
| stores footage on disk | Full-disk encryption as a stated commissioning requirement; ACL the folder (§6) |
| adds any face, person or emotion analysis | Stop. See [ai-act-gate](ai-act-gate.md) — several of these are prohibited outright (§7) |
| records **audio** | Treat as more intrusive than video; in several member states it needs a separate and stronger basis (§8) |
| is deployed in more than one member state | The camera regime is national; ship a per-country guide, not one generic page (§9) |

## 1. Which regime applies — decide this first

It changes almost everything downstream. In Belgium:

| Where the camera points | Governing rules |
|---|---|
| At **employees at work** | **CAO/CBA nr. 68** (16 June 1998) + GDPR. The Camera Act does **not** apply to workplace cameras covered by CAO 68 |
| At places **accessible to the public**, or enclosed non-work places | **Camera Act of 21 March 2007** ("Camerawet") + GDPR |

A camera on a production line in a hall where people work is normally the CAO 68 case. A camera
covering a customer-accessible yard or entrance is normally the Camera Act case. **A single site can
easily have both**, and the answer is per camera, not per site.

Other member states have their own equivalents (works-council codetermination in Germany, etc.).
Do not generalise Belgian rules to another country; produce a guide per country you sell into.

## 2. Workplace cameras (CAO 68)

**Permitted purposes are a closed list** (Art 4). Camera surveillance of workers is only lawful for:

1. health and safety;
2. protection of company assets;
3. control of the production process;
4. control of the worker's work.

Purposes 1–3 may be **permanent**; purpose 4 may only be **temporary**. Monitoring "general
atmosphere" or attitude is **prohibited**.

Before switching a camera on:

- [ ] **Inform the works council** (failing that: the prevention committee, the union delegation, or
      the workers directly) — which cameras, what purpose, when surveillance takes place.
- [ ] Confirm the purpose is on the closed list, and that permanent use is justified.
- [ ] **Hidden cameras are prohibited.** Workers must know.
- [ ] **Do not rely on employee consent** as the lawful basis — in an employment relationship it is
      generally not freely given, and it cannot make otherwise-unlawful surveillance lawful.
- [ ] Do not base pay, appraisal or discipline **solely** on footage.

## 3. Publicly accessible areas (Camera Act)

- [ ] **Declare each camera site** electronically before use (Belgium: aangiftecamera.be) and keep the
      declaration current.
- [ ] Display the **mandatory pictogram** at every entrance, in the prescribed form (Royal Decree of
      10 Feb 2008), showing the controller's identity and contact details, and the DPO where there is
      one.
- [ ] Keep a **register of processing activities** for the camera processing.
- [ ] **Retention: maximum 1 month**, extendable to 3 months only for sites designated as particularly
      at risk — or longer where specific footage evidences an offence and has been handed to the
      authorities.

## 4. Retention — the product's main lever

**Rule.** Footage retention must be bounded by default and enforced automatically by the product, not
by an operator remembering to delete.

Build it as:

- **Two independent limits: age (days) and total size (GB)**, each with its own on/off toggle. Video
  and telemetry fill at completely different rates, so one shared setting is wrong for both.
- **Defaults inside the strictest plausible legal ceiling.** 14 days is a good default: comfortably
  inside the Belgian 1-month cap while being useful.
- **Oldest-first eviction** across all cameras for the size budget, so one busy camera cannot starve
  the rest.
- **The stricter of per-server and organisation-wide limits wins** — a camera server may be tighter
  than the org policy but must never outlive it.
- **Collection limited by design where possible.** Recording only while a live view is open means an
  unwatched camera records nothing — genuine minimisation. Its cost is playback gaps, so say so
  plainly: if a customer's purpose needs continuous evidential recording, this design does not
  provide it, and they should reassess the purpose or the tool.
- **No manual per-range delete button.** It is an unaudited way to remove footage and duplicates what
  the policy already does. Retention is the erasure mechanism.

## 5. Access control and auditing

- Give camera rights only to roles that need them; review who holds administrator rights.
- **Audit every playback, download and export**: actor, camera, time range, action, timestamp — into
  the dedicated security-audit sink with long retention (2 years). This is the controller's
  accountability evidence for who watched what.
- Do not put frames, thumbnails or personal data in the audit record. Identifiers only.

## 6. Storage security

- Recorded segments are usually **unencrypted on disk** — encrypting HLS segments typically breaks
  stream-copy playback. If that is your position, say it in the shipped documentation and make
  **full-disk encryption a commissioning requirement**, not a suggestion. That is also what makes the
  GDPR Art 34(3)(a) argument available if a machine is stolen.
- Restrict the recording folder ACL at install time so ordinary local accounts cannot read it.
- Media transport: use TLS-capable protocols (RTSPS) where the source supports it; where it does not,
  the media crosses the LAN in clear — an accepted risk that needs LAN scoping as its compensating
  control and a line in the Annex II risk section.

## 7. Biometrics — the hard line

**No facial recognition, no biometric identification, no biometric categorisation, no emotion
recognition.** Two independent reasons:

1. **AI Act Art 5** prohibits several of these outright — emotion recognition in the workplace,
   biometric categorisation by protected attributes, real-time remote biometric identification in
   public spaces, scraping facial-recognition databases. See [ai-act-gate](ai-act-gate.md).
2. **GDPR Art 9** — biometric identification turns ordinary recorded footage into special-category
   data, requiring a separate lawful basis the customer almost certainly does not have.

Keeping this line is what lets you tell a customer that footage is ordinary personal data. Any
analytics must target **machines, scenes, safety zones and non-biometric events**.

## 8. Audio

Audio is treated as more intrusive than video in most member states, and recording conversations can
engage criminal-law provisions independent of GDPR. Default to **not capturing audio at all**; if a
source provides it, make it off by default and separately documented. Do not enable it "because the
camera supports it".

## 9. What to hand the customer

Camera deployments fail on paperwork, not on code. Ship a short per-country guide covering: which
regime applies, the pre-switch-on checklist, the declaration and pictogram, the retention ceiling,
which product settings to configure and to what, and the residual risks. Reference:
`compliance/belgium-camera-compliance-guide.md`.

**Also state what the product cannot do.** Footage is not indexed by person, so "erase all video of
X" cannot be executed. Say so, and give the customer the two workable options — by camera and time
range, or let retention expire it — so they can decide and document their approach.

## Also required, whichever regime applies

- [ ] **Lawful basis** identified and documented (usually legitimate interests, with a recorded
      balancing test).
- [ ] **Transparency**: tell people what is recorded, why, for how long, and how to exercise their
      rights.
- [ ] **DPIA** — systematic monitoring of workers or of a publicly accessible area usually needs one.
      See [gdpr-personal-data](gdpr-personal-data.md) §10.
- [ ] **Data-subject request handling** — including the footage limitation above.
- [ ] **Disk encryption** on the host.

## References

- Camera Act of 21 March 2007 (Camerawet / Loi caméras); Royal Decree of 10 Feb 2008 (pictogram)
- CAO/CBA nr. 68 of 16 June 1998 (camera surveillance at the workplace)
- EDPB Guidelines 3/2019 on processing personal data through video devices
- Belgian Data Protection Authority: https://www.gegevensbeschermingsautoriteit.be
- Camera declaration portal: https://www.aangiftecamera.be

---

*Legal facts here were verified 2026-08-20. Dates, category lists, standards and national
positions move — re-verify against the official source before relying on one, and never quote a date
from memory. See the Freshness section of [eu-regulation-map](eu-regulation-map.md) for what is volatile and where to
check it. If you find something has changed, correct this file in place.*
