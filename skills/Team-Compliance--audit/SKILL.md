---
name: Team-Compliance--audit
description: 'EU-compliance audit van een softwareproduct of een door ons geprogrammeerde machine (CRA, GDPR/ePrivacy, AI Act, camera''s, Machinerichtlijn) — code scannen, dan enkel open vragen; levert profiel en gap-rapport.'
when_to_use: '"Zijn we compliant", CE-markering, klantvragenlijst security/privacy, of vóór code die accounts, persoonsgegevens, camera''s, telemetrie of AI raakt. Scope: gdpr, cra, ai, cameras, web, plc, triage.'
---

# Compliance-audit

Twee soorten werk, en ze delen dezelfde regelbestanden:

1. **Een audit draaien** — scannen, een handvol vragen stellen, een gap-rapport schrijven.
2. **Eén regel opzoeken** vóór je code schrijft. Dan draai je geen audit: je opent het
   regelbestand uit de tabel onderaan en volgt het. Dat kost een minuut, geen sessie.

## Scope kiezen uit het argument

| Argument | Wat het doet | Methode |
|---|---|---|
| *(niets)* | Volledige productaudit: recon → vragen → profiel → scan → rapport | `rules/audit/method.md` |
| `triage` | **Stopt na fase 2.** Alleen welke regelgeving überhaupt van toepassing is. Laat een profiel achter dat elke latere run hergebruikt | idem |
| `gdpr` | Persoonsgegevens, grondslag, minimalisatie, bewaartermijnen, betrokkenenrechten, verwerkers, doorgifte | idem, scope `gdpr` |
| `cra` | Classificatie, Annex I in de code, SBOM, kwetsbaarhedenbeheer, veilige updates, technisch dossier | idem, scope `cra` |
| `ai` | Elke inference-achtige feature opsporen en door de AI Act-gate halen | idem, scope `ai` |
| `cameras` | Camera's, video, audio: juridisch regime, bewaarplafonds, toegangslogging, biometrische rode lijnen | idem, scope `cameras` |
| `web` | Client-side opslag, analytics, third-party assets, consent, desktop-telemetrie, crash reports | idem, scope `web` |
| `plc` | **Een machine die we geprogrammeerd hebben**, niet een codebase | `rules/plc-audit/method.md` |

`cra` en de volledige audit accepteren daarnaast `quick`, `security`, `build` of `docs` om
verder te versmallen; de scopetabel in `rules/audit/method.md` beschrijft wat elk uitsluit.

`plc` vraagt de machine- of projectnaam als argument (`plc lijn-3`). Zonder naam kan die audit
niet: hij gaat over één levering, niet over "het bedrijf".

## Vraag zo weinig mogelijk

Een audit die na zes vragenrondes wordt afgebroken, levert niets op. **Tien vragen die
beantwoord worden zijn meer waard dan veertig die dat niet worden.** Daarom:

**Scan altijd eerst.** Fase 0 van de methode is niet optioneel en niet "een paar minuten
lezen": je vult er een conceptprofiel mee in. Pas wat overblijft wordt gevraagd.

**Eén ronde.** Standaard precies één `AskUserQuestion`-oproep, hoogstens vier vragen. Een
tweede ronde alleen als een antwoord een tak opent die er niet was (er blijken camera's,
AI of een mobiele app te zijn) — niet om details op te halen die het rapport enkel kleuren.

**Toon eerst wat je al weet.** Zet je conclusies uit de code in een compacte tabel en vraag
om correcties. Iets rechtzetten kost de gebruiker één regel; een blinde vraag kost een hele
gedachtegang. Zeg er expliciet bij dat elke optie ook vrij ingevuld mag worden.

**Vraag nooit wat de repo kan vertellen.**

