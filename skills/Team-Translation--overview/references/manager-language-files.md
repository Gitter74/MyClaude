# Talen van een PC/PLC-programma beheren

Een Automotion PC-programma is meertalig via **satellite assemblies**: er is één map per
taal, genoemd naar de landcode (`de`, `fr`, `pl`, …). In diezelfde map staan óók de
taalbestanden voor de PLC. De tool **TranslationManager** leest die mappen in, toont alle
teksten van alle talen naast elkaar in één raster, en schrijft ze terug.

De tool **vertaalt niet zelf** en verzint geen teksten. Hij pakt de bestaande
taalbestanden uit, laat je die bewerken of van buiten inlezen, en schrijft er weer
geldige `.resources.dll`- en `.plc.txt`-bestanden van.

## Waar de tool in het geheel past

| Deel | Wat het levert | Tool |
|---|---|---|
| **C#-code** | de originele teksten uit de C#-broncode → `Resources\Languages\UIStrings.resx` / `UIStrings.zu.resx`; bij het bouwen wordt daar `zu\<exe>.resources.dll` van gemaakt | `AUT_TranslationHelper_C` |
| **PLC-code** | de originele teksten uit de ST-code → een brontekstlijst `ID;tekst`, die als `<naam>.plc.txt` in `zu` gezet wordt | `AUT_TranslationHelper` (zie [helper-plc-project.md](helper-plc-project.md)) |
| **De talen** | alle andere taalmappen (`de`, `fr`, …), gevuld en weggeschreven | **`TranslationManager`** — dit blad |

De originele (Engelse) teksten komen dus altijd uit de code, nooit uit deze tool.

De volledige keten van broncode tot machine, en welke tool je wanneer nodig hebt:
[SKILL.md](../SKILL.md).

## De maplayout

```
Languages\                 ← "Languages root" in de instellingen
├── de\                    ← één map per landcode (moet een échte cultuurnaam zijn)
│   ├── <assembly>.resources.dll   PC-teksten (satellite assembly)
│   ├── CU.plc.txt                 PLC-teksten, ANSI (codepage 1252)  → label ASCII
│   └── de.png                     vlagje — zonder dit toont het PC-programma de taal niet
├── ru\
│   ├── …
│   └── CU.plc.wtxt                PLC-teksten, UTF-16                → label UNICODE
└── zu\                    ← DE REFERENTIETEKSTEN (het origineel)
```

`zu` is Zulu — een cultuurcode die we nergens echt gebruiken en daarom als container voor
de originele Engelse teksten dienstdoet. Ze is in de tool hard ingebakken als
referentietaal: alleen-lezen, altijd bovenaan, en niet verwijderbaar.

Een **bundle** is één logische tekstverzameling over alle talen heen: `CU.plc`,
`Common.plc`, `Klant_Functions`, … De tool leidt ze af uit de bestandsnamen.
Volledige beschrijving van elk bestandstype, hoe teksten gekoppeld worden en wie ze op de
machine uitleest: [manager-folder-layout.md](manager-folder-layout.md).

