---
name: Team-Translation--overview
description: Onze drie vertaaltools en hun samenhang - AUT_TranslationHelper (ST-code → FC_TRANS + ID-tekstlijst), AUT_TranslationHelper_C (C#-code → UIStrings-resources) en TranslationManager (taalmappen, Excel, DLL's, .plc.txt).
when_to_use: Elke vertaalvraag - ST/C#-teksten vertaalbaar maken, vertaalronde, taal toevoegen, Excel naar vertaler, Languages-map/zu, FC_TRANS/_EXT, NOTRANS, "tekst blijft Engels", of werk aan de tools zelf.
---

# Vertalen: de drie tools en hun samenhang

Wij vertalen op twee plaatsen — in het **PLC-programma** en in het **PC-programma** — en
beheren de talen zelf op één plek. Drie tools, één maplayout (`Languages\<code>\`, met `zu`
als referentietaal), één rolverdeling, maar intern verschillend.

| Tool | Werkt op | Levert |
|---|---|---|
| **`AUT_TranslationHelper`** (ME-add-in) | ST-code in een Machine Expert-project | `FC_TRANS(id,'tekst')` in de code + een brontekstlijst `ID;tekst` |
| **`AUT_TranslationHelper_C`** (`AUT_Translation_C.exe \DEBUG`) | `.cs`/`.Designer.cs` van een C#-programma | `UIStrings.<sleutel>`-verwijzingen + `UIStrings.resx` / `UIStrings.zu.resx` |
| **`TranslationManager`** (WPF) | de taalmappen op schijf | alle vertaalde talen: `*.resources.dll` en `*.plc.txt` |

**De twee Helpers halen teksten úit de code; de Manager maakt daar talen van.** Nieuwe
teksten ontstaan altijd in de broncode en nooit in een taalbestand.

### De `Languages`-map en `zu` — de enige definitie

De references verwijzen hiernaar; staat er elders iets anders, dan geldt dit.

- **`Languages`-map** (in de Manager: *Languages root*) = de map waarin de taalmappen
  `<code>\` direct onder elkaar staan (`de\`, `fr\`, `zu\`, …), elk met
  `<assembly>.resources.dll`, `<naam>.plc.txt` en `<code>.png`. Het PC-programma zoekt zijn
  taalmappen **naast zijn exe** (bv. `bin\Debug\de\`), dus dáár moet de map staan die het
  programma gebruikt. De Manager zoekt bij het opstarten zelf de eerste map die letterlijk
  `Languages` heet, vanaf zijn eigen exe omhoog; anders kies je de map met het tandwiel.
- **`zu` = de referentietaal**: de originele Engelse teksten. Ze **hoort** gevuld te worden
  uit de code: PC via `AUT_TranslationHelper_C` + compileren (`zu\<assembly>.resources.dll`),
  PLC via de tekstlijst van `AUT_TranslationHelper` (`zu\<naam>.plc.txt`).
- **De Manager kan `zu` wél wijzigen**, al is de kolom in het raster alleen-lezen: een
  **Excel-import** past een afwijkende `zu`-cel automatisch toe, en **Sync from folder** neemt
  een afwijkende `zu`-waarde automatisch over en voegt ontbrekende sleutels toe. Bij Save
  wordt dat weggeschreven. Laat de vertaler de `zu`-kolom dus niet aanpassen, en kijk na een
  import of sync na of `zu` niet onverwacht veranderd is.
- **Open:** of een project naast de taalmappen bij de exe ook een aparte bronmap `Languages\`
  bijhoudt die bij het bouwen of uitleveren gekopieerd wordt, staat in geen enkel blad.
  Ga het na in het project voor je een map kiest.

## Welke tool heb ik nodig?

| Taak | Tool |
|---|---|
| melding/knoptekst toevoegen in ST-code | `AUT_TranslationHelper` |
| melding/knoptekst toevoegen in C#-code | `AUT_TranslationHelper_C` |
| nieuwe teksten laten vertalen | eerst de bijhorende Helper (zodat ze in `zu` staan), daarna `TranslationManager` |
| taal toevoegen of verwijderen | `TranslationManager` |
| Excel naar/van een vertaler | `TranslationManager` |
| twee `Languages`-mappen samenvoegen | `TranslationManager` (*Sync from folder*) |
| een tekst is fout vertaald | `TranslationManager` |
| een tekst mag niet vertaald worden | de Helper van die kant: `(*NOTRANS*)` (PLC) of `//NOTRANS` / filterlijst (C#) |
| vertalingen naar de machine krijgen | het PC-programma zelf (FTP-upload), niet een tool |

## De twee sleutelcontracten — het belangrijkste verschil

| | PLC (`AUT_TranslationHelper`) | PC (`AUT_TranslationHelper_C`) |
|---|---|---|
| Sleutel | **een StringID**: `FC_TRANS(17,'Not enabled')` | **de Engelse tekst zelf**, tot resourcenaam vervormd: `"Arc center point :"` → `Arc_center_point__` |
| Engelse tekst herformuleren | ongevaarlijk — het ID blijft, de vertalingen blijven hangen | **breekt de koppeling**: nieuwe sleutel, bestaande vertalingen worden wees |
| Bestaande vertalingen behouden | laad de vorige tekstlijst in vóór je ID's toekent | corrigeer Engelse teksten liefst vóór de eerste vertaalronde |

In beide gevallen: **één tekst = één sleutel** over het hele project, dus twee plaatsen met
dezelfde zin delen de vertaling. Wil je dat niet, maak de teksten verschillend.

## Volgorde bij een release waarin beide kanten wijzigden

1. **PLC-ronde** in Machine Expert → tekstlijst exporteren onder de naam die het PC-programma
   uploadt (`CU.plc.txt`, `Common.plc.txt`, …) → in de map `zu\` van de `Languages`-map
   zetten (zie de definitie hierboven).
2. **PC-ronde** in Visual Studio → `Translate` → project compileren zodat `zu\<assembly>.resources.dll` klopt.
3. **Pas dan `TranslationManager`** openen: `zu` bevat nu alle nieuwe teksten, de vertaler
   krijgt één Excel in plaats van twee.
4. Talen bijwerken, opslaan, en het PC-programma de bestanden laten uploaden.

## Regels en valkuilen voor alle tools

- **Variabelen in plaatshouders** (`{1}` PLC, `{0}` C#), nooit aan een zin geplakt — een
  vertaler moet de woordvolgorde kunnen omdraaien.
- **Log-, diagnose- en protocolteksten vertaal je niet mee** (`FC_GetTextNoTrans` /
  `(*NOTRANS*)` PLC, *Line filter* / `//NOTRANS` C#).
- **Geen backup.** De Helpers herschrijven code ter plaatse, de Manager schrijft en wist
  taalmappen zonder backup of undo. Commit of kopieer vóór een ronde; compileer erna als
  enige controle dat de rewrite klopt.
- **Nooit met de hand in een taalbestand typen** of in gegenereerde code (`TranslateComponent()`,
  `UIStrings.Designer.cs`) — het wordt bij de volgende ronde/save overschreven.
- **Het WSTRING-gat.** De Manager schrijft een nieuw PLC-bestand standaard als `.plc.wtxt`
  (UTF-16), maar het PC-programma uploadt **alleen `.plc.txt`** en de PLC-library kan
  WSTRING nog niet lezen. Zo'n taal bereikt de machine nooit — controleer na elke save op
  onverwachte `.wtxt`. Het gat zit in alle drie de tools tot de PLC-kant WSTRING aankan.
- **Tekens buiten codepage 1252** in een ASCII-taal worden bij het wegschrijven stil vraagtekens.
- **Een taalmap zonder `<code>.png` bestaat niet voor het PC-programma** — de taal
  verschijnt niet in de keuzelijst, hoe compleet de vertaling ook is.
- **De ID-bovengrens aan PLC-kant.** Regels met een ID boven `Gp_uiMaxNrOfLanguageFileLines`
  van de gebruikte library-build worden bij het laden stil genegeerd; die teksten blijven
  Engels terwijl alles er correct uitziet in de Manager.

## Referenties

Alle bladen staan in `references/`. Een blad van een tool verwijst door naar zijn eigen
deelbladen (`helper-plc-*`, `helper-c-*`, `manager-*`).

| Bestand | Lees wanneer |
|---|---|
| `overview-chain.md` | je de volledige keten broncode → `zu` → talen → controller wil zien, of wat `zu` precies is |
| **PLC — AUT_TranslationHelper** | |
| `helper-plc-project.md` | je een PLC-project vertaalbaar maakt of een vertaalronde draait (opzet, vaste volgorde, ID-beheer, gouden regels) |
| `helper-plc-code-conventions.md` | je ST-code schrijft/reviewt met zichtbare teksten: `FC_TRANS`, `FC_MakeText{N}` vs `_EXT`, `FC_GetText*`, NOTRANS-markers |
| `helper-plc-runtime.md` | het codeerformaat `<id>…`, `FB_TranslationManager`, taalbestand-paden, `GPL_Translation`-grenzen |
| `helper-plc-project-wiring.md` | je `PRG_Translations`, de interface-adapter, fouttekst-CASE, HMI-tekstcache of `GPL_Check` inbouwt |
| `helper-plc-translation-files.md` | tekstlijstformaat, ID-conflicten oplossen, de POU `AUT_TranslationHelper_Settings` |
| `helper-plc-internals.md` | **enkel als je aan de add-in zelf (C#) werkt**: scanner, rewrite, concat-omzetting, bekende bugs |
| **PC — AUT_TranslationHelper_C** | |
| `helper-c-project.md` | je een C#-programma vertaalbaar maakt of een ronde draait (Show text → Translate, gouden regels) |
| `helper-c-project-setup.md` | eenmalige opzet: csproj-fragmenten, `UIStrings.zu`, `TranslateComponent`, taalkeuze bij runtime |
| `helper-c-marks-and-filters.md` | `//TRANSMARK=`, `//NOTRANS`, `//TRANSREGION_*`, de drie filterlijsten, "mijn tekst staat niet in de lijst" |
| `helper-c-files-and-languages.md` | welk bestand waar staat, de txt/resx/dll-keten, hoe de sleutel uit de tekst ontstaat |
| `helper-c-internals.md` | **enkel als je aan de tool zelf werkt**: bestandenkaart, datamodel, bouwen en uitbrengen |
| `helper-c-pipeline.md` | **enkel tool-werk**: de pipelines Show text / Translate stap voor stap met de regexen |
| `helper-c-known-issues.md` | **enkel tool-werk**: bekende gaten en bugs met codeverwijzingen |
| **Talen — TranslationManager** | |
| `manager-language-files.md` | taal toevoegen/verwijderen, vertalen, rood/oranje cellen, ASCII vs UNICODE, mappen samenvoegen |
| `manager-folder-layout.md` | elk bestandstype in een taalmap, hoe teksten gekoppeld worden, runtimegebruik PC en PLC |
| `manager-edit-mode-and-excel.md` | edit mode (samenvouwen op `zu`-tekst) en de Excel-export/-import met de vertaler |
| `manager-saving-and-sync.md` | wat er bij Save naar schijf gaat, hoe een `.resources.dll` gebouwd wordt, *Sync from folder* |
| `manager-internals.md` | **enkel als je aan de tool zelf (WPF/.NET 9) werkt**: datamodel, lezen/schrijven, Excel/sync-diff, DataGrid, bekende gaten |

---
*Versie 1.0.1 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
