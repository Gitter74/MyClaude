# Check catalogue

Run only the domains the profile marked applicable. Patterns are ripgrep syntax for the `Grep` tool;
the .NET/Angular/Windows spellings are examples — translate to the project's stack.

Each check: **what** · **how** · **what a hit or a miss means** · **clause** · **default priority**
(raise or lower it with the deployment modifier from profile answer B2).

---

## 1. Secrets and keys — [secure-by-default-product](../secure-by-default-product.md)

| # | Check | How | Reading |
|---|---|---|---|
| 1.1 | Hardcoded secrets in shipped code | `(?i)(password\|secret\|apikey\|api_key\|private_?key\|connectionstring)\s*=\s*"[^"]{8,}"` plus the config/settings classes by name | Any literal that ships to a customer is a shared secret. **High** if it signs tokens, encrypts data or authenticates; **Medium** if it is transport obfuscation and documented as such |
| 1.2 | Per-install key generation | Look for a key store: DPAPI, Keychain, keyring, `ProtectedData`, `LoadOrCreate`, a `Keys` folder | Absent → every install shares the same key; a compromise of one is a compromise of all. **High** |
| 1.3 | Keys survive upgrade | Is the key path inside the folder the installer replaces? | Inside → an upgrade destroys the key and the data with it. **High** |
| 1.4 | Key-migration shape | `catch` around a decrypt followed by a retry with another key | Present → the 0.4% silent-wrong-decrypt bug. Needs a version tag on the ciphertext instead. **High** |
| 1.5 | Frontend-shipped keys | Search the web bundle for key constants | Present → provides no confidentiality. **Medium**, and it must be documented as obfuscation, not fixed by rotating it |

## 2. Authentication — [secure-by-default-product](../secure-by-default-product.md), [gdpr-personal-data](../gdpr-personal-data.md)

| # | Check | How | Reading |
|---|---|---|---|
| 2.1 | Password KDF and parameters | Find the hasher: `Rfc2898DeriveBytes\|Pbkdf2\|Argon2\|BCrypt\|scrypt\|SHA1\|MD5` | SHA-1/MD5/low iterations → **High**. PBKDF2-SHA256 <600k → **Medium**. Absent version byte → **Medium** (blocks future strengthening) |
| 2.2 | Fixed-time comparison | `FixedTimeEquals\|constant_time\|hmac.compare_digest` near verification | Missing → **Low/Medium** depending on exposure |
| 2.3 | Brute-force protection | `lockout\|throttl\|RateLimit\|AddRateLimiter\|failed.*attempt` **and** read the auth endpoint | No hits on the auth path → **High** if reachable beyond loopback |
| 2.4 | Failures surfaced to an operator | Does anything read the lockout/failure state into a UI or alert? | Log-file only → the "report on possible unauthorised access" limb is half met. **Medium** |
| 2.5 | Default / seeded credentials | Seeder and installer custom actions; `MustChange`, `IsFirstLogin`, seeded account passwords | A known password on a network-reachable install → **High**. Random per-account with a forced change → acceptable, but must appear in the shipped risk section |
| 2.6 | Session revocation | Token validation path; look for a revocation list, short lifetimes, refresh handling | None + long-lived tokens → **Medium**, and it makes "reset signs everyone out" a false claim |
| 2.7 | Authorisation bypasses | `IsApplication\|IsSuperAdmin\|isAdmin` early-returns in filters and permission checks | A bypass that skips per-permission checks → **Medium/High** by reachability. Check the *filter*, not just the helper |

## 3. Transport and web surface — [secure-by-default-product](../secure-by-default-product.md), [cookies-and-tracking](../cookies-and-tracking.md)

| # | Check | How | Reading |
|---|---|---|---|
| 3.1 | Plaintext listener | Kestrel/endpoint config, `UseUrls`, `listen`, certificate config | Any bound HTTP endpoint → **High** (a redirect is not equivalent) |
| 3.2 | Security headers | `X-Content-Type-Options\|X-Frame-Options\|Referrer-Policy\|Permissions-Policy\|Content-Security-Policy\|Strict-Transport-Security` | Missing set → **Medium**. CSP report-only → **Low** (validate, then enforce) |
| 3.3 | CORS | `SetIsOriginAllowed\|AllowAnyOrigin\|Access-Control-Allow-Origin` | Reflect-any-origin with credentials → **High** if a browser client exists; the fix is a configurable allow-list, not dropping credentials |
| 3.4 | Bind address and firewall | `0\.0\.0\.0\|::` in endpoint config; installer firewall rules | `0.0.0.0` + installer-opened ports is a legitimate model, but must be an **accepted risk in the shipped documentation**, not silent. **Medium** if undocumented |
| 3.5 | Anonymous endpoints | `AllowAnonymous\|@Public\|permitAll` | Each one: is it read-only, rate-limited, and does it touch tenant data? Write-capable anonymous route → **High** |
| 3.6 | Request-size and rate ceilings | `MaxRequestBodySize\|RequestSizeLimit\|AddRateLimiter` | Global cap disabled with no per-endpoint limit on a buffering endpoint → **Medium/High** |