De tool onthoudt zijn instellingen in
`%LocalAppData%\TranslationManager\settings.json` — alleen het pad naar de
`Languages`-map plus welke bundles/talen je verborgen hebt. Bij het opstarten wordt de
map ook automatisch gezocht: vanaf de exe omhoog wandelend, de eerste map `Languages`
die bestaat. `al.exe` (in `Help programs\`) en de vlaggen (in `Cultures\`) staan vast
naast de exe en zijn niet instelbaar.

## De werkvolgorde van een vertaalronde

1. **Languages-map kiezen** (tandwiel) of laten auto-detecteren. De statusbalk zegt
   hoeveel bundles, sleutels en talen er geladen zijn.
2. **Nakijken in het raster.** Eén rij per (bundle, sleutel), één kolom per taal.
   De kleuren:
   - **blauw** = de referentiekolom `zu` (alleen-lezen)
   - **rood** = de vertaling is nog exact gelijk aan `zu` → niet vertaald
   - **oranje** = de sleutel ontbreekt in die taal
   Met *Untranslated / missing only* filter je meteen op die twee, en het zoekvak zoekt
   over sleutels, bundlenamen én alle vertalingen.
3. **Edit mode** (potlood). Nu pas kan je typen. Het raster klapt samen tot één rij per
   **unieke zu-tekst**: identieke teksten uit alle bundles staan samen, dus je vertaalt
   "Start" één keer in plaats van veertig keer. Details:
   [manager-edit-mode-and-excel.md](manager-edit-mode-and-excel.md).
4. **Uitwisselen met de vertaler**: *Export* → `.xlsx` met de zichtbare talen en dezelfde
   kleuren → vertaler vult in → *Import* → een voorbeeldscherm toont wat er verandert,
   waarna je per conflict kiest welke kant wint.
5. **Save changes.** Pas hier wordt er naar schijf geschreven. Zie
   [manager-saving-and-sync.md](manager-saving-and-sync.md).

Een taal toevoegen (`+` bij LANGUAGES) kopieert een bestaande taal — meestal `zu` — naar
de nieuwe code, inclusief het bestandsformaat van die brontaal. Een taal verwijderen (het
prullenbakje) **wist de hele taalmap onherroepelijk**; er is geen backup en geen
undo.

## Gouden regels

- **Er is geen backup.** De tool maakt geen zip, geen `.bak` en kent geen undo. Werk in
  een map onder versiebeheer of maak zelf een kopie voor je grote wijzigingen wegschrijft
  of een taal verwijdert.
- **Opslaan gebeurt per bundle, over alle talen tegelijk.** Wijzig je één cel in
  `CU.plc`, dan wordt `CU.plc.*` voor **elke** taal herschreven. Alleen aangeraakte
  ("dirty") bundles worden weggeschreven.
- **Een bundle bewaren maakt ook bestanden aan voor talen die er nog geen hadden**, en
  zo'n nieuw PLC-bestand wordt standaard **UTF-16 (`.wtxt`)**. Voor de <Klant>-machines
  is dat een probleem (zie *Widestring*). Controleer na een save of er geen onverwachte
  `.wtxt` verschenen is.
- **Nieuwe teksten voeg je toe via de code**, met `AUT_TranslationHelper(_C)` — niet met
  de hand in een taalbestand.
- **De sleutel van een PC-tekst is afgeleid van de Engelse tekst.** Herformuleer je een
  Engelse literal in de C#-code, dan ontstaat een nieuwe sleutel en raken de bestaande
  vertalingen van die tekst los. Voor PLC-teksten is de sleutel het ID-nummer, dat blijft
  wél stabiel.
- **Alleen mappen met een geldige cultuurnaam tellen mee.** `Log\`, `Backup\`,
  `Temp\` en dergelijke worden overgeslagen — maar een map met een naam die toevallig
  een cultuurcode is (`is`, `it`, `no`, `pl`) wordt wél als taal gelezen.

## Widestring (Cyrillisch, Chinees, …)

Per taal staat er in de zijbalk en in de kolomkop een label:

| Label | Betekenis |
|---|---|
| **ASCII** | alle PLC-bestanden van die taal zijn `.plc.txt`, codepage 1252 |
| **UNICODE** | alle PLC-bestanden zijn `.plc.wtxt`, UTF-16 |
| **MIXED** | die taal heeft beide door elkaar — opruimen |
| *(leeg)* | die taal heeft alleen `.resources.dll`'s |

Het formaat van een bestaand bestand wordt bij het opslaan **nooit omgezet**: een taal
blijft ASCII of UNICODE zoals ze op schijf staat. Wil je een taal omzetten, dan hernoem
je haar bestanden zelf en herlaad je.

Let op de kant van de machine: het PC-programma uploadt bewust alleen `.plc.txt` naar de
controller — de PLC-kant kan nog geen WSTRING aan (uitgecommentarieerde regel met
datumstempel in `Popup_Languages.cs`). Een taal die als `.plc.wtxt` op schijf staat, komt
daar dus niet aan. Tekens buiten codepage 1252 in een ASCII-taal gaan bij het wegschrijven
verloren (vraagtekens); de tool waarschuwt daar niet voor.

## Twee Languages-mappen samenvoegen

*Sync from folder* leest een tweede `Languages`-map in en voegt die samen met de huidige.
Wat automatisch gaat en wat je zelf moet kiezen:

| Situatie | Wat er gebeurt |
|---|---|
| beide kanten hebben een echte vertaling en die verschillen | **conflict** — je kiest per geval |
| de ene kant is leeg of nog gelijk aan `zu`, de andere heeft een echte vertaling | automatisch overgenomen ("fill-in") |
| de referentiekolom `zu` verschilt | automatisch overgenomen |
| nieuwe sleutel, nieuwe bundle of nieuwe taal aan de overkant | automatisch toegevoegd |

Volledige regels en hoe het toegepast wordt:
[manager-saving-and-sync.md](manager-saving-and-sync.md).

## Detailbladen

- **Maplayout & bestandsformaten** — elk bestandstype, hoe een tekst geïdentificeerd
  wordt, en hoe het PC-programma en de PLC ze bij runtime gebruiken →
  [manager-folder-layout.md](manager-folder-layout.md)
- **Edit mode & Excel** — het samenvouwen op identieke `zu`-tekst, het Excel-formaat, hoe
  de import terugkoppelt en wat er automatisch toegepast wordt →
  [manager-edit-mode-and-excel.md](manager-edit-mode-and-excel.md)
- **Opslaan, talen beheren en syncen** — wat er precies naar schijf gaat, hoe een
  `.resources.dll` gebouwd wordt, en de valkuilen →
  [manager-saving-and-sync.md](manager-saving-and-sync.md)

Werk je aan de **tool zelf** (C#/WPF), dan is dat een ander blad:
[manager-internals.md](manager-internals.md).