| Uit de code te halen — dus niet vragen | Enkel de mens weet dit |
|---|---|
| Vorm: installer, server, web-app, mobiele app | Wordt het in de EU op de markt gebracht, en commercieel? |
| Accounts, wachtwoordhashing, tokens, rollen | Wie zijn de gebruikers: consumenten, bedrijven, enkel intern? |
| Welke velden persoonsgegevens bevatten | Vervult het een beveiligingsfunctie uit Annex III? |
| Uitgaande endpoints, analytics, crash reporting | Kan support in de praktijk bij klantdata? |
| Client-side opslag, cookies, third-party assets | Wordt er buiten de EER verwerkt? |
| Camera-, audio-, ML- of LLM-code | Welke ondersteuningsperiode is er beloofd? |
| CI, signing, SBOM, bestaande artefacten | Contractuele bewaarafspraken |

**Bestaat `compliance/audit/profile.md` al, vraag dan niets** wat daarin staat — enkel wat
sinds die datum veranderd is.

## Waar het resultaat landt

In de **repo of het project waaraan je werkt**, niet in deze skill:

- `compliance/audit/profile.md` — het profiel, hergebruikt door elke latere run
- `compliance/audit/gap-report-<datum>.md` — de bevindingen, met scope in de header en elk
  niet-gescand domein onder "Not covered"
- `compliance/audit/machines/<project>/audit-<datum>.md` — voor `plc`, één map per machine
  (bevindingen volgen de levensduur van de machine, 20–30 jaar, niet die van het project)

## De regelbestanden

Deze zeggen wat de **regel** is en hoe je hem implementeert. Open het bestand dat past bij
wat je aanraakt; ze staan naast deze skill onder `rules/`.

| Wat je feature raakt | Bestand |
|---|---|
| accounts, wachtwoorden, secrets, keys, listeners, encryptie, logging, verwijdering, updates | `rules/secure-by-default-product.md` |
| elk veld over een persoon, exports, bewaartermijnen, audit trails, supporttoegang | `rules/gdpr-personal-data.md` |
| een dependency, vendorbinary of de releasepijplijn | `rules/cra-vulnerability-handling.md` |
| camera's, video, audio | `rules/video-and-camera-rules.md` |
| analytics, client-side opslag, telemetrie, crash reports | `rules/cookies-and-tracking.md` |
| een release naar EU-klanten | `rules/cra-conformity-documentation.md` |
| inference, predictie, anomaliedetectie, scoring, aanbevelingen, een AI-dienst van derden | `rules/ai-act-gate.md` |
| machineveiligheid, ISO 13849, substantiële wijziging | `rules/machinery-regulation.md`, `rules/safety-software-lifecycle.md` |
| controller- en netwerkhardening bij een klant | `rules/ot-security-baseline.md` |
| **"zeg gewoon wat we minimaal moeten hebben"** | `rules/minimum-checklist.md` |
| weet je niet welke van toepassing is | `rules/eu-regulation-map.md` |

## Twee dingen die niet mogen verwateren

**Data en deadlines hercontroleren.** De regelbestanden dragen een verificatiedatum. Elke
datum, drempel of categorielijst die een prioriteit bepaalt, wordt aan het begin van de audit
opnieuw tegen de officiële bron gecheckt — niet uit het bestand overgenomen en zeker niet uit
het geheugen. Een verouderde deadline levert een zelfverzekerd verkeerd kritiek pad op.

**Niet doen alsof je gescand hebt.** Bij een productaudit draagt elke bevinding haar bewijs
(`bestand:regel`, of de grep die niets vond) en een status **Gap**, **Partial** of **Unverified**
(`rules/audit/method.md`, fase 3–4). Bij `plc` draagt elke bevinding daarnaast haar bewijsbasis:
**Seen** (artefact gezien), **Stated** (iemand zei het) of **Missing** (`rules/plc-audit/method.md`):
Schneider-projecten staan zelden in een repository. En waar statische analyse het niet kan
afmaken — consentgedrag heeft een browser met een leeg profiel nodig — markeer je
**Unverified** met erbij wat het wél zou beslissen.

---
*Versie 1.0.1 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
