# Automotion library-conventies (verpakking & release)

Regels voor het uitbrengen van de Automotion `AUT_*`-libraries. Voor het bewerken zelf via de MCP: [[Team-Codesys--mcp]]. Voor het foutsysteem: [error-system-core.md](error-system-core.md). Voor de gelaagde structuur/platformvarianten: [structure.md](structure.md). Identifier-naamgeving: [[Team-Codesys--naming-conventions]].

## Naamgeving & versie

- **Bestandsnaam:** `AUT_<Naam>_V<major.minor.sp.patch>_ME2.2.2.library`. Standaardiseer het ME-suffix (geen `_ME22`/`_ME222`).
- **Versie-bump = +1 service pack** (3e cijfer +1, 4e = 0): `1.0.1.7 → 1.0.2.0`, `5.0.4.12 → 5.0.5.0`. **Enkel bumpen als er écht een merge/wijziging is.** Een lib zonder officiële tegenhanger (bv. AUT_Error) krijgt géén bump — maar past wél de uniforme structuur toe.
- **Versienummer leeft op 3 plaatsen:** (1) bestandsnaam, (2) project-properties (Version, via `SetProjectMetadata`), (3) de auto-gegenereerde `Library Information`-functies (`GetLibVersion` enz.) — die laatste volgen automatisch, niet manueel bewerken.
- **`IsLibReleased`-bit:** niet gebruikt — laat staan.

## De ReleaseNotes-POU (dubbel publiek — NIET samenvoegen)

Eén root-level PRG die **exact `ReleaseNotes`** heet (libs die hem `PRG_ReleaseNotes` noemden → hernoem via `obj.rename('ReleaseNotes')`, dat update de `PROGRAM`-headerregel mee). Twee doelgroepen in één object:

- **Variabele-declaratie** = KORTE klantgerichte samenvatting per versie (`//|`-regels, feature-georiënteerd, geen interne jargon).
- **Code-body `(* … *)`** = de VOLLEDIGE interne release notes (niet naar de klant), met author+datum per versie.

Elke nieuwe versie voeg je aan **beide** toe. Author-tag: **`(<initialen> DD/MM/YYYY)`** in de body —
de initialen van wie de versie maakt; vraag ze als je ze niet kent.

**Onderbouw de entry met een change report** tussen de vorige en de nieuwe libversie, zodat de notes
volledig zijn en niet alleen bevatten wat iemand zich herinnert:
`python "%USERPROFILE%\.claude\skills\Team-Codesys--tools\scripts\version-compare\me_compare.py" -d "<map>" <oud> <nieuw> -o <report>.md`
— details in [[Team-Codesys--tools]] → references/version-compare.md. Lees het report op dezelfde
manier als bij een project ([[Team-Codesys--project-release-notes]] → "Van diff naar entry"): per
thema, bugfix = symptoom + oorzaak, gegenereerde `Library Information` niet vermelden.

### ⚠️ Geneste `(* *)` breekt de compile

De body is één buitenste `(* … *)`. Historische tags als `(*JG 20/10/2020 *)` nesten een 2e comment. Met geneste comments UIT (ME2.2.2-default) sluit de eerste binnenste `*)` de buitenste comment te vroeg → de rest parset als code → build faalt met `Unexpected token '(*'` / `';' expected instead of end of POU`.

**Fix: plat alle binnenste `(*`→`(` en `*)`→`)` zodat er exact één wrapper overblijft:**
```python
body = body.replace('(*','(').replace('*)',')').strip()
body = '(*\n' + body + '\n*)'
```
Geldt voor élke ReleaseNotes-body met datum-tags, ook geïmporteerde tekst.

### Aangehechte ReleaseNotes.txt migreren

Oudere libs bewaarden release notes soms als een *aangehecht extern bestand* op project-root (naam als `00000000-…|<pad>\ReleaseNotes.txt`). Kopieer de inhoud in de ReleaseNotes-POU-body en **verwijder daarna het file-object**. Het file-object heeft geen content-accessor → extraheer via `proj.export_native([obj], path)`: dat schrijft `<ExportFile>`-XML met een `<Array Name="Data" Type="byte">` = **base64** van de tekst; decodeer die. Behoud de oplopende versievolgorde en converteer de binnenste `(* *)`-datum-tags naar `( )`. Laat een aangehechte `ForwardCompatibleLibrary.txt` mét rust — enkel de ReleaseNotes-file wordt verwijderd.

### Dubbele/lege ReleaseNotes

Veel libs bevatten al een **lege** `ReleaseNotes`-PRG op root → `CreateCode ReleaseNotes` maakt dan een DUPLICAAT. Na aanmaken: verwijder de lege (declLen==0), houd/vul de andere. Verifieer count==1. Sommige libs hebben een non-POU-stub (`has_textual_declaration==False`) → verwijder die en `CreateCode` een verse PRG, zet dan decl+body via RunScript.

## Referenties: fixed vs placeholder

- **Kruisverwijzingen naar zuster-`AUT_*`-libs = concrete FIXED versie**, gezet op de **nieuwste versie in de repository** (check met `GetAvailableLibraries` per naam). Géén placeholders.
- **Schneider *systeem*-libs (niet-forward-compatible)** = **placeholders** (Standard, SysFile, SysMem, SysTimeRtc, 3S CANopenStack, CAA CiA405, CAA File, SE_Toolbox, SystemConfiguration, de Visu-libs).
- **Schneider *applicatie*-libs (forward-compatible)** = FIXED (GMC Independent CANopen/PLCopen MC/Interfaces/Lexium/Altivar/EtherNetIP/ModbusTCP, Robotic, Mathematics, GeoMath, …). Exacte versie niet kritisch, maar een fixed via MCP is prima.
- De mechaniek (lezen/converteren/redirecten van placeholders) staat in [[Team-Codesys--mcp]] → `references/library-references.md`.

## Overige

- **Visualisatie-fouten mogen altijd genegeerd worden** bij het bouwen.
- **Volledige achtergrond bij deze conventies: [conventions-background.md](conventions-background.md).**
- Verwante naslag leeft in de andere skills: het foutsysteem in [error-system-core.md](error-system-core.md), de per-lib catalogus in [catalog.md](catalog.md), de placeholder-audit in [[Team-Codesys--mcp]] (`references/placeholder-audit.md`).
