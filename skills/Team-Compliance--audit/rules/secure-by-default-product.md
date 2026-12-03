# Secure by default — CRA Annex I Part I, as build rules

> **Reference file, not a command.** Read by the `Team-Compliance--audit` skill, and whenever a feature
> touches this area. To audit a product against these rules, run `/Team-Compliance--audit`.

> **Requirement vs recommendation.** Only lines marked **[REQUIRED]** are the legal bar — failing
> one is non-compliance. **[WAY]** is a recognised way to satisfy a requirement, substitutable for
> another good one. **[OURS]** is a choice this organisation made, binding by decision, not by law.
> An unmarked line is **[WAY]**. Never quote an unmarked line to a customer, an auditor or a notified
> body as something the law demands.


Regulation (EU) 2024/2847 Annex I Part I lists thirteen essential requirements, (a)–(m). They are
written as product properties, so each maps to a concrete thing in code. Binding for products placed
on the EU market from **11 Dec 2027**; the design decisions are being made now.

**Assess sub-clauses, not headings.** Half of these requirements carry a trailing limb that a
heading-level read misses — "…including the possibility to reset to its original state",
"…and report on corruptions", "…with an opt-out mechanism for the user". A line-by-line re-read of
Annex I against this repo found six such misses in a document that already claimed to cover it.

## Trigger table

| If the product has… | Then these are required | Annex I |
|---|---|---|
| a login | Strong password hashing, throttling + lockout, failure reporting to an operator | (d) |
| any account created by the installer or seeder | No known/shared default password, or an exposure statement in the shipped docs | (b) |
| any key, secret, token or API credential | Per-install generation; no literals in shipped binaries; OS-protected storage | (b)(e) |
| a network listener | TLS only, no plaintext listener, security headers, origin allow-list, rate limits | (e)(h)(j) |
| data stored on disk | Encryption at rest with unique IVs, or documented compensating controls | (e) |
| anything reading a path built from request input | Containment assertion on every read/write/delete | (f)(k) |
| an archive or import path | Entry-name validation before extraction (zip-slip) | (f)(k) |
| logging | Header redaction, no response bodies, no secrets in command serialisation | (e)(l) |
| an activity/audit log | Recording **and** an opt-out for the deploying customer | (l) |
| a delete or decommission path | Permanent removal of all data and settings; secure transfer where data can move | (m) |
| an installed configuration | An operator-facing **reset to original state** | (b) |
| an update path | **Notification that an update is available**, independent of auto-install | (c) |
| any stored artifact read back later | Corruption detection **and** reporting to an operator | (f) |
| third-party or vendor binaries | Known-vulnerability gate before release — see [cra-vulnerability-handling](cra-vulnerability-handling.md) | (a) |
| user-supplied data reaching a deserializer, script host or process argument | No polymorphic type resolution, no dynamic code, argument lists never string concatenation | (k) |

## (d) Authentication and access control

**[REQUIRED]** Credentials must be protected against unauthorised access, using mechanisms that are
**state of the art** at the time. The Regulation names no algorithm and no iteration count — but
"state of the art" is doing real work here: a broken or obsolete construction fails the requirement
even though no article names it. Storing passwords recoverably fails. So does SHA-1 or unsalted MD5.

**[WAY]** Hash with a current password-hashing function and current parameters — any of Argon2id,
scrypt, bcrypt, or PBKDF2-HMAC-SHA256. The specific numbers below track OWASP guidance, which moves;
they are a defensible choice today, not a legal threshold.

- PBKDF2-HMAC-SHA256 at ≥600,000 iterations. .NET:
  `Rfc2898DeriveBytes.Pbkdf2(password, salt, 600_000, HashAlgorithmName.SHA256, 32)` with a 16-byte
  `RandomNumberGenerator.GetBytes` salt.
- **Put a version byte in front of the stored blob** and select KDF parameters from it. This is what
  lets you strengthen parameters later without locking out every existing user. Layout used here:
  `[1 byte version][16 byte salt][32 byte hash]`, base64.
- **Never delete the legacy verification branch.** There is normally no rehash-on-login, so old
  hashes stay at the old version until that account's password is next set. Deleting the branch
  locks out every user whose password predates the change.
- Compare with a **fixed-time** comparison (`CryptographicOperations.FixedTimeEquals`).

Reference: whichever helper the codebase centralises password hashing in.

**Brute force.** An unauthenticated attacker on the same LAN can otherwise guess as fast as the API
responds. Required:

