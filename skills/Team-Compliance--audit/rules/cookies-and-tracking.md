# Cookies, storage and telemetry

> **Reference file, not a command.** Read by the `Team-Compliance--audit` skill, and whenever a feature
> touches this area. To audit a product against these rules, run `/Team-Compliance--audit`.

> **Requirement vs recommendation.** Only lines marked **[REQUIRED]** are the legal bar — failing
> one is non-compliance. **[WAY]** is a recognised way to satisfy a requirement, substitutable for
> another good one. **[OURS]** is a choice this organisation made, binding by decision, not by law.
> An unmarked line is **[WAY]**. Never quote an unmarked line to a customer, an auditor or a notified
> body as something the law demands.


Two separate laws stack here, and mixing them up is the usual mistake:

- **ePrivacy Directive 2002/58/EC Art 5(3)** governs the *act of storing or reading* anything on the
  user's terminal equipment. It applies **whether or not the data is personal**. Consent is required
  unless the storage is strictly necessary.
- **GDPR** governs what you then *do* with the data, and needs its own lawful basis.

So an analytics cookie needs consent under ePrivacy **and** a basis under GDPR. Getting the second
right does not excuse the first. The ePrivacy Regulation that was meant to replace the Directive is
still stalled, so the 2002 Directive as amended in 2009 remains the applicable law.

## Trigger table

| If the software… | Then |
|---|---|
| sets a cookie, or writes to localStorage / sessionStorage / IndexedDB | Consent, unless strictly necessary (§1) |
| runs analytics — including self-hosted | **Prior opt-in consent.** Legitimate interest is not available for non-essential storage (§2) |
| loads fonts, maps, video embeds, chat widgets or scripts from a third-party CDN | The request leaks the user's IP and headers to that third party: consent, or self-host (§3) |
| sends crash reports | Consent or a clear basis; strip PII before sending; disclose the recipient (§4) |
| sends usage telemetry from a **desktop** app | Same Art 5(3) logic applies to device storage/access: make it off by default and disableable (§4) |
| shows a consent banner | It must meet the validity conditions — refuse as easy as accept, no pre-ticked boxes, no cookie wall (§5) |
| ships to EU users at all | A privacy notice reachable before consent, listing purposes, recipients, retention and rights (§6) |
| sends any of it outside the EEA | A Chapter V transfer basis — see [gdpr-personal-data](gdpr-personal-data.md) §9 |

## 1. What is "strictly necessary" — the only consent-free category

Necessary **for the service the user explicitly requested**, not necessary for your business.

**Consent-free:**

- Session and authentication cookies/tokens for a logged-in session.
- CSRF tokens and other security cookies.
- Load-balancing and session-affinity cookies.
- A shopping-basket or multi-step form state cookie.
- The **record of the user's consent choice** itself.
- UI state the user directly asked for (language chosen from a picker, "remember this panel open").

**Not strictly necessary — consent required:**

- Analytics of any kind, first-party and self-hosted included.
- A/B testing, heatmaps, session replay.
- Advertising, remarketing, conversion pixels.
- Social-media embeds and share buttons.
- "Improve the product" telemetry.
- Device fingerprinting — the technique is irrelevant; Art 5(3) covers *access* to information on the
  device, so fingerprinting without storage is still caught.

## 2. Analytics needs consent

The settled EDPB and national-DPA position: analytics cookies require **prior opt-in consent**.
Legitimate interest is not a valid basis for non-essential storage under ePrivacy, so the common
"we use privacy-friendly analytics under legitimate interest" position does not hold in most of the
EU/EEA. A handful of authorities tolerate strictly-configured first-party audience measurement; do
not build on that unless counsel confirms it for your specific markets.

Practical consequence for engineering: **the analytics SDK must not load, and must not write anything,
until consent is recorded.** Gating the *reporting* while the script already dropped its identifier
is the most common implementation bug in this area.

## 3. Third-party assets are a disclosure, not a convenience

Loading a font, map tile, script or video embed from someone else's domain sends the user's IP
address, user agent and referring page to that party before any consent dialog can intervene. That
alone has produced enforcement decisions in several member states.

