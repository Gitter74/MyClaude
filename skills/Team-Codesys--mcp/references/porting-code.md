# Code porten tussen libs (met behoud van comments/opmaak) + CreateCode/WriteCode

## Hand-reconstructie verliest comments — doe het bestand-gebaseerd

Een POU handmatig heropbouwen via `CreateCode` **verliest comments en exacte whitespace/tab-uitlijning** (enkel de uitvoerbare code overleeft, en die wordt zelfs geherformatteerd). Correcte methode:

1. **`CreateCode`** om de lege objecten + mappen te maken (enkel de structuur).
2. **Kopieer de EXACTE tekst** van de bron, bestand-gebaseerd (nul transcriptie):
   - Open de BRON-lib, RunScript-wandel de subtree en schrijf per object `textual_declaration.text` + een scheidingsteken + `textual_implementation.text` naar één bestand per object.
   - Open de DOEL-lib, RunScript-lees elk bestand en zet `textual_declaration.replace(decl)` / `textual_implementation.replace(impl)` op het object (gevonden op naam).
   - DUT's hebben geen implementatie → guard de impl-set.

Dit herstelt comments, banners, matrix-diagrammen en tab-uitlijning byte-voor-byte.

## CreateCode — valkuilen

- **Doelmap:** CreateCode zoekt de map eerst als BESTAANDE map (volledig pad, of het unieke pad dat op de opgegeven segmenten eindigt — dus ook zonder de rootnaam van een library) en maakt enkel het ontbrekende deel aan. Controleer na een grote batch toch met `FindDuplicateObjects` (vroegere builds maakten duplicaat-strays); een stray ruim je op met `MoveObject` + `RemoveObject`.
- **Transactioneel:** faalt een blok, dan verwijdert de aanroep alles wat hij al aangemaakt had (ook automatisch gemaakte mappen) en meldt hoeveel.
- **De declaratie mag starten met pragma's en modifiers** (`{attribute 'hide'}`, `FUNCTION_BLOCK INTERNAL FB_x`). De volledige declaratie-header hoort in `Variables` (incl. `FUNCTION x : TYPE`, `METHOD INTERNAL …`) en round-trip't getrouw.
- **Parameterlijst (GPL):** Type `GPL` (of `ParameterList`) maakt een echte parameterlijst aan; zonder `Variables` krijg je het skelet `{attribute 'qualified_only'}` + `VAR_GLOBAL CONSTANT … END_VAR`. Type `GVL` maakt een gewone GVL, waarvan een project dat de lib gebruikt de waarden niet kan overschrijven.

## GPL's (parameterlijsten)

- `GetCode` en `GetProjectStructure` geven een parameterlijst Type `GPL` (vóór plugin 1.9.0.2: `GVL`; de desktop-app toont GPL-objecten niet).
- `WriteCode` en `ChangeCode` bewerken een GPL zoals een GVL (de declaratie staat in `Variables`).
- `WriteCode` met Type `GPL` op een gewone GVL zet die om naar een parameterlijst.
- De waarden per referentie in een project: `GetLibraryParameters` / `SetLibraryParameter`, zie [library-references.md](library-references.md).

## WriteCode — valkuilen

- Vindt een POU/GVL/DUT ook op unieke naam (bv. `ReleaseNotes` op de root van een `.library`). Bij meerdere kandidaten blijft het een fout; dan het volledige pad. Terugval via RunScript:
  ```python
  o = projects.primary.find('ReleaseNotes', True)[0]
  o.textual_declaration.replace(new_decl)     # .text getter, .replace(str) setter
  o.textual_implementation.replace(new_impl)
  ```
- Voor deel-vervangingen: `ChangeCode` (ook meerregelige `oldString`, regeleinden worden genormaliseerd).

## Objecten API (RunScript)

Objecten hebben `.move(parent)`, `.remove()`, `.get_children()`, `.get_name()`, `.guid`, `.parent`, `.rename(str)`. Let op: **`.parent` van een net-geïmporteerd object geeft misleidend de `ScriptProject`** terug (niet de map) — zie het objectboom-detailblad.

## Vind wat te porten — structurele diff

Release notes alleen missen dingen. Doe een **volledige structurele diff** met `CompareProjects` (toegevoegd, verwijderd, gewijzigd; met `showDiffs=true` en `pathFilter` ook het echte verschil per object). Een volledig project omzetten: references/project-conversion.md. "Official-only" = te porten; "merged-only" = de nieuwe toevoegingen (behouden). Herhaal de diff achteraf om te bevestigen dat "official-only" leeg is en er geen stray-duplicaat is ontstaan.