- **[REQUIRED]** Repeated failed authentication must not be unlimited, and possible unauthorised
  access must be **reported** — (d) has both limbs. No mechanism, threshold or interval is specified.
- **[WAY]** Rate-limit and lock out in **two partitions: per account and per client address** —
  credential spraying never trips an account counter, and a shared NAT is one address (higher
  threshold for the address partition).
- **[OURS]** Progressive lockout: 5 failures → 30s, doubling to a 30-minute cap, 15-minute tracking
  window; bound the tracked-entry map so the counter is not itself a memory DoS. These numbers are a
  judgement call, not a standard.
- In-memory state is a legitimate choice — a persisted lockout needs an unlock UI or it becomes a
  DoS against the customer's own administrator. **State the restart-clears-it residual in the
  shipped docs.**
- **Report, do not only record.** (d) says "report on possible unauthorised access". A line in a log
  file nobody opens is the recording limb only; surface active lockouts and recent failures in the
  UI.

Reference: `Services/Security/LoginThrottle.cs`, `Services/Security/SecurityAudit.cs`.

**Initial passwords.** New accounts, administrator resets and config-imported accounts each get a
**random per-account** value shown once. `MustChange` does not mitigate takeover — an attacker who
reaches the API first can perform the change themselves. Where a seeded installation account must
have a known password because nothing exists yet to disclose a random one, that is an accepted risk
that **must be written into the Annex II user information**, with "sign in and change it before the
machine is left unattended" as the first commissioning step.

**Sessions.** Long-lived bearer tokens with no server-side revocation mean a reset cannot end
sessions on other machines, and re-seeding a user by name lets an old token authenticate against the
new row. If you cannot add revocation, record it as an accepted risk — do not describe reset as
though it signs everyone out.

## (b)(e) Secrets and keys

**[REQUIRED]** Confidentiality of stored data must be protected — (e) says *"such as by encrypting
… and by using other technical means"*, so encryption is one route, not the requirement. **Per-install
key generation is nowhere in the Regulation.** What is required is that the risk of the design you
chose is assessed and addressed.

**[WAY]** Generate secrets per installation. A key identical on every install is worth what the least
careful customer's machine is worth, and it is usually the cheapest way to close that risk — but a
documented alternative (hardware-backed storage, an operator-supplied passphrase, restricted file
permissions plus full-disk encryption as a stated commissioning condition) can satisfy (e) equally.

**Where a shared key is unavoidable it is not automatically a gap.** A key that ships in a browser
bundle provides no confidentiality however it is generated; a key that must open an export on another
installation cannot be per-install without breaking the feature. Those are design facts. Record them
as accepted risks with the compensating control and they are compliant; leave them undocumented and
they are a finding.

**How, when you do go per-install.**

- Generate on first use, store under a per-machine protected path (Windows DPAPI `LocalMachine`,
  macOS Keychain, Linux keyring or a root-owned 0600 file), **outside the folder an upgrade
  replaces**.
- Return `null` rather than throwing when the store is unusable so the caller can fall back — and
  **log the fallback loudly**, because a silent fallback restores the shared-key weakness invisibly.
- **Migration rule: read old, write new.** Accept the legacy shared key on read; only ever write with
  the per-install key. No conversion pass, so there is no moment where stored data is unreadable.
- **Never implement the fallback as "decrypt with the new key, catch, retry with the old one."**
  Measured over 3000 values in this repo: **13 (0.4%)** of wrong-key AES-CBC decrypts did **not**
  throw — PKCS7 unpadding succeeds whenever the last plaintext byte happens to be valid padding
  (~1 in 256). Those return garbage that then gets written back over the real credential. Two safe
  shapes instead:
  - **Tag the ciphertext** with a version prefix (`v2:`) and choose the key by *reading* it.
  - Or wrap **decrypt *and* validate** in the retry, so a garbage decrypt fails signature validation
    and falls through correctly.
- Where a value must be shipped to a browser bundle, it provides **no confidentiality** — do not rely
  on it, and document it as obfuscation rather than "fixing" it.
- Where a value must open on another installation (portable export archives), per-installing it
  breaks the feature. The correct fix is a **user-supplied passphrase with a derived key**, not a
  per-install key.

Reference: `Services/Security/InstallationKeyStore.cs`, `CredentialEncryptionKey`, `AccessTokenKeys`,
`JwtSigningKey`.

## (e) Confidentiality — transport and at rest

**In transit.** Bind HTTPS only. **Do not rely on an HTTP→HTTPS redirect** — not binding a plaintext
listener at all is strictly stronger, because there is no plaintext socket to intercept. Where media
protocols support TLS (RTSPS), use them and record what the fallback exposes.

