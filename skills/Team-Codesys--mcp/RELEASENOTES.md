# Release notes — Team-Codesys--mcp

Nieuwste versie bovenaan. CheckUpdates voegt bij elke commit van deze skill een entry toe;
de versie staat in de info-regel onderaan `SKILL.md`.

## 1.0.5 — 2026-11-30 — Milan Demaegdt
- Nieuw referentieblad project-conversion.md: een volledig project of een groot deel ervan omzetten of samenvoegen — eerst vergelijken met CompareProjects (showDiffs + pathFilter), kopiëren dan aanpassen, herhaalde wijzigingen met ReplaceInCode, werken in fasen met de stand in een bestand.
- porting-code.md: de structurele diff gebeurt met CompareProjects in plaats van een eigen RunScript-dump.
- when_to_use noemt ook een project porten/samenvoegen.

## 1.0.4 — 2026-11-20 — SM — ⚠️ GEFORCEERD
- export_native: een bestaand exportbestand geeft een overschrijf-dialoog die in een lus per object duizenden keren terugkomt en ME kan laten crashen; verwijder het bestand altijd vóór elke export of gebruik per object een nieuwe naam.
- Op SoMM 4.41 werkt ook recursive=True; de POU-oproepen onder een taak lees je met GetTasks omdat ze niet exporteren.
- **Geforceerd ondanks tegenstrijdigheid met de vorige versie:** references/objects-and-visualisations.md: REMOTE zei dat `export_native` weigert een bestaand bestand te overschrijven; NIEUW zegt dat ME dan een overschrijf-dialoog toont die de MCP wegklikt. Het feit over het gedrag verandert dus, al blijft de regel om het bestand eerst te verwijderen staan en is die nu strenger.
- **Reden:** Correctie van een feit: ME weigert niet, maar toont een overschrijf-dialoog. Zelf gezien door Stijn: bij een export per object kwam de dialoog telkens op de voorgrond en klikte Claude ze weg, waardoor de pc onbruikbaar was. Het bestand eerst verwijderen blijft verplicht en is nu strenger.

## 1.0.3 — 2026-11-19 — Jonas Guns — ⚠️ GEFORCEERD
- Nieuw referentieblad graphical-languages.md: LD (LD1/LD2), FBD, CFC en SFC lezen en schrijven via PLCopen-XML of de native export, met formaten, schrijfroutes, controle en wat wel en niet werkt.
- ImportNativeObject(replace=true) behoudt de GUID, in tegenstelling tot import_native met een eigen handler; grafische POU's bewerken verloopt nu via die routes.
- when_to_use uitgebreid met lezen en schrijven van grafische POU's (CFC en SFC nu expliciet genoemd).
- **Geforceerd ondanks tegenstrijdigheid met de vorige versie:** references/objects-and-visualisations.md: grafische POU's bewerken liet je vroeger altijd door de gebruiker doen met Edit → Replace, omdat een scriptroute niet bewezen was; nu mag Claude ze zelf schrijven via PLCopen-import of ImportNativeObject, en Edit → Replace geldt enkel nog voor een hernoeming over het hele project.
- **Reden:** Oude waarschuwing "niet bewezen" is achterhaald: ImportNativeObject(replace=true) getest op ME V2.6 zie references/graphical-languages.md en Feedback/CodesysMCP/wishlist-ladder-ld-read-write.md. Onderscheid met import_native + eigen handler staat in objects-and-visualisations.md.

## 1.0.2 — 2026-11-17 — Matthias Verhooghe
- when_to_use tussen quotes, zodat de YAML geldig blijft
- update_project() enkel bewust, na akkoord en met de juiste Schneider-packages
- Verwijzing naar libupdate in een project; snapshot-scripts onder scripts/version-compare/

## 1.0.1 — 2026-11-13 — TG
- Verwijzing volgt de hernoeming library-compare -> version-compare

## 1.0.0 — 2026-10-29 — BG
- Start versiebeheer.

## Historiek

Commits van vóór het versiebeheer (uit `git log`), nieuwste eerst.

- 2026-10-29 — AutJefBot — Skills: beschrijvingen van de herwerking + aanpassing aan de native MCP-plugin (`33e73f1`)
- 2026-10-29 — AutJefBot — Skills geherstructureerd: 40 -> 20 skills, minder context per sessie (`a677c1f`)
- 2026-10-13 — Stijn Mannaerts — Codesys MCP-skill: import_native-vaststelling beperkt tot wat gezien is (`06fde70`)
- 2026-10-13 — Stijn Mannaerts — Team-skills aangevuld en ontdaan van projectdata (`58d51a3`)
- 2026-09-09 — Simon De Reuck — Verbetering skills codesys visualisaties (`e5d5c0a`)
- 2026-09-08 — Koen Lagrou — extra's voor codesys visualisatie (`2a57c66`)
- 2026-09-04 — Thomas Goemaere — codesys feedback, working with som2modbus (`db700d3`)
- 2026-08-06 — Thomas Goemaere — Added feedback and skills (`de7da4b`)
