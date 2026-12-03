---
name: Team-Codesys--aut-libs
description: Alles over onze Automotion AUT_*-bibliotheken voor Machine Expert - catalogus per lib, verpakking en release, het AUT-foutsysteem (fbError) en de gelaagde motion/ATV-structuur met PD- en M2xx-varianten.
when_to_use: 'Bij werk aan een AUT_*-lib: wat ze doet, versie/ReleaseNotes/fixed vs placeholder, fbError/ClearError/SOURCES-id, PD/M2xx-variant, "Unexpected token ''(*''", "PRG_IFSercos not defined".'
---

# Automotion-bibliotheken (AUT_*)

Router naar de bladen over onze `AUT_*`-libs. De MCP-mechaniek om een lib te openen/bouwen/installeren staat in [[Team-Codesys--mcp]]; ST-stijl in [[Team-Codesys--programming]], namen in [[Team-Codesys--naming-conventions]].

## Regels die altijd gelden

- **Lees eerst de pagina van de lib** (`references/libraries/<AUT_Naam>.md`) voor je eraan werkt.
- **Bestandsnaam:** `AUT_<Naam>_V<major.minor.sp.patch>_ME2.2.2.library` (geen `_ME22`/`_ME222`).
- **Versie-bump = +1 service pack** (`1.0.1.7 → 1.0.2.0`), enkel bij een echte wijziging. Het versienummer leeft op **3 plaatsen**: bestandsnaam, project-properties (`SetProjectMetadata`), en de `Library Information`-functies (volgen automatisch).
- **Fixed vs placeholder:** zuster-`AUT_*`-libs en Schneider *applicatie*-libs = **fixed** versie (nieuwste in de repo); niet-forward-compatible Schneider *systeem*-libs (Standard, SysFile, SysMem, CAA File, Visu-libs, …) = **placeholder**.
- **ReleaseNotes-POU** heet exact `ReleaseNotes`: declaratie = korte klantensamenvatting, body `(* … *)` = volledige interne notes met `(TG DD/MM/YYYY)`. Elke versie in **beide**. Geen geneste `(* *)` in de body (breekt de compile).
- **Foutsysteem:** elke FB die via `fbError` een fout opwerpt, roept op zijn eigen reset-punt `fbError.ClearError()` aan. Het latch-gedrag is versie-afhankelijk (AUT_Error 1.0.1.9: geen latch, `q_xErrorSet` wordt nooit TRUE) - lees `error-system-core.md` voor je erop steunt.
- **Gedeelde hoofdcode** (`AUT_Motion`/`AUT_ATV`) blijft byte-identiek tussen PD en M2xx; een M2xx-variant maak je vanuit M2xx als basis, nooit door PD te klonen.
- Visualisatie-fouten bij het bouwen mag je negeren.
- **Onderhoud:** migreer/wijzig je een lib, ken je een SOURCE-id toe of valt er een per-lib beslissing, werk dan `catalog.md` + de pagina in `libraries/` bij; een nieuwe grote lib krijgt een eigen pagina, gelinkt vanuit `catalog.md`.

## Referenties

| Bestand | Lees wanneer |
|---|---|
| [references/catalog.md](references/catalog.md) | Je wil weten welke libs er zijn, of per lib namespace, error-source-ID, foutaanpak (full/bridge/method-return/consumer/none) en versie. |
| `references/libraries/<AUT_Naam>.md` | Je gaat aan één lib werken of moet weten hoe ze intern in elkaar zit (20 pagina's: AUT_Error, AUT_Trajectories_PD, AUT_SimpleRobot_PD, AUT_Template_M2xx, AUT_MultiCarrier, AUT_MPF, motion/ATV-stack, …). |
| [references/conventions.md](references/conventions.md) | Een lib aanmaken, versioneren, uitbrengen of uniform maken: ReleaseNotes (geneste-comment-fix, aangehechte ReleaseNotes.txt migreren, dubbele/lege ReleaseNotes), fixed/placeholder-lijsten. |
| [references/conventions-background.md](references/conventions-background.md) | Volledige achtergrond bij de conventies (naming, versioning, Library Information, cross-references, uniformity scope, build). |
| [references/error-system-core.md](references/error-system-core.md) | Foutafhandeling in een lib toevoegen/wijzigen: SetError/ForwardError, juiste ClearError-punt per FB-vorm, ERRORSTRING, migratiepatroon, bridge, method-return, broncode-analyse AUT_Error 1.0.1.9/1.0.1.10 en FB_Error2. |
| [references/error-system.md](references/error-system.md) | Diepere API-details, de SOURCES-registry (nieuwe id toekennen), migratievarianten en -recept, coexistence. |
| [references/error-system-in-project.md](references/error-system-in-project.md) | Het foutsysteem in een **project** gebruiken (centrale error-handler, eigen projectfouten, lib-fouten doorgeven). Engelstalig. |
| [references/structure.md](references/structure.md) | Werk aan de motion/ATV/drive-stack: het drieluik Shared + hoofdcode + platform-addon, M2xx-variant genereren, declaratie-pragma-valkuil, ATV-reconciliaties (`_sIPAddress`, `PRG_IFSercos`). |
| [references/structure-shared-folder-reconciliation.md](references/structure-shared-folder-reconciliation.md) | De gedeelde map tussen PD en M2xx gelijk trekken: het uitgewerkte verloop van de reconciliatie. |

De motion-libs **gebruiken** in een project (as-FB, CONFIG/CMD/STAT, init, commando's): [[Team-Codesys--motion]].

Versies vergelijken / change-report: [[Team-Codesys--tools]] → references/version-compare.md. Placeholders lezen/converteren via de MCP: [[Team-Codesys--mcp]] → references/library-references.md.

---
*Versie 1.0.2 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