**[REQUIRED]** The disclosure needs a lawful basis — in practice, consent before the request is made.
**[WAY]** Self-hosting removes the disclosure entirely, so there is nothing to consent to: bundle the
fonts, vendor the script, proxy the tiles. For a desktop or on-prem product this is usually free
because you already ship a bundle, which is why it is the better engineering answer — **not because
the law prefers it.** A compliant consent gate is equally lawful. Where
an embed genuinely must be third-party (a video player), block it behind a click-to-load placeholder
that only loads after consent.

## 4. Desktop apps, telemetry and crash reports

An installed application is not exempt. Art 5(3) is about the user's terminal equipment, not about
browsers, and any telemetry containing personal data needs a GDPR basis regardless.

Rules that keep this simple:

- **Off by default.** Opt-in, not opt-out, for anything not strictly necessary to operate.
- **Disableable without breaking anything else.** If a product otherwise makes no outbound calls,
  adding one (an update check, telemetry) must be individually switchable — air-gapped and
  regulated-network customers depend on it, and it is also the CRA update-notification design
  constraint ([secure-by-default-product](secure-by-default-product.md)).
- **Say what leaves the machine**, to whom, and how long it is kept — in the product's own
  documentation, not only in a website privacy policy.
- **Crash reports carry PII by accident**: file paths with usernames, request bodies, environment
  variables, in-memory strings. Strip or redact before sending, and treat the crash-report endpoint
  as a personal-data recipient — which, if it is your infrastructure receiving your customer's data,
  makes you a **processor** and needs a DPA ([gdpr-personal-data](gdpr-personal-data.md) §9).
- **In an on-prem product, the highest-value privacy feature is not making the call at all.** "The
  vendor receives no data" is a sentence customers' DPOs care about; do not spend it on usage stats.

## 5. Valid consent — the conditions a banner must meet

- **Prior**: nothing non-essential is written or read before the user acts.
- **Freely given**: no cookie wall for a service the user cannot get elsewhere; access must not be
  conditioned on accepting non-essential tracking.
- **Specific and granular**: per purpose (analytics / advertising / personalisation), not one bundled
  "accept all".
- **Informed**: purposes, who receives the data, retention, and how to withdraw — before the choice.
- **Unambiguous, by clear affirmative action**: no pre-ticked boxes, no "by continuing to browse you
  agree", no scroll-as-consent.
- **Refusal as easy as acceptance**: a Reject-all button on the first layer, equally prominent. This
  is the single most-enforced point.
- **Withdrawable at any time**, as easily as it was given — a persistent link or settings entry.
- **Recorded**: store what was consented to, when, and against which banner version. You must be able
  to demonstrate it.
- **Re-asked at a sensible cadence** (commonly 6–12 months), and again when purposes change.
  Re-prompting on every visit after a refusal is itself a dark pattern.

**Do not hand-roll the banner** unless the scope is trivial. A maintained CMP handles consent
signals, storage of proof, and vendor lists. Whatever you use, verify with an empty browser profile
that **nothing** is written before a choice — check the storage inspector, not the CMP's own report.

## 6. Privacy notice

Reachable **before** consent, in plain language: what is collected, why, on what basis, who receives
it, transfers outside the EEA, retention per category, the data-subject rights and how to exercise
them, and the controller's identity and contact.

For a shipped product, remember there are usually **two** notices: yours for your website and any
vendor-side telemetry, and the customer's for the deployment they operate. Do not merge them —
ship the customer a template they can adapt instead.

## Verification checklist

- [ ] Empty profile, load the app, open the storage inspector: only strictly-necessary entries exist
      before any interaction
- [ ] Network tab: no third-party host contacted before consent
- [ ] Reject-all present on the first layer and equally prominent
- [ ] Refusing actually prevents the SDK from loading (not just from reporting)
- [ ] Withdrawal path exists and works
- [ ] Consent records stored with timestamp and banner version
- [ ] Desktop telemetry off by default, individually disableable, documented
- [ ] Crash reports redacted and their recipient disclosed

---

*Legal facts here were verified 2026-08-20. Dates, category lists, standards and national
positions move — re-verify against the official source before relying on one, and never quote a date
from memory. See the Freshness section of [eu-regulation-map](eu-regulation-map.md) for what is volatile and where to
check it. If you find something has changed, correct this file in place.*