## 4. Data at rest — [secure-by-default-product](../secure-by-default-product.md), [gdpr-personal-data](../gdpr-personal-data.md)

| # | Check | How | Reading |
|---|---|---|---|
| 4.1 | Database encryption | SQLCipher/TDE/equivalent, and whether the key is actually engaged | Linked-but-not-engaged is a real failure mode — verify it takes effect, do not trust the dependency. **Medium/High** by data sensitivity |
| 4.2 | Field-level encryption and IVs | `AES\|Aes.Create\|CipherMode`, and whether the IV is random per record | Fixed or zero IV → equal plaintexts give equal ciphertexts. **Medium** |
| 4.3 | Media and log encryption | Where recordings/exports/logs are written | Unencrypted is defensible **only** with the compensating controls written down: folder ACLs plus full-disk encryption stated as a commissioning requirement. Undocumented → **Medium** |
| 4.4 | Folder ACLs at install | Installer permission actions | Data folder readable by ordinary local users → **Medium** |
| 4.5 | Backup guidance | Docs; and whether a write-ahead-log sidecar exists | Guidance to copy the database file alone → silently backs up an older state. **Low/Medium** |

## 5. Personal data and data-subject rights — [gdpr-personal-data](../gdpr-personal-data.md)

| # | Check | How | Reading |
|---|---|---|---|
| 5.1 | PII field census | Read the user/person entities; look for `NationalNumber\|SSN\|IdentityCard\|PassportNumber\|BirthDate\|Nationality\|PlaceOfBirth\|Address` | A government identifier → **High**, usually removable outright. Any field with no purpose in the inventory → **Medium** |
| 5.2 | Empty PII-shaped tables | Entities with no write path and no UI | Holding a PII-shaped table nobody fills is itself a minimisation problem. **Medium** |
| 5.3 | Per-subject export | A command/endpoint exporting one named person | Absent → **High** (Arts 15/20). Present but exporting the password hash → **Medium** defect. Present but reading mapped navigations instead of explicit projections → silently exports blanks, **Medium** |
| 5.4 | Hard erasure | An erase path distinct from soft delete | Only a soft delete → **High** (Art 17). Present but not ignoring the soft-delete filter → leaves PII behind, **High** |
| 5.5 | Historical snapshots | Change-history / audit-snapshot tables, and whether removed fields are stripped on export | A dropped column whose value survives in frozen JSON → **Medium** |
| 5.6 | Restriction of processing | `restrict\|IsRestricted\|processing_restriction` | Absent → **Medium** (Art 18). Deactivation offered as the answer → still a gap |
| 5.7 | Retention enforcement | The background job that reads the retention setting and deletes | Setting with no enforcer → **High**. Unbounded default → **Medium** |
| 5.8 | Audit trail | A dedicated sink for auth, export, erasure, media access, with its own retention | Absent → **Medium/High**. Present but PII written into the trail → **Medium** defect. No opt-out → **Medium** (CRA Annex I(2)(l)) |

## 6. Integrity and injection — [secure-by-default-product](../secure-by-default-product.md)

