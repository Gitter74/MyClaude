# Plan: skill `Boschert-LaserMachine--csharp-teksten-vertalen`

## Context
Er is al een skill voor de PLC-vertaalronde (`Boschert-LaserMachine--plc-teksten-vertalen`); voor de C#-kant (BoschertCNC + Boschert_Functions) bestaat er niets projectspecifieks. Vroeger gebeurde dat met de GUI-tool `R:\Tools\AUT_TranslationHelper_C`. De generieke werking van die tool staat al in `[[Team-Translation--overview]]` (references `helper-c-*`). **Besluit van de gebruiker: Claude doet de ronde zelf** en volgt daarbij de regels van de tool. De skill wordt eerst ter evaluatie aangemaakt.

## Wat al vaststaat uit het onderzoek (gaat in de skill)
- **Twee assemblies, twee repo's, twee resource-sets**
  - `BoschertCNC2`: `Resources\Languages\UIStrings.resx` + `UIStrings.zu.resx` + `UIStrings.Designer.cs`, namespace `BoschertCNC.Resources.Languages`, `Translation.xml` in de projectroot. Laatste ronde: commit b3f79a1 (3/11/2026); sindsdien zijn 76 .cs-bestanden gewijzigd.
  - `Boschert_Functions` (`R:\Projects\Boschert\BOSCHERT_Common`): eigen `UIStrings` en eigen `Translation.xml` (sluit `SOMM_*` uit, maar met verouderde paden `..._Common_Develop`).
- **Markers**: 81 bestanden blacklist (`//NOTRANSMARK=//NOTRANS`), 37 whitelist (`//TRANSMARK=//TRANS`, bv. `Languages.cs`), de rest heeft geen marker (alles na `namespace` telt mee).
- **Filters** (`Translation.xml` LaserMachine): text filters (eenheden, extensies, `Line {0}` ...), line filters (`Program_Fc.Log.Add`, `.Name`, `.HeaderText`, `.Image`, `(NOTRANS)` ...). **`DesignerPropertiesToTranslate` ontbreekt** in de LaserMachine-versie → standaard `Text, TextLabel, TextUnit, Title` aannemen (staat zo in BOSCHERT_Common).
- **`TranslateComponent()`** is een `override` per Form/UC, gegenereerd met de volledig gekwalificeerde naam `BoschertCNC.Resources.Languages.UIStrings.<sleutel>` (voorbeeld `Popup_Clamps.cs`); `TranslateAllControls` (BOSCHERT_Common `ProgramTools_Translation.cs`) loopt bij een taalwissel de controls af via `IF_TranslateComponent`.
- **Runtime** (`BOSCHERT_Common\1_Classes\Settings\Languages.cs`): taal = submap naast de exe met `BoschertCNC2.resources.dll` **én** een .png/.jpg; default `EN` → neutrale (embedded Engelse) resource; `zu` is enkel de referentiekolom voor TranslationManager. Dezelfde taalmappen bevatten de `.plc.txt`'s die `TransferLanguagesToPlc` via FTP uploadt (`Popup_Languages.cs`).
- **Opvallend in `bin\Debug`**: `de\` heeft enkel `.plc.wtxt` (het WSTRING-gat uit Team-Translation), `old_languages\` en `languages\` (werkmap PLC-ronde) zijn geen runtime-taalmappen; oude `Resources\Images\uiStrings*.txt` en `BOSCHERT_Common\Resources\Images2\UIStrings.*.resx` zijn restanten.

## Uitvoering (na goedkeuring)
1. **Regels van de tool exact nalezen** zodat Claude ze kan nadoen, niet raden:
   `R:\Tools\AUT_TranslationHelper_C\ProjectAnalyser\*.cs` (Filter.cs, sleutelvorming, rewrite van literals, TranslateComponent-generatie, `$""`→`string.Format`) + Team-references `helper-c-pipeline.md`, `helper-c-project-setup.md`, `helper-c-known-issues.md`. Formaat van een resx-`<data>`-regel en van `UIStrings.Designer.cs`-properties controleren in de bestaande bestanden.
2. **Vorm van de PLC-skill overnemen** (`Boschert-LaserMachine--plc-teksten-vertalen`): kernidee, wat wel/niet vertalen, stappenplan, conflicten, wijzigingslog, controle.
3. **SKILL.md schrijven** in `G:\Automotion NV\Projecten - Documents\Boschert (NDA)\FiberLaser 4020 Bolzenschweißen\03_Software\SOMM\Skills\Boschert-LaserMachine--csharp-teksten-vertalen\` (zelfde plaats als de andere Boschert-skills), daarna junction in `C:\Users\bart\.claude\skills` (zoals de bestaande). Inhoud:
   - Kernidee: Engelse tekst = sleutel; twee assemblies; Claude doet wat de tool doet.
   - Projectkaart (bestanden/namespaces/Translation.xml per repo, runtime-taalmappen).
   - **Wat telt als vertaalbare tekst** — markers, line/text filters, ingebakken filters, designer-properties, niet vertalen: logs, `Program_Fc.Log.Add`, SOMM, bestandsnamen, `//NOTRANS`.
   - **Stappenplan ronde door Claude**: (a) git-status beide repo's schoon/commit-advies; (b) scope = gewijzigde .cs sinds laatste ronde of volledig; (c) literals vinden met de toolregels; (d) bestaande sleutel hergebruiken uit resx, anders nieuwe sleutel volgens de 5 regels (50 tekens, `_`, volgnummer); (e) code herschrijven (`$""`→`string.Format`, `+`-concatenatie → `{0}`); (f) designerteksten → `TranslateComponent()` bijwerken (body volledig regenereren, `base.TranslateComponent()` behouden), Designer.cs zelf niet aanraken; (g) `UIStrings.resx`, `UIStrings.zu.resx` (identieke kopie) en `UIStrings.Designer.cs` aanvullen; (h) encoding/regeleinden behouden (zie `[[Boschert-LaserMachine--ontwikkelomgeving-valkuilen]]`); (i) bouwen als controle; (j) wijzigingslog (`Vertaallog_CS_<datum>.md` in `bin\Debug\languages`) met nieuwe/hergebruikte/ongebruikte sleutels en twijfelgevallen; (k) daarna TranslationManager voor de andere talen (`[[Team-Translation--overview]]`).
   - Valkuilen: herformuleren breekt vertaling, 50-tekens-collisies, `.wtxt`, taal zonder png, Translation.xml met oude paden, ontbrekende DesignerProperties, gegenereerde code.
   - "Geanalyseerd"-blok met exacte bestanden + datum.
4. **Skill-schrijven-checklist** doorlopen (frontmatter < 1536 tekens, zelfstandig, geen gokken; onzekerheden als "niet bevestigd").
5. Geen codewijzigingen in het project en geen vertaalronde uitvoeren — alleen de skill.

## Verificatie
- Skill verschijnt in de skilllijst (junction werkt, `name:` = mapnaam).
- Steekproef: 3 bestaande sleutels (bv. `Actual__`, `Clamps_to_far_for_skeleton_removal`) narekenen met de beschreven sleutelregels → moeten exact kloppen.
- Droge test op één recent gewijzigd bestand (bv. `9_Main\Frm_PalletInfo.cs`): met de skill opsommen welke literals vertaald zouden worden en met welke sleutel — enkel als rapport aan de gebruiker, zonder te schrijven.
