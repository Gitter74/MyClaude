# Opslaan, talen beheren en syncen

Alles wat je in de tool doet gebeurt in het geheugen. Er zijn maar vier momenten waarop
er naar de `Languages`-map geschreven wordt: **Save changes**, **een taal toevoegen**,
**een taal verwijderen** en **Sync from folder**. (Plus één stille: bij elk laden worden
ontbrekende vlagjes uit `Cultures\` bijgekopieerd.)

**Er wordt nergens een backup gemaakt.** Geen zip, geen `.bak`, geen undo.

## Save changes

De knop is alleen actief als er "dirty" bundles zijn. Een bundle wordt dirty zodra één
cel ervan verandert — door te typen, door een Excel-import of door een sync.

Bij het opslaan wordt **per dirty bundle, voor élke taal**, het volledige bestand
opnieuw geschreven uit de cellen in het geheugen. Dus:

- Eén cel wijzigen in `CU.plc` herschrijft `CU.plc.*` in **alle** taalmappen.
- Cellen zonder waarde (oranje, "missing") worden **niet** weggeschreven; die sleutel
  blijft dus ontbreken in die taal. De tool vult niet automatisch aan met de `zu`-tekst.
- De regels worden gesorteerd: numerieke sleutels op getal, daarna de rest alfabetisch.
  Een handmatig geordend bestand komt er dus geordend uit.

> **Valkuil.** Had een taal voor die bundle nog géén bestand, dan wordt er toch één
> aangemaakt. Voor een PLC-bundle is het standaardformaat dan **UTF-16 (`.plc.wtxt`)** —
> en zo'n bestand wordt niet naar de PLC geüpload. Als de cellen leeg waren, is het
> resultaat bovendien een leeg bestand. Kijk na een save na of er geen onverwachte
> `.wtxt` bijgekomen is.

### Hoe een PLC-bestand geschreven wordt

`sleutel;waarde` per regel, met `\r\n`, in de codering die dat bestand al had:
`.plc.txt` → Windows-1252, `.plc.wtxt` → UTF-16 LE. **Het formaat van een bestaand
bestand wordt nooit omgezet.** Tekens die niet in codepage 1252 passen, gaan bij het
schrijven van een `.txt` verloren — zonder waarschuwing.

### Hoe een `.resources.dll` geschreven wordt

1. De strings worden in een binaire `.resources` gezet, met als bestandsnaam exact de
   **resource-stream-naam** die de bestaande DLL gebruikt (bv.
   `Klant_CU_Profi.Resources.Languages.UIStrings.de.resources`). Zit de brontaal als
   segment in die naam, dan wordt dat segment vervangen door de doeltaal.
2. `al.exe` (uit `Help programs\` naast de exe) linkt dat tot een satellite assembly, met
   `/culture:<code>` en de metadata (versie, titel, bedrijf, copyright, …) die uit de
   **referentie-DLL** van die bundle gelezen is.

Die exacte stream-naam is essentieel: .NET vindt de resource alleen als hij klopt.
Daarom wordt hij nooit verzonnen maar altijd van een bestaande DLL overgenomen.
Faalt `al.exe`, dan komt de foutmelding (met de volledige argumentenlijst) in de
statusbalk terecht.

## Een taal toevoegen

`+` bij LANGUAGES → kies een code uit de lijst met neutrale culturen (of tik er zelf
één) en een **brontaal** om van te kopiëren, meestal `zu`.

Alle bundles van de brontaal worden één-op-één naar de nieuwe map geschreven, **met het
bestandsformaat van die brontaal**. Kopieer je van een ASCII-taal, dan krijg je
`.plc.txt`; van een UNICODE-taal `.plc.wtxt`. Kopieer je van `zu`, dan bestaat de nieuwe
taal meteen volledig maar staat elke cel nog op de originele tekst — in het raster dus
één en al rood.

Het vlagje wordt bij het herladen automatisch uit `Cultures\` bijgezet.

## Een taal verwijderen

Het prullenbakje naast een taal doet `Directory.Delete(<taalmap>, recursive)`. Dat is
**definitief**: de hele map met alle DLL's en tekstbestanden is weg, en er is geen
backup. De referentietaal `zu` kan niet verwijderd worden.

## Sync from folder

Leest een **tweede** `Languages`-map in en voegt die samen met de huidige. De andere map
wordt alleen gelezen; er wordt nooit naar teruggeschreven. Syncen met dezelfde map wordt
geweigerd.

### De regels

Vergeleken wordt per (bundle, sleutel, taal). Een waarde geldt als "echte vertaling"
wanneer ze niet leeg is én verschilt van de `zu`-waarde. Bij het vergelijken wordt
**spatie op het einde genegeerd**, zodat een verdwaalde spatie geen vals conflict geeft.

| Situatie | Gedrag |
|---|---|
| beide kanten hebben een echte vertaling, en die verschillen | **conflict** → in het voorbeeldscherm |
| de andere kant heeft een echte vertaling, de lokale is leeg of nog gelijk aan `zu` | automatisch overgenomen ("fill-in") |
| de lokale kant heeft een echte vertaling en de andere niet | lokaal blijft staan |
| de referentiekolom `zu` verschilt | automatisch overgenomen |
| sleutel bestaat lokaal niet in die bundle | automatisch toegevoegd |
| bundle bestaat lokaal niet | het hele bestand wordt gekopieerd, voor elke taal die je hebt |
| taal bestaat lokaal niet | alle bestanden van die taal worden gekopieerd |

Conflicten die precies dezelfde (taal, huidige waarde, andere waarde) hebben, worden
samengevoegd tot één keuze — je beslist dus één keer voor alle plaatsen waar diezelfde
botsing voorkomt.

### Wat er bij "Apply" gebeurt

1. De keuzes en fill-ins worden in de cellen gezet.
2. Er volgt meteen een **opslag** van de dirty bundles (zie hierboven — inclusief de
   valkuil dat elk bundle voor élke taal herschreven wordt).
3. Nieuwe sleutels worden bij de bestaande bestanden gevoegd en die bestanden worden
   opnieuw geschreven.
4. Bestanden voor nieuwe bundles en nieuwe talen worden gekopieerd (**overschrijvend**).
5. Alles wordt herladen; de statusbalk vat samen wat er gebeurd is.

Een sync is dus, anders dan een Excel-import, **onmiddellijk definitief** — er is geen
apart moment meer waarop je nog kan afzien.
