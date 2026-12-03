# Output templates

Two files. Keep them separate: the profile is durable and slow-changing, the report is dated and
disposable.

---

## 1. `compliance/audit/profile.md`

```markdown
# Compliance profile — <product>

**Compiled:** <date>  **By:** <who ran the audit>  **Basis:** interview + repository recon
**Status:** engineering profile, not legal advice. Re-run when the product's shape changes.

## 1. Product

| Field | Value |
|---|---|
| What it is | <two sentences> |
| Delivery | <installer / container / app store / hosted service> |
| Deployment | <on-prem / customer cloud / vendor cloud / air-gapped> |
| Network position | <loopback / LAN / internet-facing> |
| Markets | <EU/EEA, other> |
| Commercial | <yes/no, and how> |
| Users | <business staff / consumers / machines> |
| Components | <server, web app, mobile app, installer, services> |
| Support period | <month + year, or "not decided"> |

## 2. Applicability

| Regulation | Applies? | Why | Rule detail |
|---|---|---|---|
| CRA (EU) 2024/2847 | In / Out / Conditional | <the answer that decided it> | the `cra-*` rule files |
| GDPR (EU) 2016/679 | In / Out | <categories of personal data held> | [gdpr-personal-data](../gdpr-personal-data.md) |
| ePrivacy 2002/58/EC | In / Out | <client-side storage present?> | [cookies-and-tracking](../cookies-and-tracking.md) |
| AI Act (EU) 2024/1689 | In / Out | <inference present?> | [ai-act-gate](../ai-act-gate.md) |
| National camera / workplace law | In / Out | <cameras, countries> | [video-and-camera-rules](../video-and-camera-rules.md) |

**CRA class:** <default / important I / important II / critical> — <reasoning, per annex>
**Data-protection role:** <controller / processor / producer> — <and what would change it>

## 3. Answers

<one subsection per interview section, question and answer, verbatim enough to re-read in a year>

## 4. Data map

| Store | Location | Contents | Personal data? | Retention |
|---|---|---|---|---|

## 5. Data leaving the deployment

| Destination | What it receives | Basis | Outside EEA? |
|---|---|---|---|

## 6. Unknowns

Answers nobody could give. **Each of these is a finding**, not a blank.

| Question | Why it matters | Who can answer |
|---|---|---|

## 7. Accepted decisions

Deliberate positions the audit must not re-litigate, and the reason each was accepted.

| Version | Date | Change |
|---|---|---|
```

---

## 2. `compliance/audit/gap-report-<YYYY-MM-DD>.md`

```markdown
# Compliance gap report — <product>

**Date:** <date>  **Profile:** compliance/audit/profile.md (<its date>)
**Scope of this audit:** <domains scanned>  **Not covered:** <domains skipped and why>
**Not legal advice.** Engineering findings mapped to the obligations they engage.

## Summary

| Priority | Engineering | Owner action | Total |
|---|---|---|---|
| High | | | |
| Medium | | | |
| Low | | | |
| Optional | | | |

**Start this week** — ordered by when work must *start*, not by severity:

1. <finding> — <why it must start now: lead time, deadline, blocking chain>
2. …
3. …

**Critical path:** <A blocks B blocks C — e.g. certificate → signed installer → Annex I II(7) met →
DoC signable → Annex II section 6 completable>

## Findings

### High

#### [H1] <title>
- **Requirement:** <exact clause>
- **Status:** Gap | Partial | Unverified
- **Evidence basis** *(plc audit only, see `../plc-audit/method.md`)*: Seen | Stated | Missing
- **Evidence:** `path/file.cs:123` — <what is there> *(or the grep that found nothing)*
- **Impact:** <one sentence — what actually goes wrong, not a restatement of the clause>
- **Fix:** <two or three concrete lines>
- **Effort:** S | M | L  · **Type:** Engineering | Owner action · **Blocks:** <…> · **See:** <rule file>

### Medium
### Low
### Optional

*(Optional entries record a choice, not a failure: state the option and which way it was decided.)*

## Verified present

What the scan confirmed is in place. Keep to one line each — this is what makes the gap list
credible, and what a customer's DPO actually asks for.

| Control | Evidence |
|---|---|

## Unverified

Checks that need a running system, a browser session, a build log or information the repo does not
hold — with what would settle each one.

| Check | Why unverified | What would settle it |
|---|---|---|

## Since the last report

*(second run onward)*

| Closed | Regressed | New |
|---|---|---|
```

---

## Writing findings well

- **Impact is the field that gets the work funded.** "An unauthenticated attacker on the customer's
  LAN can guess passwords as fast as the API responds" beats "does not meet Annex I(2)(d)".
- **One finding per defect.** Do not bundle five auth weaknesses into "authentication is weak" — they
  have different fixes, owners and priorities.
- **Cite the clause exactly**, including the sub-limb: `Annex I Part I(2)(c), second limb —
  notification of available updates`. Precision is what makes a finding survive being challenged.
- **Never write a fix you have not thought through.** A vague "add encryption" wastes the reader's
  time; "encrypt the DB with SQLCipher using a per-install DPAPI-protected key, read-old/write-new
  for the migration" can be scheduled.
- **Say when the fix has lead time.** Anything needing a purchase, an identity validation, an external
  registration or legal review must carry that on its face.
