# Structuur van de Automotion motion/drive-libraries

Hoe de gelaagde motion-libs in elkaar zitten en hoe je platformvarianten genereert. Verpakking/versie: [conventions.md](conventions.md). Foutsysteem: [error-system-core.md](error-system-core.md). MCP-mechaniek voor het overzetten van objecten: [[Team-Codesys--mcp]] → `references/objects-and-visualisations.md`.

## Het "drieluik"

De motion-stack is gelaagd in drie soorten libs:

1. **`AUT_Motion_Shared`** — de low-level gedeelde bibliotheek (basisobjecten waar de rest op steunt).
2. **`AUT_Motion_<platform>`** (bv. `AUT_Motion_PD`, `AUT_Motion_M2xx`) — per hardware-familie. Elk bestaat uit:
   - de **gedeelde `hoofdcode`-map** (`AUT_Motion`, resp. `AUT_ATV` voor de ATV-stack) — dit is identiek tussen platformvarianten;
   - een **platform-addon** (`AddOn_Motion_PD` / `AddOn_Motion_M2xx`) — platform-specifiek;
   - root/DataTypes-GVLs.

Zelfde patroon voor de ATV-stack (`AUT_ATV_Shared`-rol via Motion_Shared + `AUT_ATV_PD` / `AUT_ATV_M2xx`).

**Doel van de addon:** een **dummy** leveren wanneer een lib of functie niet bestaat voor die hardware. Zo kan de gedeelde hoofdcode identiek blijven over platformen, terwijl elk platform z'n eigen library-manager en addon houdt.

- **PD** = Schneider PacDrive (LMC).
- **M2xx** = Modicon M2xx-controllerfamilie.

## Een M2xx-variant genereren (het recept)

⚠️ **Kloon PD NIET** om M2xx te maken — dan sleep je PD's library-manager mee in M2xx, en dat is net verkeerd (bepaalde libs zijn nodig voor PD, andere voor M2xx; de addon is er net om te dummy'en wat het platform mist).

**Correcte methode: houd de M2xx-versie als BASIS** (zo blijven z'n library-manager + addon behouden) **en kopieer PD's gedeelde `hoofdcode`-map erin:**

1. Open de officiële M2xx-lib.
2. **Verwijder** de oude gedeelde map (`AUT_Motion` / `AUT_ATV`) in M2xx (`obj.remove()`).
3. **Kopieer PD's gedeelde map erin** via `export_native` (bron PD, platgeslagen descendant-lijst) → `import_native` (doel M2xx) → `move()` naar de juiste plaats. Zie [[Team-Codesys--mcp]] → references/objects-and-visualisations.md voor de exacte import-mechaniek.
4. **Library-manager:** bump de AUT-refs naar de merged versies en **voeg `AUT_Error` toe** (het nieuwe foutsysteem heeft het nodig — de enige onvermijdelijke lib-manager-wijziging). Zet de niet-forward-compatible systeem-libs als **placeholders** (`update_project()` doet dit NIET vanzelf — het laat fixed systeem-refs op hun oude versie staan; converteer ze expliciet, zie [conventions.md](conventions.md)).
5. **`update_project()`** (de zware variant: zet ook álle Schneider-refs op de nieuwste geïnstalleerde versie en kan code breken — enkel bewust, na akkoord van de gebruiker, en enkel als de juiste Schneider-packages geïnstalleerd zijn; de gewone stap is `NormalizeLibraryProject`, zie [[Team-Codesys--mcp]]) → **`CheckAllPoolObjects`** → fix → versie (+1 SP) → ReleaseNotes → save + install.
6. **Verifieer byte-identiek** met de PD-hoofdcode via de snapshot/diff-tooling (`me_snapshot.py` + `me_report.py`).

Titel/Namespace = `AUT_Motion_M2xx` resp. `AUT_ATV_M2xx`.

## Declaratie-pragma-valkuil

`{IF defined(variable:EIPS_Scanner)}` is een geldige conditionele compilatie in de **IMPLEMENTATION**, maar **NIET in de declaratie** ("This code is not supported in declaration part"). Declareer EIP-pointers dus **ongeguard**; hou de guards in de implementatie.

## ATV-specifieke reconciliaties (die Motion niet nodig had)

Bij het genereren van `AUT_ATV_M2xx` waren er twee extra ingrepen omdat de gedeelde ATV-code steunt op dingen die enkel in de PD-addon bestaan:

1. **Dode `_sIPAddress`-regel:** een no-op `pAxis_ATV_EIPSlaveDiag^._sIPAddress;` compileert op PD (echt EIP-type) maar faalt op M2xx (het dummy-EIP-type mist `_sIPAddress`). → Verwijderd in **beide** (PD én M2xx) voor byte-gelijkheid.
2. **`PRG_IFSercos not defined`:** de gedeelde `FB_ATV_Sercos` leest `PRG_IFSercos.State` (dat in de PD-addon leeft). Enkel `.State` (gelezen, vergeleken met 0/11) wordt gebruikt → voeg een minimale **dummy** `PRG_IFSercos { VAR State: INT; END_VAR }` toe aan `ADDON_ATV_M2xx;Dummies;PDL`.

Dit is precies waar de addon voor dient: een dummy leveren zodat de gedeelde code compileert op hardware die de echte component mist.

## PD en M2xx gelijk houden

De gedeelde hoofdcode moet **byte-identiek** zijn tussen PD en M2xx. Een fix in de gedeelde code van de ene → dezelfde fix in de andere (bv. de `_sIPAddress`-verwijdering werd in beide identiek gedaan). Bewijs de gelijkheid met de snapshot/diff-tooling na elke ingreep.