**Response headers.** `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`,
frame protection, `Referrer-Policy`, `Permissions-Policy`, and a **Content Security Policy**.
Ship CSP in **report-only** first and promote to enforcing after a clean browser session — an
enforcing CSP that was never exercised breaks the app on a customer install.

**CORS.** A per-install configurable **allow-list**. `SetIsOriginAllowed(_ => true)` with
`AllowCredentials()` must not ship. If the frontend sends credentials globally you cannot simply drop
`AllowCredentials` — the fix is the allow-list, kept together with credentials.

**At rest.** Note the exact wording: confidentiality must be protected "**such as by** encrypting …
**and by using other technical means**". Encryption is one route, not the requirement itself. A
defensible position combines:

1. **Encrypt the database** (SQLCipher / TDE / equivalent) with a per-install, OS-protected key.
2. **Encrypt reversible field-level secrets** (device credentials, cloud tokens) with a **random IV
   per record**, stored alongside the ciphertext, with a version byte so legacy zero-IV values still
   read and upgrade on next write. A fixed or zero IV makes equal plaintexts produce equal
   ciphertexts — that is a real leak, not a theoretical one.
3. **Restrict the data folder ACL** at install time (remove `BUILTIN\Users` and `Authenticated
   Users`), so ordinary local accounts cannot read the database or recordings off disk.
4. **Require full-disk encryption at commissioning**, in the shipped instructions, as a requirement
   rather than a suggestion — it is what covers unencrypted recordings and logs, a stolen machine,
   and the GDPR Art 34(3)(a) argument.

**State the limits.** A key protected by machine-bound OS crypto still yields to an administrator of
that machine — inherent to any product that must decrypt its own data locally. Say so rather than
implying more.

**Key-loss warning.** A machine-bound key means a database that cannot survive a Windows reinstall or
being copied to another machine. Tell the customer to back up the **whole data folder**, never the
database file alone — and note the write-ahead-log corollary: a bare `File.Copy` of the main
database file backs up an older state. Use the engine's online backup API.

## (f) Integrity, and the corruption-reporting limb

(f) is about **runtime** integrity — what the product stores, transmits and processes. The
authenticity of the *distribution artifact* is Part II(7) (see [cra-vulnerability-handling](cra-vulnerability-handling.md)).

- **Path containment.** `Path.Combine(root, userValue)` **returns the second argument verbatim when
  it is rooted** — an absolute name silently escapes the container. Assert containment
  (`Path.GetFullPath(candidate).StartsWith(root)`) on every read, write and delete, in the single
  choke point rather than per call site. Reduce client-supplied names with `Path.GetFileName`.
  **Grep every `Path.Combine(` fed by request input before trusting a path layer.**