| # | Check | How | Reading |
|---|---|---|---|
| 6.1 | Path traversal | `Path.Combine\|path.join\|os.path.join` fed by request input | No containment assertion → **High**. Remember a rooted second argument replaces the root entirely |
| 6.2 | Archive extraction | `ExtractAll\|ZipFile.Extract\|tar.extract` | No per-entry destination validation → zip-slip, **High** |
| 6.3 | Unsafe deserialization | `TypeNameHandling\|BinaryFormatter\|pickle.loads\|yaml.load\b` | Any hit → **High** |
| 6.4 | Dynamic code execution | `CSharpScript\|Roslyn.*Scripting\|eval(\|exec(\|Function(` on request input | Any hit → **High**. Check the handler registry, not just the controller — a dead-looking endpoint can still be dispatched |
| 6.5 | SQL | `FromSqlRaw\|ExecuteSqlRaw\|SqlCommand\|string.Format.*SELECT\|f"SELECT` | Raw SQL on a request path → **High**; parameterised ORM use is fine |
| 6.6 | External process arguments | Process/exec calls built by string concatenation | Argument injection; also restrict URI schemes passed to media/HTTP clients (SSRF). **High** if request-controlled |
| 6.7 | Corruption reporting | `checksum\|hash.*verif\|integrity\|CRC` on stored-artifact read paths | Nothing detects or surfaces corruption → **Medium** (Annex I(2)(f), the limb almost everyone misses) |

## 7. Logging as a data sink — [secure-by-default-product](../secure-by-default-product.md), [gdpr-personal-data](../gdpr-personal-data.md)

| # | Check | How | Reading |
|---|---|---|---|
| 7.1 | Request/response bodies logged | Logger calls taking a result object; frontend loggers with a server URL | Bodies in logs → **Medium**; a frontend logger POSTing objects to the server is a disclosure, not a dev convenience |
| 7.2 | Headers logged | Request-logging middleware and its enrichers | `Authorization` captured → **High** if a structured sink ships it anywhere |
| 7.3 | Secrets in exception messages | Exception types that serialise the whole command/request | A redaction list that a new secret-bearing command was not added to → **Medium** |
| 7.4 | Log retention | Sink configuration | Unbounded → **Medium**; audit trail rolling as fast as operational logs → **Medium** |

## 8. Build, dependencies and updates — [cra-vulnerability-handling](../cra-vulnerability-handling.md)

| # | Check | How | Reading |
|---|---|---|---|
| 8.1 | Dependency scanning | CI config: `NuGetAudit\|npm audit\|pip-audit\|dependency-check\|osv-scanner` | Absent → **High**. Present but not failing the build → **Medium** |
| 8.2 | SBOM | `cyclonedx\|spdx\|sbom` in CI | Absent → **High** (Annex I Part II(1)). Present but missing an artifact (mobile app, installer) → **Medium** |
| 8.3 | Native/vendor binaries | Inventory the shipped `.dll`/`.so`/`.dylib` that no package manifest lists | Unscanned vendor binaries → **High**; they are usually the oldest code shipped. Report coverage honestly: no CPE means *not searchable*, not *not vulnerable* |
| 8.4 | Suppressions | `NuGetAuditSuppress\|audit-resolve\|# nosec\|ignore` files | A suppression with no recorded reason and evidence → **Medium**, and it undermines the whole gate |
| 8.5 | Code signing | `signtool\|Trusted Signing\|codesign\|jarsigner\|notarize` in the pipeline | Absent for a downloadable installer → **High**, and it has purchase lead time, so it starts first |
| 8.6 | Update notification | Anything that checks for or announces a newer version | Absent → **Medium** (Annex I(2)(c), independent of auto-install). Must be disableable for air-gapped installs |
| 8.7 | Servicing path | Whether the release trigger allows a patch from an old tag | No route to ship a security fix without feature change → **Medium**, or Optional if the single stream is justified in writing |

## 9. Disclosure and reporting readiness — [cra-vulnerability-handling](../cra-vulnerability-handling.md)

| # | Check | How | Reading |
|---|---|---|---|
| 9.1 | `SECURITY.md` | Repo root | Absent → **Medium** (Annex I Part II(5)) |
| 9.2 | `security.txt` | `.well-known/security.txt` served by the product or site; check `Expires` | Absent → **Medium**. Expired → **Medium**, it is a dead contact |
| 9.3 | Contact monitored | Ask; cannot be grepped | Unmonitored inbox → **High** against a 24-hour clock |
| 9.4 | Named incident owner + backup | Ask | Absent after 11 Sep 2026 → **High** |
| 9.5 | Advisory history | `compliance/advisories/`, release notes | Fixes shipped with no advisory → **Medium**; advisories naming only the fixed version → **Medium** defect |

## 10. Shipped documentation — [cra-conformity-documentation](../cra-conformity-documentation.md)

