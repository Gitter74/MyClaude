# Maplayout, bestandsformaten en wie ze uitleest

## De Languages-map

De "Languages root" is de map waarin de taalmappen staan. De tool scant **één niveau
diep**: elke directe submap waarvan de naam een **echte cultuurnaam** is, is een taal.

De naam wordt getoetst aan de lijst die het besturingssysteem kent
(`CultureInfo.GetCultures(AllCultures)`), niet aan `CultureInfo.GetCultureInfo` — die
laatste aanvaardt zowat elke BCP-47-vormige string en zou een map `Log` als taal
aannemen. Gevolg: `Backup\`, `Temp\`, `obj\` worden netjes overgeslagen, maar een map die
toevallig een cultuurcode heet (`is`, `it`, `no`, `pl`, `pa`) wordt wél als taal
ingelezen.

In elke taalmap worden alleen deze bestanden gelezen:

| Bestand | Bundle | Type | Codering |
|---|---|---|---|
| `<naam>.plc.txt` | `<naam>.plc` | PLC | Windows-1252 |
| `<naam>.plc.wtxt` | `<naam>.plc` | PLC | UTF-16 LE met BOM |
| `<assembly>.resources.dll` | `<assembly>` | DLL | .NET satellite assembly |
| `<assembly>.resources.dlls` | `<assembly>` | DLL | idem — zie hieronder |
| `<code>.png` | — | vlagje | wordt gebruikt door het PC-programma én in de zijbalk |

Alles wat niet in die lijst past (`AllLanguages.csv`, `translations.xlsx`, submappen)
wordt genegeerd.

Een **bundle** is de combinatie (naam, type) over alle talen heen. `.txt` en `.wtxt` van
dezelfde naam vallen samen in één bundle; het formaat wordt **per taal** onthouden.
Daarom kan `pl` en `ru` UNICODE zijn terwijl `de` en `fr` ASCII blijven, binnen dezelfde
bundle `CU.plc`.

> **`.resources.dlls`** (met een `s`) wordt óók als DLL-bundle gelezen. Dat is meestal
> een handmatig "uitgeschakeld" bestand. De tool leest het gewoon in — en bij het opslaan
> schrijft hij ernaast een correct genoemde `.resources.dll`. Bij de volgende herlading
> staan er dan twee bestanden voor dezelfde bundle en wint het laatst opgesomde. Ruim
> `.dlls`-bestanden op in plaats van erop te vertrouwen.

## Bij het laden worden vlaggen aangevuld

Vóór het scannen kopieert de tool voor elke geldige taalmap zonder `<code>.png` het
passende vlagje uit `Cultures\` naast de exe. Het zoekt eerst op de letterlijke code
(`de.png`), en anders op het landcodedeel dat via `CultureInfo`/`RegionInfo` afgeleid
wordt (`ja` → `jp.png`, `zu` → `za.png`). Bestaat er geen vlag, dan blijft de map gewoon
zonder — de taal werkt verder normaal in de tool, maar **het PC-programma toont haar
niet**.

## Hoe een tekst geïdentificeerd wordt

Eén rij in het raster = één **(bundle, sleutel)**. De sleutels van een bundle zijn de
**vereniging** van alle sleutels die in de taalbestanden van die bundle voorkomen — dus
ook een sleutel die alleen in `de` bestaat en niet in `zu` krijgt een rij (met een oranje
`zu`-cel).

| | PLC (`*.plc.txt` / `.wtxt`) | PC (`*.resources.dll`) |
|---|---|---|
| Sleutel | het getal vóór de eerste `;` | de resx-naam |
| Waarde | alles ná de eerste `;` (verdere `;` blijven staan) | de resource-waarde |
| Sortering | numeriek, daarna alfabetisch | idem (niet-numerieke sleutels achteraan) |

Lege regels en regels zonder `;` worden bij het lezen overgeslagen; de sleutel wordt
getrimd, de **waarde niet** (een spatie op het einde blijft dus bewaard).

### PC: de resx-sleutel is afgeleid van de Engelse tekst

`AUT_TranslationHelper_C` maakt de sleutel door de Engelse literal te ontdoen van spaties
en leestekens en af te kappen:

```
"Are you sure you want to delete {0}?"  →  Are_you_sure_you_want_to_delete__0__
"Arc center point :"                    →  Arc_center_point__
```

Gevolg: **wijzig je de Engelse tekst in de C#-code, dan verandert de sleutel** en zijn de
vertalingen van die tekst wees. Dat is de belangrijkste reden om Engelse teksten in
C#-code niet lichtzinnig te herformuleren.

### PLC: het ID is stabiel

Aan PLC-kant is de sleutel het nummer dat de TranslationHelper-add-in in de ST-code zet
(`FC_TRANS(17,'Not enabled')`). Dat nummer blijft bij een tekstwijziging behouden, dus
daar is herformuleren ongevaarlijk. Zie [helper-plc-project.md](helper-plc-project.md).

## Wie leest deze bestanden op de machine uit

### PC-programma → .NET satellite assemblies

Het programma zet `Thread.CurrentThread.CurrentUICulture` op de gekozen code; .NET laadt
dan automatisch `<code>\<assembly>.resources.dll`. De taalkeuzelijst wordt opgebouwd door
alle submappen af te lopen die **zowel `<exe>.resources.dll` als een `.png`/`.jpg`
bevatten** (`Languages.GetAvailableLanguages()` in
`KLANT_Common_Develop\1_Classes\Settings\Languages.cs`). Is er geen `EN` in de lijst,
dan wordt die als default vooraan toegevoegd.

Ontbreekt een sleutel in een satellite assembly, dan valt .NET terug op de neutrale
resource in de hoofdassembly — de gebruiker ziet dan de Engelse tekst. Een oranje
("missing") cel is dus geen crash, alleen een niet-vertaalde tekst.

### PLC-programma → FTP-upload

Het PC-programma stuurt de PLC-taalbestanden zelf naar de controller
(`Languages.TransferLanguagesToPlc`, zelfde bestand):

1. FTP naar de PacDrive, map `Languages/` aanmaken indien nodig.
2. Per taal een submap `Languages/<CODE>/` aanmaken.
3. `<naam>.plc.txt` uit de lokale taalmap uploaden — **alleen als het bestand nieuwer is**
   dan de laatst geüploade versie, tenzij met `ForceUpdate`.

Dit gebeurt één keer automatisch na het opstarten zodra de PLC-verbinding er is, en
handmatig via het taalkeuzescherm (dat forceert). Welk bestand er geüpload wordt hangt af
van het machinetype: `CU.plc.txt` voor CU-Profi/CU-Master, `Common.plc.txt` +
`Combi.plc.txt` voor CombiLaser, `Common.plc.txt` + `Fiber.plc.txt` voor de lasermachine.

**`.plc.wtxt` wordt niet geüpload.** Een taal die als UNICODE op schijf staat, bereikt de
PLC dus niet. Op de controller leest `FB_TranslationManager` uit de
AUT_Translation-library de bestanden weer in.

## Waar de referentieteksten vandaan komen

| | Bestand in `zu` | Gemaakt door |
|---|---|---|
| PC | `<assembly>.resources.dll` | het bouwen van het C#-project: `Resources\Languages\UIStrings.zu.resx` → satellite assembly. Die resx wordt gevuld door `AUT_TranslationHelper_C`, die de C#-broncode scant. |
| PLC | `<naam>.plc.txt` | de brontekstlijst die `AUT_TranslationHelper` uit het Machine Expert-project exporteert, onder de naam gezet die het PC-programma uploadt. |

De TranslationManager maakt zelf geen nieuwe teksten voor `zu`, maar een Excel-import of
*Sync from folder* kan `zu` wel wijzigen — zie de definitie van `zu` in [SKILL.md](../SKILL.md).