- **Zip-slip.** Archive libraries honour `..\` in entry names, and an archive password is no barrier
  (unencrypted entries skip decryption). Resolve every entry against the destination before
  extraction — this is the caller's job, not fixable by upgrading the library.
- **Transactional writes** on import paths, with a pre-write backup.
- **Corruption reporting is a separate obligation and is usually unmet.** Detect corruption on the
  paths where you already read back what you wrote — recorded media segments, exports, config
  import — and **surface it to an operator** rather than failing silently or serving damaged data.
  Encryption does not give you this: SQLCipher-style encryption is confidentiality, not
  authenticated integrity.

## (h)(j) Availability and attack surface

- **Rate-limit authenticated endpoints too**, not just anonymous ones. A body-size ceiling is not a
  request-rate ceiling.
- **Keep a global request body cap.** If the framework's cap is disabled, every buffering endpoint
  needs its own explicit limit (this repo: 100 MB on the command endpoint, which fully buffers to
  bind).
- **Bound every listener.** A LAN-exposed message broker or streaming port needs connection and
  concurrency limits.
- **Prefer removing surface to mitigating it.** Anonymous token-based provisioning here was deleted
  rather than hardened; that closes the class, not the instance.
- Anonymous routes must be **read-only** and rate-limited per client.
- **Resilience counts too**: supervise child processes, reconnect with capped backoff, use socket I/O
  timeouts so a silent-but-open source cannot hang the pipeline, and make retention prunes
  best-effort so they never abort the recorder.
- If the service binds `0.0.0.0` and the installer opens firewall ports, that is an **accepted risk**
  with a compensating control (trusted segmented network), not an absent one — write it down and
  put it in the Annex II security-environment section.

## (k) Exploitation mitigation

- **No polymorphic deserialization.** Never enable `TypeNameHandling` / arbitrary `$type` resolution.
  Resolve a discriminator string to a **known subclass** only.
- **No dynamic code execution on request input.** A scripting engine's reference list is not a
  sandbox; corelib is always bound and reflection reaches everything. If a feature compiles or
  evaluates user strings, remove it.
- **A dead-looking endpoint says nothing about its handler.** Controller actions here threw
  `NotImplementedException` while the handlers stayed registered in a command registry and were
  reachable through a generic dispatch endpoint. Check the registry, not the controller.
- Parameterised queries only; no string-built SQL. Whitelist user-supplied *field names* against
  real properties.
- Run the service under a **least-privilege account**, not LocalSystem.
- Build arguments for external processes as a **token list**, never a concatenated string, and
  restrict URI schemes you pass to media/HTTP clients (argument injection and SSRF).

## (l) Activity logging — and its opt-out

Recording rules are in [gdpr-personal-data](gdpr-personal-data.md) §8. The CRA-specific limbs:

- The trail must exist **and** the deploying customer must be able to **turn it off** (that is the
  "user" the clause means).
- Disabling must itself be written to the trail first, so the gap explains itself.
- Default **on** for a fresh installation.
- **Logging is a sensitive-data sink** — three traps worth encoding as rules:
  - Exception types that serialise the whole *command* into the message will log any secret field
    verbatim. Maintain a redaction list (or attribute) and add to it when adding a command with a
    secret.
  - A frontend logger configured with a server logging URL POSTs whatever you pass it. Log messages
    and status codes, **never response bodies**.
  - Request-logging middleware can attach every header, including `Authorization`. Redact at the
    source; do not rely on an output template that happens not to render properties, and do not add
    `{Properties:j}` to a template assuming the enrichers are safe.

## (b)(m) Reset, deletion and secure transfer

Three distinct things, and they are routinely conflated:

| Action | Leaves behind | Satisfies |
|---|---|---|
| **Reset to original state** | A working, as-installed installation: schema current, baseline data seeded, no customer data | (b) |
| **Permanent wipe / decommission** | Nothing — database, media, indexes, exports, logs and the key store all removed | (m) |
| Ordinary delete | A reversible, soft-deleted row | Neither |

- Reset may deliberately preserve the acting administrator's account so they are not locked out of
  the product they still have to run — which is exactly why **it cannot be cited for (m)**.
- The wipe belongs on the **uninstaller**, off by default: an upgrade must never destroy customer
  data, and whether the data may be deleted is the controller's decision, not the vendor's.
- A file delete is not a secure overwrite. Storage-level erasure on disposal is a **commissioning
  instruction to the customer**, not something the product performs — put it in Annex II 8(d).
- **Secure transfer limb:** where data can be moved to another product, the transfer must be secure.
  A passphrase-encrypted configuration export satisfies it. A plain-JSON subject export delivered
  over HTTPS is defensible (the recipient is the subject or the controller) but must be a **stated
  decision**, not an omission.

## (c) Update notification

Declining automatic installation is legitimate for on-prem software — operators control change
windows, and the clause allows it via "where applicable". **It does not discharge the separate limb
requiring notification that an update is available.** Without it an operator only learns of a
security update out of band.

If the product otherwise makes no outbound calls, the check introduces one: make it
**disableable for air-gapped installations** without disabling anything else, and say so in the docs.

## Verification checklist before a release

- [ ] `grep` for hardcoded keys, passwords and connection strings in shipped assemblies
- [ ] `grep Path.Combine(` — every request-derived path resolves inside its root
- [ ] `grep TypeNameHandling` — no hits
- [ ] Only HTTPS endpoints bound; headers present on a real response
- [ ] CORS allow-list configurable, not reflect-any-origin
- [ ] Login throttling demonstrably fires (test it, do not read it)
- [ ] Audit trail written to its own sink with its own retention, opt-out present and audited
- [ ] Reset, wipe and per-subject erase all exist and are distinct
- [ ] Annex I table updated with Met / Partial / Gap and the reason — see
      `compliance/cra-annex-i-risk-assessment.md` for the format

---

*Legal facts here were verified 2026-08-20. Dates, category lists, standards and national
positions move — re-verify against the official source before relying on one, and never quote a date
from memory. See the Freshness section of [eu-regulation-map](eu-regulation-map.md) for what is volatile and where to
check it. If you find something has changed, correct this file in place.*