| # | Check | How | Reading |
|---|---|---|---|
| 10.1 | Annex II information exists | The nine items | Absent → **High** (mandatory, and routinely missing entirely) |
| 10.2 | It **accompanies** the product | Is it served by the install or shipped in the package? | Repo-only → **Medium**; the clause requires it to reach the operator |
| 10.3 | Placeholders | `\[OWNER\]\|TODO\|TBD` in customer-facing documents | Unfilled placeholder that gets served → **Medium**, and it must fail loudly (startup warning), not silently |
| 10.4 | Known risks disclosed | Section 5 against the findings of this audit | Any High finding not disclosed there → **High**; concealment defeats the clause |
| 10.5 | Classification memo, Annex I mapping, technical file, DoC | `compliance/` or equivalent | Each absent → **Medium** now, **High** as Dec 2027 approaches. DoC signed with a known unmet requirement → **High** |

## 11. Cameras *(only if section F applied)* — [video-and-camera-rules](../video-and-camera-rules.md)

| # | Check | Reading |
|---|---|---|
| 11.1 | Retention bounded, enforced, two limits (age + size) | Unbounded or unenforced → **High**; footage is the most sensitive store in the product |
| 11.2 | Default inside the strictest legal ceiling | Default over a month where a camera-law regime applies → **Medium** |
| 11.3 | Playback/download/export audited | Unaudited access to footage → **Medium/High** |
| 11.4 | Any face/person/emotion analysis | Present → **High**, and check [ai-act-gate](../ai-act-gate.md) Q2 before anything else |
| 11.5 | Audio capture | Enabled by default → **Medium**; audio is treated as more intrusive than video |
| 11.6 | Customer guidance for each deployment country | Absent → **Medium**; camera deployments fail on paperwork, not code |

## 12. AI *(only if section G applied)* — [ai-act-gate](../ai-act-gate.md)

| # | Check | Reading |
|---|---|---|
| 12.1 | A recorded triage decision per AI-shaped feature | Absent → **High**; the record *is* the compliance artifact |
| 12.2 | Any Art 5 prohibited practice | Present → **High**, hard stop, the feature does not ship |
| 12.3 | Analysis whose subject is a person | → Annex III(4) worker-management risk. **High** until triaged |
| 12.4 | Output wired to a safety function | → the machinery high-risk route. **High** |
| 12.5 | Art 50 disclosure where content is generated or a chat interface exists | Absent → **Medium** (binding since 2 Aug 2026) |

## 13. Web storage and telemetry *(only if section H applied)* — [cookies-and-tracking](../cookies-and-tracking.md)

| # | Check | How | Reading |
|---|---|---|---|
| 13.1 | What is written before consent | `localStorage\|sessionStorage\|document.cookie\|indexedDB`; verify in a browser with an empty profile | Anything non-essential before a choice → **High** |
| 13.2 | Analytics SDK gating | Whether the script loads before consent | Loading and only withholding reports → **High**; the identifier is already dropped |
| 13.3 | Third-party asset hosts | Bundle and templates for external origins | Fonts/maps/scripts from a CDN → **Medium**; self-host is usually free |
| 13.4 | Consent record | Storage of choice, timestamp, version | Absent → **Medium**; you must be able to demonstrate consent |
| 13.5 | Desktop telemetry defaults | Config defaults and the opt-out | On by default, or not individually disableable → **Medium** |

---

## The severities below are triage, not verdicts

Each row's priority says **how much to worry**, not **whether it breaches a clause**. Many of these
checks look for a deviation from good practice that the Regulation does not itself require —
a fixed IV, a shared key, a missing MFA, a service running with more privilege than it needs.

**Before any row becomes a finding, run the three questions in [method.md](method.md)**: name the
clause, check whether the clause allows another route, and check whether a compensating control is
documented. A row that fails a check but passes those three questions is a **recommendation**, not a
gap, and is reported as such.

## Reporting a check

```
[ID] Title
Priority: High | Medium | Low | Optional        Type: Engineering | Owner action
Requirement: <exact clause>
Status: Gap | Partial | Unverified
Evidence: path/to/file.cs:123 — <what is there>
          or: grep-verified, pattern `X`, scanned `src/**`, no hits
Impact: <one sentence: what actually goes wrong>
Fix: <two or three concrete lines>
Effort: S | M | L        Blocks: <what this holds up>        See: <rule file>
```

**Unverified is a legitimate status.** Use it when the check needs a running system, a browser
session, a build log or knowledge the repo does not hold — and say what would settle it. A guessed
**Met** is the only outcome that actively causes harm.
