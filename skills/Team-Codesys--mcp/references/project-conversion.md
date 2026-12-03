# Een project omzetten of samenvoegen

Voor het overzetten van een volledig project, of een groot deel ervan, naar een andere versie, lib of project. Niet voor één POU of een kleine wijziging: daar gelden de gewone regels uit het hoofdblad.

## Eerst vergelijken, dan beslissen

1. **`CompareProjects`** met de bron als `fileB` en het doel als open project (of `fileA`), zonder diffs: welke objecten enkel in de bron staan, enkel in het doel, en welke verschillen.
2. **Per deel van de boom `CompareProjects` met `showDiffs=true` en `pathFilter`** (bv. `POUs;Conveyor`): het echte verschil per object. Lees niet beide versies met `GetCode` om dat zelf uit te zoeken.
3. **Beslis per object:**
   - enkel in de bron → kopiëren;
   - bron wint grotendeels → kopiëren, dan aanpassen (hieronder);
   - doel wint grotendeels → enkel de verschillen overnemen met `ChangeCode` / `ReplaceInCode`;
   - enkel in het doel → laten staan; bij twijfel vragen.

## Kopiëren, dan aanpassen

- **Een object dat grotendeels uit de bron komt, kopieer je volledig** (`ExportNativeObject` uit de bron + `ImportNativeObject` in het doel; waar `CopyObjects` bestaat, die) en zet je daarna enkel de doel-specifieke verschillen terug. Niet regel per regel herschrijven met `ChangeCode` of `WriteCode`: dat verliest comments en opmaak en kost tientallen stappen per object.
- **Hernoemingen en API-wijzigingen die in veel objecten terugkomen:** één `ReplaceInCode` met alle edits en alle betrokken objecten, niet één `ChangeCode` per plaats.

## Werken in fasen

- **Stel eerst de fasen voor** (bv. per deel van de boom) en verzamel alle vragen in één genummerde lijst vóór je begint.
- **Bouw na elk deel** (`Compile`; voor een library `CheckAllPoolObjects`) en los de fouten van dat deel op voor je verder gaat. Sla daarna op.
- **Houd de stand bij in een bestand in de werkmap:** wat gedaan is, wat open staat, welke keuzes gemaakt zijn. Een volgende sessie of een helper gaat daarmee verder zonder alles opnieuw te lezen. Een nieuwe sessie per fase houdt de context klein.
